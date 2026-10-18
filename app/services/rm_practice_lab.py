"""Speed-ID and Station labs for Rocks and Minerals B 2027, built from the reviewed property table.

The practice runner grades single-choice items only and draws no photograph unless an item carries
`figures`. So this module turns two things into four-choice items:

  * Speed-ID: one unlabeled photo, "which specimen is this?", for every specimen whose photo is a
    fair station specimen (the table's `usable` flag). A look-alike distractor is allowed only when
    a printed test result separates it from the answer, exactly as the station generator does.
  * Station labs: real stations drawn by `StationGenerator` (five specimens, identify / classify /
    rank / application / property recall), with every key it already computed converted to a choice
    list. Free-response kinds with no safe distractor (explain, concept facts) are not converted.

Photos are byte-copies of the library under opaque hash names in their own directory, so neither the
URL nor the alt text gives the answer away. The hash -> specimen map is kept outside `app/static`.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import shutil
from pathlib import Path

from PIL import Image

from app.services import rm_axes as ax
from app.services import rm_course
from app.services.rm_course import GROUPS, UNITS, one_tell
from app.services.rm_exam_assembler import clean_credit
from app.services.rm_station_generator import (
    Station, LETTERS, THEMES, VARIETY_SLUGS, StationGenerator, ref_name,
)
from app.services.specimen_table import ROOT, display_name, load_rows, photo_manifest

LIBRARY_DIR = ROOT / "app" / "static" / "media" / "rocks-and-minerals"
PRACTICE_DIR = ROOT / "app" / "static" / "media" / "rocks-and-minerals-b-practice"
PRACTICE_URL = "/static/media/rocks-and-minerals-b-practice"
REVIEW_DIR = ROOT / "data" / "review" / "rm-course-2027"
PHOTO_MAP_PATH = REVIEW_DIR / "practice_photo_map.json"

FLASH_MAX = 12
CONVERTED_KINDS = {"identify", "classify_set", "classify_one", "rank", "application", "recall_photo"}
SECONDS_PER_ITEM = 45


# --------------------------------------------------------------------------- photos

def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_photos(slugs, *, copy: bool = True) -> dict:
    manifest = photo_manifest()
    out = {}
    if copy:
        PRACTICE_DIR.mkdir(parents=True, exist_ok=True)
    for slug in sorted(set(slugs)):
        src = LIBRARY_DIR / f"{slug}.jpg"
        digest = _sha(src)
        name = f"{digest[:20]}.jpg"
        if copy and not (PRACTICE_DIR / name).exists():
            shutil.copyfile(src, PRACTICE_DIR / name)
        with Image.open(src) as im:
            w, h = im.size
        m = manifest[slug]
        out[slug] = {
            "file": name, "url": f"{PRACTICE_URL}/{name}", "sha256": digest, "width": w, "height": h,
            "credit": clean_credit(m["attribution"]), "license": m["license"],
            "license_url": m.get("license_url", ""), "source_url": m.get("source_url", ""),
        }
    return out


def figure(photo: dict, label: str) -> dict:
    credit = photo["credit"]
    return {
        "url": photo["url"], "alt": f"Specimen {label}" if label else "Unlabeled specimen photograph",
        "label": f"Specimen {label}" if label else "",
        "credit": (f"Photo: {credit}" if credit else "Photo credit on file"), "license": photo["license"],
    }


# --------------------------------------------------------------------------- helpers

def _rng(*parts) -> random.Random:
    return random.Random(int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:16], 16))


def _place(correct: str, wrong: list[str], rng: random.Random) -> tuple[list[str], int]:
    items = [(correct, True)] + [(w, False) for w in wrong]
    rng.shuffle(items)
    return [t for t, _ in items], next(i for i, (_, c) in enumerate(items) if c)


def _explain_specimen(row: dict) -> str:
    tell = one_tell(row)
    return f"{ref_name(row)}: {tell}." if tell else f"{ref_name(row)}."


def _item(item_id, prompt, figures, choices, key, explanation, notes) -> dict:
    return {
        "id": item_id, "prompt": prompt, "property_profile": [], "figures": figures, "choices": choices,
        "correct_index": key, "explanation": explanation,
        "misconception_by_choice": {str(i): notes[i] for i in range(len(choices)) if i != key},
    }


# --------------------------------------------------------------------------- Speed-ID

def _unit_of(slug: str) -> int:
    for g in GROUPS:
        if slug in g["specimens"]:
            return g["unit"]
    raise KeyError(slug)


def _group_of(slug: str) -> int:
    for i, g in enumerate(GROUPS):
        if slug in g["specimens"]:
            return i
    raise KeyError(slug)


def flash_item(gen: StationGenerator, slug: str, photo: dict, rng: random.Random, item_id: str) -> dict | None:
    rows = gen.rows
    row = rows[slug]
    kind_is_rock = row["kind"] == "rock"
    def conflict(a: str, b: str) -> bool:
        ra, rb = rows[a], rows[b]
        if ra["root"] == rb["root"]:
            # two named varieties of one species can share a question when the photo (colour) tells them apart
            return not (a in VARIETY_SLUGS and b in VARIETY_SLUGS and b not in ra["lookalikes"]
                        and a not in rb["lookalikes"])
        return gen._conflict(a, b)

    near = sorted(
        (s for s, r in rows.items() if s != slug and not r["group_row"] and (r["kind"] == "rock") == kind_is_rock),
        key=lambda s: (abs(_group_of(s) - _group_of(slug)), s))
    hint_text = None
    wrong: list[str] = []
    plain = [c for c in near if not conflict(slug, c)]
    if slug in VARIETY_SLUGS:
        siblings = [c for c in near if rows[c]["root"] == row["root"] and c in VARIETY_SLUGS
                    and not conflict(slug, c) and rows[c]["usable"]]
        if len(siblings) >= 3:
            wrong = siblings[:3]          # same species, told apart by colour: no printed hint needed
    # At most one look-alike distractor, and only if a printed test result separates it from the answer
    # AND that same test also separates the answer from every other choice, so the printed result
    # cannot fit a second choice.
    for cand in ([] if wrong else near):
        if not conflict(slug, cand) or rows[cand]["root"] == row["root"] or not rows[cand]["usable"]:
            continue
        for hp in gen.hintable(slug, cand):
            others = []
            for c in plain:
                keys = {p["key"] for p in ax.distinguishing_properties(row, rows[c])}
                if hp["key"] in keys:
                    others.append(c)
                if len(others) == 2:
                    break
            if len(others) == 2:
                wrong = [cand] + others
                hint_text = hp["hint"][slug]
                break
        if wrong:
            break
    if not wrong:
        wrong = plain[:3]
    if len(wrong) < 3:
        return None
    variety = slug in VARIETY_SLUGS
    what = ("Identify the specific variety of the mineral shown." if variety
            else "Identify the rock or mineral shown.")
    prompt = what + (f" (Test result: it {hint_text}.)" if hint_text else "")
    choices, key = _place(ref_name(row), [ref_name(rows[w]) for w in wrong], rng)
    notes = {}
    for i, name in enumerate(choices):
        if i != key:
            w = next(x for x in wrong if ref_name(rows[x]) == name)
            notes[i] = f"That is {name}: {one_tell(rows[w])}." if one_tell(rows[w]) else f"That is {name}."
    return _item(item_id, prompt, [figure(photo, "")], choices, key, _explain_specimen(row), notes)


def speed_id_sets(gen: StationGenerator, photos: dict) -> list[dict]:
    rows = gen.rows
    sets = []
    for ui, unit in enumerate(UNITS):
        slugs = [s for g in GROUPS if g["unit"] == ui for s in g["specimens"] if rows[s]["usable"]]
        n_parts = -(-len(slugs) // FLASH_MAX)
        size, extra = divmod(len(slugs), n_parts)
        i = 0
        for part in range(n_parts):
            take = size + (1 if part < extra else 0)
            chunk = slugs[i:i + take]
            i += take
            sid = f"speed-id-{ui + 1}" + (f"-{chr(97 + part)}" if n_parts > 1 else "")
            rng = _rng("speed", sid)
            order = chunk[:]
            rng.shuffle(order)
            items, skipped = [], []
            for n, slug in enumerate(order, start=1):
                it = flash_item(gen, slug, photos[slug], _rng("flash", slug), f"{sid}-{n}")
                if it is None:
                    skipped.append(slug)
                else:
                    items.append(it)
            title = unit["title"].replace("Photo Lab: ", "Speed-ID: ")
            if n_parts > 1:
                title += f" ({part + 1} of {n_parts})"
            sets.append({
                "slug": sid, "title": title, "kind": "speed_id", "specimens": [s for s in order if s not in skipped],
                "skipped": skipped, "practice_type": "identification", "items": items,
                "citations": rm_course.citations(),
                "summary": f"{len(items)} unlabeled specimen photos. Name each one, then check why. "
                           f"Station Sprint gives {SECONDS_PER_ITEM} seconds a photo.",
            })
    return sets


# --------------------------------------------------------------------------- station labs

def _label_list(st, slugs) -> list[str]:
    return [st.label(s) for s in slugs]


# station-generator axis / recall field -> the table field it reads, so an item built on a CONTESTED field
# (data/review/rm-course-2027/contested_fields.json) is dropped exactly as the lessons drop it
AXIS_FIELD = {
    "foliation": "foliation", "acid_reaction": "acid", "cleavage_count": "cleavage_planes", "streak": "streak_color",
    "glass_scratch": "mohs", "harder_than_quartz": "mohs", "hardness": "mohs", "specific_gravity": "sg",
    "luster": "metallic", "rock_family": "family", "mineral_family": "family", "igneous_silica": "silica",
    "silica": "silica", "metamorphic_grade": "foliation",
}
FIELD_FIELD = {"family": "family", "streak": "streak_color", "cleavage_planes": "cleavage_planes", "metamorphic_to": "family"}


def touches_contested(spec: dict) -> bool:
    bad = rm_course.contested()
    field = AXIS_FIELD.get(spec.get("axis")) or FIELD_FIELD.get(spec.get("field"))
    if not field or not bad:
        return False
    slugs = set(spec.get("listed") or [])
    for key in ("specimen", "answer"):
        v = spec.get(key)
        slugs |= set(v) if isinstance(v, list) else {v} if v else set()
    return any(field in bad.get(x, {}) for x in slugs)


def _convert(gen: StationGenerator, st, it: dict, photos: dict, rng: random.Random, item_id: str) -> dict | None:
    rows = gen.rows
    kind = it["kind"]
    if touches_contested(it["spec"]):
        return None
    listed = it["asset_slugs"]
    figs = [figure(photos[s], st.label(s)) for s in listed]
    spec = it["spec"]
    if kind == "identify":
        bank = [ref_name(rows[s]) for s in st.slugs]
        names = sorted(bank)
        rng.shuffle(names)
        key = names.index(ref_name(rows[spec["specimen"]]))
        notes = {}
        for i, nm in enumerate(names):
            if i != key:
                w = next(s for s in st.slugs if ref_name(rows[s]) == nm)
                notes[i] = f"That is {nm}: {one_tell(rows[w])}." if one_tell(rows[w]) else f"That is {nm}."
        prompt = it["stem"] + " Choose from the five specimens at this station."
        return _item(item_id, prompt, figs, names, key, _explain_specimen(rows[spec["specimen"]]), notes)
    if kind == "classify_one":
        return _item(item_id, it["stem"], figs, list(it["choices"]), it["correct_index"],
                     f"{it['reference_answer']}. {it['rubric']}",
                     {i: "Recheck each specimen against the property in the question." for i in range(len(it["choices"]))
                      if i != it["correct_index"]})
    if kind == "classify_set":
        members = spec["answer"]
        labels = [st.label(s) for s in listed]
        k = len(members)
        correct = ", ".join(st.label(s) for s in members)
        pool = []
        for size in {max(1, k - 1), k, min(len(listed) - 1, k + 1)}:
            for combo in itertools.combinations(listed, size):
                txt = ", ".join(st.label(s) for s in combo)
                if set(combo) != set(members) and txt != correct:
                    pool.append(txt)
        pool = sorted(set(pool))
        rng.shuffle(pool)
        if len(pool) < 3:
            return None
        choices, key = _place(correct, pool[:3], rng)
        return _item(item_id, it["stem"].replace(" List every one.", " Choose the complete set."), figs, choices, key,
                     f"{correct}. {it['rubric']}",
                     {i: "That set leaves out a specimen that fits, or includes one that does not."
                      for i in range(len(choices)) if i != key})
    if kind == "rank":
        order = spec["answer"]
        correct = " > ".join(st.label(s) for s in order)
        perms = ["{}".format(" > ".join(st.label(s) for s in p)) for p in itertools.permutations(order)]
        perms = sorted(p for p in perms if p != correct)
        rng.shuffle(perms)
        choices, key = _place(correct, perms[:3], rng)
        stem = it["stem"].replace(" Write the specimen labels in order.", " Choose the correct order, first to last.")
        return _item(item_id, stem, figs, choices, key, f"{correct}. {it['rubric']}",
                     {i: "In that order, at least one pair is the wrong way round."
                      for i in range(len(choices)) if i != key})
    if kind == "application":
        labels = [f"Specimen {st.label(s)}" for s in listed]
        ans = spec["answer"]
        key = listed.index(ans)
        stem = it["stem"].replace(" Write its label.", "")
        return _item(item_id, stem, figs, labels, key, f"Specimen {st.label(ans)}. {it['rubric']}",
                     {i: "That specimen does not fit this use." for i in range(len(labels)) if i != key})
    if kind == "recall_photo":
        field_ = spec["field"]
        row = rows[spec["specimen"]]
        universe = {
            "family": sorted(ax.FAMILY_ACCEPT),
            "streak": list(ax.STREAK_COLORS),
            "cleavage_planes": ["0", "1", "2", "3", "4", "6"],
            "texture": sorted({"phaneritic", "aphanitic", "pegmatitic", "glassy"}),
            "clast_size": ["gravel", "sand", "silt", "clay"],
        }
        answer = it["reference_answer"]
        if field_ == "metamorphic_to":
            fam = row["family"]
            pool = sorted(ref_name(r) for s, r in rows.items() if r["family"] == "metamorphic" and ref_name(r) != answer
                          and not r["group_row"])
        elif field_ in universe:
            pool = [v for v in universe[field_] if v != answer]
        else:
            return None                                       # formula etc.: no safe distractors
        if len(pool) < 3 or answer not in (universe.get(field_) or [answer]):
            return None
        rng.shuffle(pool)
        stem = it["stem"].replace(" (Write 0 if it breaks only by fracture.)", "")
        choices, key = _place(answer, pool[:3], rng)
        return _item(item_id, stem, figs, choices, key, f"{answer}. Taken from the specimen's row in the reviewed table.",
                     {i: "The reviewed table gives a different value for this specimen." for i in range(len(choices)) if i != key})
    return None


def station_lab_sets(gen: StationGenerator, photos_for) -> list[dict]:
    """One set per theme: an easy and a hard station, with every convertible item converted.

    Two phases, as the full-test assembler does: choose the specimens of both stations first, then build each
    station's items with the names of BOTH stations forbidden, so a stem at station 1 can never name a
    specimen the student meets at station 2.
    """
    sets = []
    for ti, (theme, spec) in enumerate(THEMES.items(), start=1):
        drawn = []
        used: list[str] = []
        for number, tier in enumerate(("easy", "hard"), start=1):
            best = None
            for attempt in range(60):
                rng = random.Random(f"rm-course:{theme}:{tier}:{attempt}")
                slugs, pairs = gen.draw(theme, tier, rng, set(used), {})
                if not slugs:
                    continue
                st = Station(number=number, theme=theme, tier=tier, title=spec["title"], slugs=list(slugs),
                             pairs=list(pairs))
                st.hints = gen.pair_hints(st)
                items = gen.build_items(st, rng, used + slugs, set())
                score = sum(1 for i in items if i["kind"] in CONVERTED_KINDS)
                if best is None or score > best[0]:
                    best = (score, st)
                if score >= 10:
                    break
            if best is None:
                continue
            drawn.append(best[1])
            used += best[1].slugs
        if not drawn:
            continue
        all_slugs = list(used)
        stations = []
        for st in drawn:
            best = None
            for attempt in range(40):
                rng = random.Random(f"rm-course:{theme}:regen:{st.number}:{attempt}")
                items = gen.build_items(st, rng, all_slugs, set())
                if not items:
                    continue
                score = sum(1 for i in items if i["kind"] in CONVERTED_KINDS)
                if best is None or score > best[0]:
                    best = (score, items, list(st.hints))
                if score >= 10:
                    break
            if best is None:
                continue
            st.items = best[1]
            stations.append((st, best[1]))
        if not stations:
            continue
        photos = photos_for([s for st, _ in stations for s in st.slugs])
        out_items, dropped, item_specs = [], [], {}
        for st, items in stations:
            for n, it in enumerate(items, start=1):
                if it["kind"] not in CONVERTED_KINDS:
                    dropped.append(it["kind"])
                    continue
                rng = _rng("conv", theme, st.number, n)
                conv = _convert(gen, st, it, photos, rng, f"station-{ti}-{st.number}-{n}")
                if conv is None:
                    dropped.append(it["kind"])
                    continue
                # The generator's spec names the answer (the specimen, the keyed order). It lives beside the items in
                # the review file and never inside an item, because everything inside an item except the key,
                # explanation and notes is served to the student's browser.
                item_specs[conv["id"]] = {**it["spec"], "station": st.number}
                out_items.append(conv)
        sets.append({
            "slug": f"station-lab-{ti}-{theme}", "title": f"Station Lab: {spec['title']}", "kind": "station_lab",
            "theme": theme, "practice_type": "identification", "items": out_items, "item_specs": item_specs,
            "dropped_kinds": dropped, "citations": rm_course.citations(),
            "specimens": [s for st, _ in stations for s in st.slugs],
            "summary": f"Two stations of {len(out_items)} items in all: identify five specimens from photos, then "
                       f"classify, rank and apply. Station Sprint gives {SECONDS_PER_ITEM} seconds an item.",
        })
    return sets


def build_practice() -> dict:
    rows = load_rows()
    gen = StationGenerator(rows)
    usable = [s for s, r in rows.items() if r["usable"]]
    photo_cache = prepare_photos(usable, copy=True)

    def photos_for(slugs):
        missing = [s for s in slugs if s not in photo_cache]
        if missing:
            photo_cache.update(prepare_photos(missing, copy=True))
        return photo_cache

    sets = speed_id_sets(gen, photo_cache) + station_lab_sets(gen, photos_for)
    used_files = {p["file"] for p in photo_cache.values()}
    return {
        "version": "rm-practice-lab-v1",
        "sets": sets,
        "photo_map": {p["file"]: {"slug": s, "sha256": p["sha256"]} for s, p in sorted(photo_cache.items())},
        "photo_files": sorted(used_files),
    }
