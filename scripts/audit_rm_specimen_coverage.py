"""Which of the 150 specimens on the 2027 National List can a student actually meet, and where?

Strict by design. The first measurement of this gap counted a specimen as covered when its
parenthetical species name appeared anywhere ("corundum" made Sapphire look taught), which put the
number at 145 of 150 and hid that no lesson showed a single photograph. Here a specimen is matched by
its own list name or accepted answer only, longest name first, so "rose quartz" is never also a hit
for "quartz".

Evidence per specimen (counts):
  L   lessons that name it (non-withdrawn lessons of the event)
  Lp  lessons that SHOW a photograph of it (an image_gallery image that resolves to the specimen)
  X   exam items that name it, in the stem, choices, key or explanation
  Xp  exam items that name it AND carry a photograph (real-paper identification items: the key names
      the specimen shown, but the photo is the paper's own, so it cannot be resolved to a library photo)
  P   practice-set items that name it as the key or in the item
  Pp  practice-set items that show a photograph of it (Speed-ID and Station labs)

    # read-only against any database (a postgres URL is opened READ ONLY); prod needs the proxy
    DATABASE_URL=... PYTHONPATH=. python -m scripts.audit_rm_specimen_coverage \\
        --with-spec data/review/rm-course-2027 --write-md docs/season_2027/rm_specimen_coverage.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.services.specimen_table import load_rows  # noqa: E402

LIB_RE = re.compile(r"/rocks-and-minerals/([a-z0-9-]+)\.jpg$")
HASH_RE = re.compile(r"/([0-9a-f]{20})\.jpg$")


def norm(text) -> str:
    text = str(text or "").replace("’", "'").replace("‘", "'").lower()
    text = re.sub(r"[^a-z0-9' ]+", " ", text)
    return " " + re.sub(r"\s+", " ", text).strip() + " "


def base_name(row: dict) -> str:
    return re.sub(r"\s*\(.*?\)", "", row["list_name"]).strip().lower()


def strict_names(row: dict) -> set[str]:
    """The names that identify THIS specimen: list name without its parenthetical, and accepted answers."""
    base = base_name(row)
    generic = row["root"].replace("-", " ").lower()
    # an accepted answer equal to the species name ("garnet" accepted for Almandine) is the group's
    # word, not this variety's, so it does not credit the variety
    accepted = {a.lower() for a in row.get("accept", []) if a.lower() == base or a.lower() != generic}
    names = {base} | {part.strip() for part in base.split("/")} | accepted
    if row.get("group_row"):
        names.add(re.sub(r"\s+group$", "", base))      # "Garnet Group" is also written "garnet"
    return {n for n in names if len(n) >= 3}


def build_matcher(rows: dict):
    """name -> the slugs it credits. A name several rows accept (Fluorapatite is also accepted as Apatite,
    Rock Salt as Halite) credits only the row whose own list name it is, never the look-alike."""
    claims: dict[str, list[str]] = defaultdict(list)
    for slug, row in rows.items():
        for n in strict_names(row):
            claims[n].append(slug)
    credit: dict[str, list[str]] = {}
    for n, slugs in claims.items():
        own = [s for s in slugs if n in {base_name(rows[s]), *(p.strip() for p in base_name(rows[s]).split("/"))}]
        credit[n] = own or slugs
    compiled = [(re.compile(r"(?<![a-z0-9'])" + re.escape(norm(n).strip()) + r"(?![a-z0-9'])"), slugs)
                for n, slugs in sorted(credit.items(), key=lambda kv: (-len(kv[0]), kv[0]))]

    def match(text: str) -> set[str]:
        hay = norm(text)
        found: set[str] = set()
        for pattern, slugs in compiled:
            if pattern.search(hay):
                found.update(slugs)
                hay = pattern.sub(" ", hay)             # longest name consumed first
        return found
    return match


def walk_text(node) -> str:
    parts: list[str] = []

    def go(n, key=None):
        if isinstance(n, str):
            parts.append(n)
        elif isinstance(n, dict):
            for k, v in n.items():
                if k in {"type", "id", "passage_ids", "spec", "url", "source_url", "license_url", "alt", "slug"}:
                    continue
                go(v, k)
        elif isinstance(n, list):
            for x in n:
                go(x)
    go(node)
    return " ".join(parts)


def photo_resolver(rows: dict, extra_hash_maps: list[dict]):
    hash_to_slug: dict[str, str] = {}
    for m in extra_hash_maps:
        for k, v in m.items():
            if isinstance(v, dict) and "slug" in v:
                hash_to_slug[Path(k).stem] = v["slug"]
            elif isinstance(v, dict) and "file" in v:
                hash_to_slug[Path(v["file"]).stem] = k

    def resolve(url: str) -> str | None:
        url = str(url or "")
        m = LIB_RE.search(url)
        if m and m.group(1) in rows:
            return m.group(1)
        h = HASH_RE.search(url)
        if h:
            return hash_to_slug.get(h.group(1))
        return None
    return resolve


# --------------------------------------------------------------------------- corpus

def corpus_from_db(db, event_slug: str, season: int) -> dict:
    from sqlalchemy import select
    from app.models.entities import (
        Event, Exam, ExamItem, Lesson, LessonVersion, PracticeSet, PracticeSetVersion,
    )
    event = db.scalar(select(Event).where(Event.slug == event_slug, Event.season == season))
    if event is None:
        raise SystemExit(f"no event {event_slug!r} season {season}")
    out = {"event": event.slug, "lessons": [], "exams": [], "practice": []}
    for lesson in db.scalars(select(Lesson).where(Lesson.event_id == event.id, Lesson.status != "withdrawn")):
        v = db.scalar(select(LessonVersion).where(LessonVersion.lesson_id == lesson.id,
                                                  LessonVersion.version == lesson.current_version))
        out["lessons"].append({"slug": lesson.slug, "status": lesson.status, "disposition": lesson.disposition,
                               "content": v.content if v else []})
    for exam in db.scalars(select(Exam).where(Exam.event_id == event.id)):
        items = []
        for it in db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id).order_by(ExamItem.position)):
            snap = it.snapshot or {}
            spec = snap.get("answer_spec") or {}
            choices = snap.get("choices") or []
            idx = spec.get("correct_index")
            key = choices[idx] if isinstance(idx, int) and 0 <= idx < len(choices) else ""
            items.append({"text": " ".join(map(str, [snap.get("stem", ""), *choices, snap.get("explanation", "")])),
                          "key": " ".join(map(str, [key, spec.get("answer", ""), *(spec.get("accepted") or [])])),
                          "assets": [a.get("url") for a in (snap.get("assets") or [])]})
        out["exams"].append({"id": exam.id, "title": exam.title, "published": bool(exam.published),
                             "disposition": exam.disposition, "items": items})
    for ps in db.scalars(select(PracticeSet).where(PracticeSet.event_id == event.id, PracticeSet.status != "withdrawn")):
        v = db.scalar(select(PracticeSetVersion).where(PracticeSetVersion.practice_set_id == ps.id,
                                                       PracticeSetVersion.version == ps.current_version))
        out["practice"].append({"slug": ps.slug, "status": ps.status, "items": v.items if v else []})
    return out


def corpus_from_spec(spec_dir: Path) -> dict:
    course = json.loads((spec_dir / "course.json").read_text())
    practice = json.loads((spec_dir / "practice.json").read_text())
    return {
        "event": "spec", "exams": [],
        "lessons": [{"slug": l["slug"], "status": "spec", "disposition": "spec", "content": l["blocks"]}
                    for l in course["lessons"]],
        "practice": [{"slug": s["slug"], "status": "spec", "items": s["items"]} for s in practice["sets"]],
    }


# --------------------------------------------------------------------------- evidence

def evidence(corpus: dict, rows: dict, resolve) -> dict[str, dict]:
    match = build_matcher(rows)
    ev: dict[str, dict] = {s: defaultdict(set) for s in rows}
    for lesson in corpus["lessons"]:
        text = walk_text([b for b in lesson["content"] if b.get("type") != "image_gallery"] +
                         [{"c": [i.get("label", "") for i in b.get("images", [])]} for b in lesson["content"]
                          if b.get("type") == "image_gallery"])
        for s in match(text):
            ev[s]["L"].add(lesson["slug"])
        for b in lesson["content"]:
            for img in b.get("images") or []:
                s = resolve(img.get("url"))
                if s:
                    ev[s]["Lp"].add(lesson["slug"])
    for exam in corpus["exams"]:
        for n, item in enumerate(exam["items"], start=1):
            ref = f"{exam['id']}#{n}"
            hit = match(item["text"]) | match(item["key"])
            for s in hit:
                ev[s]["X"].add(ref)
                if item["assets"]:
                    ev[s]["Xp"].add(ref)
                if exam["published"]:
                    ev[s]["Xlive"].add(ref)
                    if item["assets"]:
                        ev[s]["Xplive"].add(ref)
            for url in item["assets"]:
                s = resolve(url)
                if s:
                    ev[s]["Xp"].add(ref)
    for ps in corpus["practice"]:
        for it in ps["items"]:
            ref = f"{ps['slug']}:{it.get('id')}"
            text = " ".join(map(str, [it.get("prompt", ""), *it.get("choices", []), it.get("explanation", "")]))
            for s in match(text):
                ev[s]["P"].add(ref)
            for fig in it.get("figures") or []:
                s = resolve(fig.get("url"))
                if s:
                    ev[s]["Pp"].add(ref)
    return {s: {k: sorted(v) for k, v in d.items()} for s, d in ev.items()}


def merge(a: dict, b: dict) -> dict:
    out = {}
    for s in set(a) | set(b):
        keys = set(a.get(s, {})) | set(b.get(s, {}))
        out[s] = {k: sorted(set(a.get(s, {}).get(k, [])) | set(b.get(s, {}).get(k, []))) for k in keys}
    return out


def counts(ev: dict, slug: str) -> dict:
    d = ev.get(slug, {})
    return {k: len(d.get(k, [])) for k in ("L", "Lp", "X", "Xp", "Xlive", "Xplive", "P", "Pp")}


def summarize(ev: dict, rows: dict) -> dict:
    out = {}
    for label, pred in (
        ("named in a lesson", lambda c: c["L"] > 0),
        ("photo shown in a lesson", lambda c: c["Lp"] > 0),
        ("named in any exam item (published or not)", lambda c: c["X"] > 0),
        ("named in a PUBLISHED exam item", lambda c: c["Xlive"] > 0),
        ("in a PUBLISHED exam item with a photo", lambda c: c["Xplive"] > 0),
        ("in a practice item", lambda c: c["P"] > 0),
        ("photo drilled in practice", lambda c: c["Pp"] > 0),
        ("any photo a student can open (lesson, published exam item, practice)", lambda c: c["Lp"] + c["Xplive"] + c["Pp"] > 0),
    ):
        out[label] = sum(1 for s in rows if pred(counts(ev, s)))
    return out


def render_md(rows, before, after, groups) -> str:
    sb, sa = summarize(before, rows), summarize(after, rows)
    lines = ["# Rocks and Minerals B 2027: specimen coverage audit", "",
             "Generated by `scripts/audit_rm_specimen_coverage.py`. Strict name matching (list name or accepted answer, "
             "longest first); a parenthetical species name does not count. `before` is the live production event "
             "`rocks-and-minerals-b-2027`, read-only; `after` adds the new course and practice labs from "
             "`data/review/rm-course-2027/`.", "", "## Coverage of the 150 specimens", "",
             "| measure | before | after |", "|---|---|---|"]
    for k in sb:
        lines.append(f"| {k} | {sb[k]} / {len(rows)} | {sa[k]} / {len(rows)} |")
    lines += ["", "Columns below: L lessons naming it, Lp lessons showing its photo, X exam items naming it (any exam, "
              "including unpublished imports), Xlive the same in published exams, Xp/Xplive those items that carry "
              "a photo, P practice items, Pp practice items with its photo. Counts are `before -> after`.", "",
              "| specimen | home lesson | L | Lp | X | Xlive | Xp | Xplive | P | Pp |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s, r in rows.items():
        b, a = counts(before, s), counts(after, s)
        cells = [f"{b[k]} -> {a[k]}" for k in ("L", "Lp", "X", "Xlive", "Xp", "Xplive", "P", "Pp")]
        lines.append(f"| {r['list_name']}{'' if r['usable'] else ' *'} | {groups.get(s, '-')} | " + " | ".join(cells) + " |")
    lines += ["", "\\* `usable = false` in the property table: the photo is a group row, outcrop, landscape or cut stone, so "
              "it is shown in its lesson with an honest caption but is never a Speed-ID or station item.", ""]
    gaps_before = [r["list_name"] for s, r in rows.items() if counts(before, s)["L"] == 0]
    no_live_photo = [r["list_name"] for s, r in rows.items() if counts(before, s)["Xplive"] == 0]
    lines += ["## Gaps before", "",
              f"- {len(gaps_before)} specimens are not named in any live lesson: {', '.join(gaps_before) or 'none'}.",
              f"- {sb['photo shown in a lesson']} of {len(rows)} specimens have a photo in any lesson.",
              f"- {len(no_live_photo)} specimens appear in no published photo exam item and no lesson photo, so a student "
              f"has nothing to look at for them: {', '.join(no_live_photo)}.",
              f"- {sb['named in any exam item (published or not)']} specimens are named in some exam item "
              f"({sb['named in a PUBLISHED exam item']} in a published exam); "
              f"{sb['in a PUBLISHED exam item with a photo']} appear in a published exam item that carries a photo "
              f"(real-paper identification items: the key names the specimen, the photo is the paper's own)."]
    gaps_after = [r["list_name"] for s, r in rows.items() if counts(after, s)["Lp"] == 0]
    not_drilled = [r["list_name"] for s, r in rows.items() if r["usable"] and counts(after, s)["Pp"] == 0]
    lines += ["", "## Gaps after", "",
              f"- Specimens with no lesson photo: {', '.join(gaps_after) or 'none'}.",
              f"- Usable specimens not drilled by a photo item: {', '.join(not_drilled) or 'none'}.", ""]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--event-slug", default="rocks-and-minerals-b-2027")
    ap.add_argument("--season", type=int, default=2027)
    ap.add_argument("--db-url", default=None, help="default: DATABASE_URL from the environment / .env")
    ap.add_argument("--with-spec", default=None, help="directory holding course.json and practice.json")
    ap.add_argument("--write-md", default=None)
    ap.add_argument("--write-json", default=None)
    args = ap.parse_args()
    if args.db_url:
        import os
        os.environ["DATABASE_URL"] = args.db_url
    from app.core.database import SessionLocal, engine
    from app.services.rm_course import GROUPS
    rows = load_rows()
    groups = {s: g["slug"].replace("-photo-lab", "") for g in GROUPS for s in g["specimens"]}
    maps = []
    for p in (ROOT / "data/review/rm-course-2027/practice_photo_map.json", ROOT / "data/review/rm-generated-stations/photo_map.json"):
        if p.exists():
            maps.append(json.loads(p.read_text()))
    resolve = photo_resolver(rows, maps)
    with SessionLocal() as db:
        if engine.dialect.name == "postgresql":
            from sqlalchemy import text
            db.execute(text("SET TRANSACTION READ ONLY"))
        corpus = corpus_from_db(db, args.event_slug, args.season)
        db.rollback()
    before = evidence(corpus, rows, resolve)
    after = before
    if args.with_spec:
        after = merge(before, evidence(corpus_from_spec(Path(args.with_spec)), rows, resolve))
    s_before, s_after = summarize(before, rows), summarize(after, rows)
    print(json.dumps({"before": s_before, "after": s_after}, indent=1))
    if args.write_md:
        Path(args.write_md).write_text(render_md(rows, before, after, groups))
    if args.write_json:
        Path(args.write_json).write_text(json.dumps({
            "event": args.event_slug, "summary_before": s_before, "summary_after": s_after,
            "per_specimen": {s: {"before": counts(before, s), "after": counts(after, s)} for s in rows}},
            indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
