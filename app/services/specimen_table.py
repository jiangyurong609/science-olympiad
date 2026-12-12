"""Reviewed property table for the 150 specimens on the 2027 Rocks and Minerals B list.

`data/rocks_minerals/specimen_properties_2027.json` is the single source of truth for every key
the original-station generator writes. Keys are computed from this table, never guessed by a
model. A field named in a row's `uncertain` list must never key a graded item; `usable = false`
means the photo is not a fair station specimen (a group row, a landscape, a cut stone).

Nothing here talks to a database or a model.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TABLE_PATH = ROOT / "data" / "rocks_minerals" / "specimen_properties_2027.json"
MANIFEST_PATH = ROOT / "app" / "static" / "media" / "manifest.json"
SCOPE_PATH = ROOT / "docs" / "season_2027" / "division_b_scope.json"

MINERAL_FAMILIES = {
    "native element", "sulfide", "oxide", "halide", "carbonate", "sulfate", "phosphate", "borate",
    "silicate", "silicate (mineraloid)", "organic",
}
ROCK_CLASSES = {"igneous", "sedimentary", "metamorphic"}
SILICA = ("ultramafic", "mafic", "intermediate", "felsic")          # low -> high silica
IGNEOUS_GRAIN = ("glassy", "fine", "coarse", "very_coarse")          # small -> large crystals
SEDIMENT_GRAIN = ("mud", "sand", "gravel")                           # small -> large grains
ACID = {"strong", "weak", "none"}
METALLIC = {"metallic", "submetallic", "non_metallic"}


@lru_cache(maxsize=1)
def load_table() -> dict:
    return json.loads(TABLE_PATH.read_text())


def load_rows() -> dict[str, dict]:
    """slug -> row, in table order."""
    return {r["slug"]: r for r in load_table()["rows"]}


def certain(row: dict, field: str) -> bool:
    return field not in (row.get("uncertain") or [])


def is_rock(row: dict) -> bool:
    return row["kind"] == "rock"


def display_name(row: dict) -> str:
    return row["list_name"]


@lru_cache(maxsize=1)
def photo_manifest() -> dict[str, dict]:
    data = json.loads(MANIFEST_PATH.read_text())["rocks-and-minerals"]
    return {m["slug"]: m for m in data}


def specimen_names(row: dict) -> set[str]:
    """Every string that names the specimen: list name, accepted ID answers, bare name."""
    names = {row["list_name"].lower(), row["name"].lower()}
    names |= {a.lower() for a in row.get("accept", [])}
    base = re.sub(r"\s*\(.*?\)", "", row["list_name"]).strip().lower()
    names.add(base)
    for part in re.split(r"[/]", base):
        names.add(part.strip())
    # a parenthetical species/variety is itself a name: "Emerald (beryl)" -> "beryl"
    for inner in re.findall(r"\(([^)]*)\)", row["list_name"]):
        inner = inner.strip().lower()
        if inner not in {"igneous", "sedimentary", "metamorphic", "mica", "garnet", "massive gypsum",
                         "crystalline gypsum", "fibrous gypsum", "halite", "frame"}:
            names.add(inner)
    return {n for n in names if len(n) >= 3}


def names_in_text(text: str, rows: dict[str, dict], slugs=None) -> list[tuple[str, str]]:
    """(slug, name) pairs whose name appears as a whole word/phrase in `text`."""
    hay = " " + re.sub(r"[^a-z0-9' ]+", " ", (text or "").lower()) + " "
    hay = re.sub(r"\s+", " ", hay)
    hits = []
    for slug in (slugs if slugs is not None else rows):
        for name in specimen_names(rows[slug]):
            needle = " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", name)).strip() + " "
            if needle in hay:
                hits.append((slug, name))
    return hits


def validate(rows: dict[str, dict] | None = None) -> list[str]:
    """Every structural problem in the table (empty list = clean)."""
    rows = rows or load_rows()
    problems: list[str] = []
    scope = json.loads(SCOPE_PATH.read_text())
    ents = [e for e in next(x for x in scope["events"] if x["event"] == "Rocks and Minerals")["named_entities"]
            if e not in ("Bowen's Reaction Series", "2027 National Rocks and Minerals List")]
    listed = {r["list_name"] for r in rows.values()}
    for e in ents:
        if e not in listed:
            problems.append(f"list entry {e!r} has no row")
    if len(rows) != len(ents):
        problems.append(f"{len(rows)} rows for {len(ents)} list entries")
    manifest = photo_manifest()
    for slug, r in rows.items():
        p = lambda m: problems.append(f"{slug}: {m}")
        if slug not in manifest:
            p("no photo in the media manifest")
        if not r.get("source"):
            p("missing source note")
        if not r.get("accept"):
            p("missing accepted names")
        if r["kind"] not in ("mineral", "rock", "organic"):
            p("bad kind")
        if not r["usable"] and not r.get("exclude_reason"):
            p("unusable without exclude_reason")
        for f in r.get("uncertain", []):
            if f not in r and f not in (r.get("axes") or {}) and f not in (
                    "origin", "silica", "foliation", "family_note", "use", "metallic"):
                p(f"uncertain names unknown field {f!r}")
        for other in r.get("lookalikes", []):
            if other not in rows:
                p(f"lookalike {other!r} is not a row")
        if r["kind"] == "rock":
            if r["family"] not in ROCK_CLASSES:
                p("bad rock class")
            ax = r.get("axes") or {}
            if r["family"] == "igneous":
                if ax.get("setting") not in ("intrusive", "extrusive"):
                    p("igneous setting")
                if ax.get("silica") not in SILICA:
                    p("igneous silica")
                if ax.get("grain") not in IGNEOUS_GRAIN:
                    p("igneous grain")
            elif r["family"] == "sedimentary":
                if ax.get("origin") not in ("clastic", "chemical", "biochemical"):
                    p("sedimentary origin")
                if ax.get("grain") not in SEDIMENT_GRAIN + ("na",):
                    p("sedimentary grain")
                if ax.get("origin") == "clastic" and ax.get("grain") == "na":
                    p("clastic rock without grain size")
                if "coal_rank" in ax and ax["coal_rank"] not in (1, 2, 3):
                    p("coal rank")
            else:
                if ax.get("foliation") not in ("foliated", "non_foliated"):
                    p("metamorphic foliation")
                if ax.get("grade") is not None and ax["grade"] not in (1, 2, 3, 4):
                    p("metamorphic grade")
            if r["acid"] not in ACID:
                p("acid")
        else:
            if r["family"] not in MINERAL_FAMILIES:
                p(f"bad family {r['family']!r}")
            if r["acid"] not in ACID:
                p(f"bad acid {r['acid']!r}")
            if r["metallic"] not in METALLIC:
                p("bad metallic")
            for key, lo_ok, hi_ok in (("mohs", 1, 10), ("sg", 0.5, 25)):
                rng = r.get(key)
                if rng is not None:
                    if not (len(rng) == 2 and lo_ok <= rng[0] <= rng[1] <= hi_ok):
                        p(f"bad {key} range {rng}")
            if r.get("mohs") is None:
                p("mineral without a hardness range")
    return problems
