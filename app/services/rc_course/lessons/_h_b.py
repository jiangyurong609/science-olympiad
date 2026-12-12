"""Helpers for fork B's lessons (unit 1): design-audit and tier checkpoints keyed by legality.violations."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course import legality as L
from app.services.rc_course import rules as R

RULE_NAME = {
    "3.b": "the size limit (30.0 x 80.0 x 60.0 cm)", "3.c": "the ball (at least 1 cm, always visible)",
    "3.d": "releasing the ball with the pencil", "3.e": "gravity only: no outside push",
    "3.e.stored": "gravity only: no stored energy", "3.f": "one labeled Start Line and one Finish Line",
    "3.g": "the lines stay fixed after impound", "3.h": "a mechanism that stops the ball",
    "3.i": "no magnets, electrical or electronic parts", "2.c": "eye protection at all times",
    "6.g": "safe track materials, enclosed track clear", "3.j": "no more than two Elevator types",
}
TIER_TEXT = {1: "Tier 1: a run with no violations", 2: "Tier 2: a run with a construction or competition violation",
             3: "Tier 3: the Roller Coaster or ball was not impounded"}


def rule_choice(rid: str) -> str:
    return f"Rule {R.section_label(rid)}: {RULE_NAME[rid]}"


def violation_cp(cid, heading, scenario, design, rng, level="application"):
    """'Which rule does it break?' for a design with EXACTLY one violation."""
    v = L.violations(design)
    if len(v) != 1:
        raise D.Refuse(f"{cid}: design breaks {v}, need exactly one")
    key = v[0]
    pool = sorted(r for r in RULE_NAME if r not in {key} and not (r.startswith("3.e") and key.startswith("3.e")))
    wrong = rng.sample(pool, 3)
    return C.checkpoint(
        cid, heading, f"{scenario} Nothing else about the team or the device breaks a rule. Which one rule is broken?", rule_choice(key),
        [(rule_choice(w), f"That rule is about {RULE_NAME[w]}; nothing in this description breaks it.") for w in wrong],
        f"The description breaks rule {R.section_label(key)}: {R.gloss(key)}", level, rng,
        kind="B.violations", inputs={"design": design}, answer=v, rules=[key])


def tier_of(design: dict, impounded: bool) -> int:
    if not impounded:
        return 3
    return 2 if L.violations(design) else 1


def tier_cp(cid, heading, scenario, design, impounded, rng, level="application"):
    key = tier_of(design, impounded)
    texts = {t: TIER_TEXT[t] for t in (1, 2, 3)}
    wrong = [(texts[t], f"That tier describes a different situation: {TIER_TEXT[t].split(':')[1].strip()}.")
             for t in (1, 2, 3) if t != key]
    wrong.append(("Participation points only: the team could not start a run", "That outcome is for a team that cannot start any run in 8 minutes or has an unresolved safety issue (rule 5.h.iv)."))
    return C.checkpoint(
        cid, heading, f"{scenario} Under rule 5.h, how is the run classified?", texts[key], wrong,
        f"{TIER_TEXT[key]} (rule 5.h).", level, rng, kind="B.tier",
        inputs={"design": design, "impounded": impounded}, answer=key, rules=["5.h.i", "5.h.ii", "5.h.iii"])


def margins_t(h_t: int, w_t: int, l_t: int) -> list[int]:
    return [R.ENVELOPE_H_T - h_t, R.ENVELOPE_W_T - w_t, R.ENVELOPE_L_T - l_t]


def cmfmt(v: float) -> str:
    return f"{v:.1f} cm"


def design_from_tenths(h_t, w_t, l_t, **extra) -> dict:
    d = {"h_cm": h_t / 10, "w_cm": w_t / 10, "l_cm": l_t / 10}
    d.update(extra)
    return d
