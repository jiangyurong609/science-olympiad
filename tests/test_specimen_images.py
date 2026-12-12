"""The Rocks & Minerals specimen photographs are the answer key of an identification station.

A "specimen A" item is graded against the photo, so a missing file, a photo of a different
variety standing in for the named one, or a licence we may not redistribute is a wrong
answer key or a legal problem, not a cosmetic one.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "app" / "static" / "media" / "manifest.json"
SCOPE = ROOT / "docs" / "season_2027" / "division_b_scope.json"

OPEN_LICENSE = re.compile(r"public domain|cc0|cc[- ]by", re.I)
RESTRICTED = re.compile(r"(?<![a-z])(nc|nd)(?![a-z])|non-?commercial|no[- ]?deriv", re.I)

# Scope names whose manifest slug is not the slugified name.
ALIASES = {
    "Apatite Group": "apatite", "Garnet Group": "garnet", "Muscovite": "muscovite-mica",
    "Orthoclase/Microcline": "orthoclase-feldspar", "Almandine": "almandine-garnet",
    "Chert/Flint": "chert-sedimentary", "Conglomerate": "conglomerate-sedimentary",
    "Rock Gypsum": "rock-gypsum-sedimentary",
}
NOT_SPECIMENS = {"Bowen's Reaction Series", "2027 National Rocks and Minerals List"}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _entries() -> list[dict]:
    return json.loads(MANIFEST.read_text())["rocks-and-minerals"]


def _tracked() -> set[str]:
    try:
        out = subprocess.run(["git", "ls-files", "app/static/media/rocks-and-minerals"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return set(out.split("\n")) - {""}


def test_every_manifest_entry_is_tracked_and_openly_licensed():
    tracked = _tracked()
    for entry in _entries():
        rel = "app/" + entry["url"].removeprefix("/")
        assert (ROOT / rel).is_file(), f"{entry['slug']}: file missing on disk"
        assert rel in tracked, f"{entry['slug']}: {rel} is not in git (check .gitignore)"
        lic = entry.get("license", "")
        assert OPEN_LICENSE.search(lic) and not RESTRICTED.search(lic), f"{entry['slug']}: licence {lic!r}"
        assert entry.get("attribution", "").strip(), f"{entry['slug']}: attribution empty"
        assert entry.get("source_url", "").startswith("http"), f"{entry['slug']}: no source page"


def test_no_two_specimens_share_a_photograph():
    seen: dict[str, str] = {}
    for entry in _entries():
        for key in (entry["url"], entry.get("title") or entry["source_url"].split("?")[0]):
            assert key not in seen, f"{entry['slug']} and {seen[key]} share {key}: one is a stand-in"
            seen[key] = entry["slug"]


def _scope_names() -> list[str]:
    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "named_entities" and isinstance(v, list) and len(v) > 100:
                    yield v
                else:
                    yield from walk(v)
        elif isinstance(node, list):
            for v in node:
                yield from walk(v)
    return [n for n in next(walk(json.loads(SCOPE.read_text()))) if n not in NOT_SPECIMENS]


def test_every_2027_list_specimen_has_its_own_image():
    slugs = {e["slug"] for e in _entries()}
    slugs |= {re.sub(r"-(igneous|sedimentary|metamorphic)$", "", s) for s in slugs}
    names = _scope_names()
    assert len(names) == 150
    missing = [n for n in names if ALIASES.get(n, _slug(n)) not in slugs]
    assert not missing, f"no own image for: {missing}"
