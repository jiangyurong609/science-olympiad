"""Assemble full ORIGINAL Rocks and Minerals B station tests from the station generator.

Output is a plain-JSON test spec (committed under `data/review/rm-generated-stations/tests.json`)
so that what was reviewed is byte-identical to what is later imported. Photos are byte-copies of
the tracked specimen library under opaque hash names (`rocks-and-minerals-b-original/`), because a
URL such as `/static/media/rocks-and-minerals/quartz.jpg` or the library's alt text would give the
identification answer away. The hash -> specimen map lives outside `app/static`.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import shutil
from pathlib import Path

from PIL import Image

from app.services import exam_profile
from app.services.rm_station_generator import (
    LETTERS, THEMES, Refusal, Station, StationGenerator, ref_name,
)
from app.services.specimen_table import ROOT, TABLE_PATH, load_rows, photo_manifest

GENERATOR_VERSION = "rm-original-stations-v1"

# Two specific specimen-name answers in Test 2 carry two points each. Both points score
# identification only; this corrects the paper's share of available identification points.
EXTRA_ID_POINT_ITEMS = {
    "rm-orig-b-2": {"syenite", "willemite"},
}
REVIEW_DIR = ROOT / "data" / "review" / "rm-generated-stations"
SPEC_PATH = REVIEW_DIR / "tests.json"
PHOTO_MAP_PATH = REVIEW_DIR / "photo_map.json"
LIBRARY_DIR = ROOT / "app" / "static" / "media" / "rocks-and-minerals"
ORIGINAL_DIR = ROOT / "app" / "static" / "media" / "rocks-and-minerals-b-original"
ORIGINAL_URL = "/static/media/rocks-and-minerals-b-original"

TEST_PLANS = [
    {"test_id": "rm-orig-b-1", "title": "Rocks and Minerals B: Original Station Test 1",
     "seed": 20261017,
     "stations": [("clastic", "hard"), ("igneous", "hard"), ("chem_sed", "easy"), ("metamorphic", "medium"),
                  ("metallic", "hard"), ("carbonates", "hard"), ("silicates_framework", "medium"), ("gems", "easy")]},
    {"test_id": "rm-orig-b-2", "title": "Rocks and Minerals B: Original Station Test 2",
     "seed": 20261018,
     "stations": [("igneous", "medium"), ("chem_sed", "hard"), ("metamorphic", "easy"), ("mohs", "medium"),
                  ("salts", "medium"), ("silicates_sheet_chain", "hard"), ("oxides_ores", "easy"),
                  ("carbonates", "medium")]},
    {"test_id": "rm-orig-b-3", "title": "Rocks and Minerals B: Original Station Test 3",
     "seed": 20261019,
     "stations": [("clastic", "hard"), ("igneous", "easy"), ("metallic", "medium"), ("salts", "hard"),
                  ("silicates_framework", "hard"), ("gems", "medium"), ("oxides_ores", "medium"),
                  ("metamorphic", "hard")]},
]

DRAW_ATTEMPTS = 150
REGEN_ATTEMPTS = 40
FULL_SCORE = 6 * 10 + 2          # six template kinds + two concept items


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table_sha256() -> str:
    return sha256_file(TABLE_PATH)


# --------------------------------------------------------------------------- photos

def prepare_photos(slugs, *, copy: bool = True) -> dict:
    """slug -> photo record. Byte-copies each library photo to a hash-named file when `copy`."""
    manifest = photo_manifest()
    out: dict = {}
    if copy:
        ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
    for slug in sorted(set(slugs)):
        src = LIBRARY_DIR / f"{slug}.jpg"
        digest = sha256_file(src)
        name = f"{digest[:20]}.jpg"
        dst = ORIGINAL_DIR / name
        if copy and not dst.exists():
            shutil.copyfile(src, dst)
        with Image.open(src) as im:
            w, h = im.size
        m = manifest[slug]
        out[slug] = {
            "file": name, "url": f"{ORIGINAL_URL}/{name}", "sha256": digest, "width": w, "height": h,
            "attribution": m["attribution"], "license": m["license"],
            "license_url": m.get("license_url", ""), "source_url": m.get("source_url", ""),
            "title": m.get("title", ""), "library_file": f"app/static/media/rocks-and-minerals/{slug}.jpg",
        }
    return out


def write_photo_map(photo_map: dict) -> None:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    PHOTO_MAP_PATH.write_text(json.dumps(dict(sorted(photo_map.items())), indent=1, ensure_ascii=False) + "\n")


def clean_credit(raw: str) -> str:
    """The author credit as shown to a student, with anything that could name the specimen removed.

    Some library credits carry the Commons file name ("Native_Copper_Macro_Digon3.jpg: ...") or a
    web page title ("... - Baltic-amber-beetle"), which would hand over the identification answer
    in the caption. The raw credit stays in the exam blueprint (`photo_credits`).
    """
    lines = [ln.strip() for ln in str(raw).splitlines() if ln.strip()]
    keep = lines[:1] + [ln for ln in lines[1:] if ln.lower().startswith("derivative work")]
    out = []
    for ln in keep:
        ln = re.sub(r"^\S+\.(?:jpe?g|png|tiff?|gif)\s*:\s*", "", ln, flags=re.I)
        m = re.match(r"No machine-readable author provided\.\s*(.+?)\s+assumed", ln)
        if m:
            ln = m.group(1)
        ln = re.sub(r"^(?:Photographer|User):\s*", "", ln)
        ln = re.sub(r"https?://\S+|www\.\S+", "", ln)
        ln = ln.split(" - ")[0].replace("_", " ")
        ln = re.sub(r"[“”\"]", "", ln)
        ln = re.sub(r"\(\s*\)", "", ln)
        ln = re.sub(r"\(\s*$", "", ln)
        ln = re.sub(r"\s+", " ", ln).strip(" ,;:")
        if ln:
            out.append(ln)
    return "; ".join(out)


def build_assets(item: dict, station: dict, photo_map: dict) -> list[dict]:
    assets = []
    for slug in item["asset_slugs"]:
        label = next(sp["label"] for sp in station["specimens"] if sp["slug"] == slug)
        p = photo_map[slug]
        assets.append({
            "kind": "figure", "url": p["url"], "alt": f"Specimen {label}",
            "attribution": f"Specimen {label} · Photo: {clean_credit(p['attribution'])}", "license": p["license"],
            "content_type": "image/jpeg", "specimen_label": label, "sha256": p["sha256"],
            "width": p["width"], "height": p["height"],
        })
    return assets


# --------------------------------------------------------------------------- assembling

def _n(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", str(text).lower())).strip()


def _forms(answer: str) -> set[str]:
    """The answer and its obvious inflections (foliation / foliated, melting / melt)."""
    out = {answer, answer + "s"}
    for suffix, repl in (("ion", ("ed", "e", "es", "ing")), ("ed", ("ion", "ing", "e")), ("ing", ("ed", "e")),
                         ("ity", ("e",)), ("ic", ("ism",))):
        if answer.endswith(suffix) and len(answer) > len(suffix) + 3:
            out |= {answer[: -len(suffix)] + r for r in repl}
    return out


def concept_conflict(fact: dict, others: list[dict]) -> str | None:
    """Why `fact` must not sit in a test whose other items are `others` (None = it can).

    A fact is spoiled when its answer is printed in another stem (including the ID items' printed
    test results and a recall stem's wording), when one of its giveaway terms is, or when it has the
    same answer as another item (so answering one would hand over the other).
    """
    answers = {_n(a) for a in fact["accepted"] if len(a) >= 3}
    forms = set().union(*[_forms(a) for a in answers]) if answers else set()
    terms = [t.lower() for t in fact.get("giveaway_terms", [])]
    for it in others:
        hay = " " + _n(it["stem"] + " " + " ".join(it["choices"])) + " "
        if any(len(f) >= 4 and f" {f} " in hay for f in forms):
            return f"its answer is printed in a {it['kind']} stem"
        low = it["stem"].lower()
        for t in terms:
            if re.search(r"\b" + re.escape(t), low):
                return f"its giveaway term {t!r} is printed in a {it['kind']} stem"
        refs = {_n(it["reference_answer"])}
        if it["kind"] in ("identify", "explain", "recall_photo", "recall_concept"):
            refs |= {_n(x) for x in it["accepted"]}
        if answers & refs:
            return f"it has the same answer as a {it['kind']} item"
    return None


def repair_concepts(gen: StationGenerator, stations: list, all_slugs: list[str], seed) -> list[dict]:
    """Swap every no-photo fact that another item in the test spoils (or that it spoils)."""
    rng = random.Random(f"{seed}:repair")
    swaps = []
    everything = lambda: [it for st in stations for it in st.items]
    used = {it["spec"]["fact_id"] for it in everything() if it["kind"] == "recall_concept"}
    tag_map = {"clastic": ["clastic"], "igneous": ["igneous"], "chem_sed": ["chem_sed"], "metamorphic": ["metamorphic"],
               "metallic": ["metallic"], "carbonates": ["carbonates"], "mohs": ["general"],
               "salts": ["general", "chem_sed"], "silicates_framework": ["silicates"],
               "silicates_sheet_chain": ["silicates"], "gems": ["general", "silicates"], "oxides_ores": ["metallic"]}
    for st in stations:
        for idx, it in enumerate(list(st.items)):
            if it["kind"] != "recall_concept":
                continue
            fact = next(f for f in gen.facts if f["id"] == it["spec"]["fact_id"])
            others = [o for o in everything() if o is not it]
            why = concept_conflict(fact, others)
            if why is None:
                continue
            pool = [f for f in gen.facts if f["id"] not in used]
            rng.shuffle(pool)
            pool.sort(key=lambda f: not (set(f["themes"]) & set(tag_map[st.theme])))
            for cand in pool:
                if gen._leaks(cand["question"], all_slugs) or gen._leaks(cand["answer"], all_slugs):
                    continue
                if concept_conflict(cand, others):
                    continue
                new = gen._base(st, "recall_concept", "recall", cand["question"], [], "short_answer",
                                reference_answer=cand["answer"], accepted=cand["accepted"],
                                rubric=f"Concept fact '{cand['id']}' ({cand['source'][:60]}...).",
                                spec={"kind": "recall_concept", "fact_id": cand["id"]})
                st.items[idx] = new
                used.discard(fact["id"])
                used.add(cand["id"])
                swaps.append({"station": st.number, "old": fact["id"], "new": cand["id"], "why": why})
                break
            else:
                raise RuntimeError(f"no replacement fact for {fact['id']} ({why})")
    return swaps


def _station(number, theme, tier, slugs, pairs, gen):
    st = Station(number=number, theme=theme, tier=tier, title=THEMES[theme]["title"], slugs=list(slugs), pairs=list(pairs))
    st.hints = gen.pair_hints(st)
    return st


def assemble_test(gen: StationGenerator, plan: dict, prior_counts: dict) -> dict:
    rows = gen.rows
    rng_master = random.Random(plan["seed"])
    stations: list[Station] = []
    used: list[str] = []
    refusal_log: list[dict] = []

    # phase 1: choose specimens station by station
    for number, (theme, tier) in enumerate(plan["stations"], start=1):
        best = None
        for attempt in range(DRAW_ATTEMPTS):
            rng = random.Random(f"{plan['seed']}:{number}:{attempt}")
            slugs, pairs = gen.draw(theme, tier, rng, set(used), prior_counts)
            if not slugs:
                continue
            st = _station(number, theme, tier, slugs, pairs, gen)
            items = gen.build_items(st, rng, used + slugs, set())
            score = gen.score(items)
            if best is None or score > best[0]:
                best = (score, st)
            if score >= FULL_SCORE:
                break
        if best is None:
            raise RuntimeError(f"could not draw {theme}/{tier} for station {number}")
        st = best[1]
        stations.append(st)
        used += st.slugs

    # phase 2: regenerate every station's items with the whole test's names forbidden
    all_slugs = list(used)
    used_facts: set = set()
    for st in stations:
        best = None
        for attempt in range(REGEN_ATTEMPTS):
            rng = random.Random(f"{plan['seed']}:regen:{st.number}:{attempt}")
            facts_copy = set(used_facts)
            items = gen.build_items(st, rng, all_slugs, facts_copy)
            score = gen.score(items)
            if best is None or score > best[0]:
                best = (score, items, list(st.refusals), facts_copy)
            if score >= FULL_SCORE:
                break
        if not best[1]:
            raise RuntimeError(f"station {st.number} ({st.theme}) cannot be built without naming a specimen")
        st.items, st.refusals, used_facts = best[1], best[2], best[3]
        refusal_log += [{"station": st.number, "theme": st.theme, "kind": r.kind, "reason": r.reason}
                        for r in st.refusals]

    swaps = repair_concepts(gen, stations, all_slugs, plan["seed"])

    # numbering and serialisation
    out_stations, out_items, pos = [], [], 0
    for st in stations:
        out_stations.append({
            "number": st.number, "theme": st.theme, "title": st.title, "tier": st.tier,
            "specimens": [{"letter": LETTERS[i], "label": f"{st.number}{LETTERS[i]}", "slug": s,
                           "name": ref_name(rows[s])} for i, s in enumerate(st.slugs)],
            "lookalike_pairs": [list(p) for p in st.pairs],
            "hints": st.hints,
        })
        k = 0
        for it in st.items:
            pos += 1
            if it["kind"] == "identify":
                label = it["label"]
            else:
                k += 1
                label = f"{st.number}.{k}"
            rec = dict(it)
            rec.update({"position": pos, "label": label, "station": st.number,
                        "section": f"Station {st.number}: {st.title}"})
            out_items.append(rec)
    for item in out_items:
        slug = (item.get("spec") or {}).get("specimen")
        if item.get("category") == "identify" and slug in EXTRA_ID_POINT_ITEMS.get(plan["test_id"], set()):
            item["points"] = 2.0
            item["point_note"] = "Two points for the correct specimen identification."
    summary = exam_profile.summarize(out_items)
    return {
        "test_id": plan["test_id"], "title": plan["title"], "seed": plan["seed"],
        "duration_minutes": exam_profile.TARGET["duration_minutes"],
        "stations": out_stations, "items": out_items, "profile": summary,
        "profile_violations": exam_profile.check_profile(summary),
        "refusals": refusal_log, "concept_swaps": swaps,
    }


def generate_all(rows=None) -> dict:
    gen = StationGenerator(rows or load_rows())
    prior: dict[str, int] = {}
    tests = []
    for plan in TEST_PLANS:
        test = assemble_test(gen, plan, prior)
        for st in test["stations"]:
            for sp in st["specimens"]:
                prior[sp["slug"]] = prior.get(sp["slug"], 0) + 1
        tests.append(test)
    slugs = sorted({sp["slug"] for t in tests for st in t["stations"] for sp in st["specimens"]})
    photo_map = prepare_photos(slugs, copy=True)
    keep = {p["file"] for p in photo_map.values()}
    for stale in ORIGINAL_DIR.glob("*.jpg"):               # a regeneration never leaves orphans behind
        if stale.name not in keep:
            stale.unlink()
    for t in tests:
        stations = {s["number"]: s for s in t["stations"]}
        for it in t["items"]:
            it["assets"] = build_assets(it, stations[it["station"]], photo_map)
    return {
        "meta": {"generator_version": GENERATOR_VERSION, "table_sha256": table_sha256(),
                 "original": True,
                 "note": "Original generated station tests; keys computed from the reviewed property table."},
        "tests": tests, "photo_map_slugs": slugs, "_photo_map": photo_map,
    }
