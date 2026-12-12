"""Apply the owner's explicit two-account administrator request; default read-only.

Only existing active accounts are eligible. Login identities and student work are untouched.
Every committed role change is audited; rollback restores only the role actually changed.
"""

import argparse
import json
import os
from pathlib import Path
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.models.entities import User, AuditLog

EMAILS = ("shineyland@gmail.com", "jiangyurong609@gmail.com")
ACTION = "admin.owner_requested_role_grant_20261129"


def plan(db, lock=False):
    query = select(User).where(func.lower(User.email).in_(EMAILS)).order_by(User.id)
    if lock:
        query = query.with_for_update()
    users = db.scalars(query).all()
    if len(users) != len(EMAILS) or {u.email.lower() for u in users} != set(EMAILS):
        raise ValueError("Expected exactly the two existing requested accounts")
    if any(not u.is_active or not (u.firebase_uid or u.password_hash) for u in users):
        raise ValueError("Requested accounts must be active with existing login identities")
    return users


def grant(db):
    users = plan(db, lock=True)
    changed = []
    before = [{"id": u.id, "email": u.email, "role": u.role} for u in users]
    for u in users:
        if u.role == "admin":
            continue
        changed.append(
            {"user_id": u.id, "email": u.email, "previous_role": u.role, "new_role": "admin"}
        )
        u.role = "admin"
    if not changed:
        return {"already_admin": list(EMAILS), "changed": []}
    audit = AuditLog(
        actor_user_id=None,
        action=ACTION,
        entity_type="user_role_batch",
        entity_id=",".join(str(x["user_id"]) for x in changed),
        details={
            "authorization": "Explicit owner request in this conversation to assign both specified email addresses as admins",
            "before": before,
            "changes": changed,
            "scope": "Account role only; existing login identities, activity and student answers retained",
        },
    )
    db.add(audit)
    db.flush()
    return {
        "changed": changed,
        "already_admin": [u.email for u in users if not any(x["user_id"] == u.id for x in changed)],
        "audit_id": audit.id,
        "rollback_command": f"SOPLAT_PROD_WRITE=1 PYTHONPATH=. .venv/bin/python -m scripts.grant_requested_admins --rollback-audit-id {audit.id} --apply",
    }


def rollback(db, audit_id):
    audit = db.get(AuditLog, audit_id)
    if not audit or audit.action != ACTION:
        raise ValueError("Not a matching role-grant audit")
    restored = []
    for change in audit.details["changes"]:
        user = db.scalar(select(User).where(User.id == change["user_id"]).with_for_update())
        if user.email != change["email"] or user.role != change["new_role"]:
            raise ValueError("Account changed since this grant; refusing stale rollback")
        if change["previous_role"] != "admin" and not db.scalar(
            select(User.id)
            .where(User.role == "admin", User.is_active.is_(True), User.id != user.id)
            .limit(1)
        ):
            raise ValueError("Cannot remove last active administrator")
        user.role = change["previous_role"]
        restored.append(user.email)
    db.add(
        AuditLog(
            actor_user_id=None,
            action=ACTION + "_rollback",
            entity_type="user_role_batch",
            entity_id=str(audit_id),
            details={"grant_audit_id": audit_id, "restored_accounts": restored},
        )
    )
    db.flush()
    return {"restored_accounts": restored}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--rollback-audit-id", type=int)
    args = ap.parse_args()
    if args.apply and os.environ.get("SOPLAT_PROD_WRITE") != "1":
        raise ValueError("Production write flag required")
    from scripts.release_rm_station_exam import connect

    engine = connect()
    try:
        with Session(engine) as db:
            if not args.apply:
                db.execute(text("SET TRANSACTION READ ONLY"))
                result = {
                    "dry_run": True,
                    "accounts": [
                        {"email": u.email, "current_role": u.role, "requested_role": "admin"}
                        for u in plan(db)
                    ],
                }
            else:
                result = (
                    rollback(db, args.rollback_audit_id) if args.rollback_audit_id else grant(db)
                )
                db.commit()
        if args.apply:
            dest = Path("output/admin-access-2026-11-29.json")
            dest.parent.mkdir(exist_ok=True)
            dest.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
