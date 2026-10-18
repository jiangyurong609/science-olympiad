"""Shared helpers for the computed lesson modules."""
from __future__ import annotations

import hashlib
import math
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

LETTERS = "ABCDEFGH"
MEDIA_DIR = Path(__file__).resolve().parents[2] / "static" / "media" / "dynamic-planet-2027-course"
MEDIA_URL = "/static/media/dynamic-planet-2027-course"
FIG_LICENSE = "Original work (self-drawn for this course)"
FIG_ATTRIBUTION = "Science Olympiad Platform, drawn from the lesson's own worked data"

# one colour-blind-safe palette for every figure in the course
C_WATER = "#1f77b4"
C_WATER_LIGHT = "#a6cee3"
C_ORANGE = "#d95f02"
C_GREEN = "#2a7f3f"
C_BROWN = "#8c6239"
C_SAND = "#e8d5a3"
C_CLAY = "#a9a08f"
C_ROCK = "#7f7f7f"
C_ROCK_LIGHT = "#d9d9d9"
C_RED = "#c0392b"
C_PURPLE = "#6a3d9a"
C_INK = "#222222"


class Refuse(Exception):
    """The scenario or item cannot be keyed without a tie, a boundary case or an ambiguity."""


def rng_for(slug: str, salt: str = "") -> random.Random:
    """Deterministic RNG: the same lesson always gets the same numbers."""
    seed = int(hashlib.sha256(f"{slug}|{salt}".encode()).hexdigest()[:12], 16)
    return random.Random(seed)


def fnum(v: float, d: int = 0) -> str:
    """Stable number text: fixed decimals, thousands separators, no negative zero."""
    s = f"{v:.{d}f}"
    if float(s) == 0:
        s = f"{0.0:.{d}f}"
    whole, _, frac = s.partition(".")
    sign = "-" if whole.startswith("-") else ""
    whole = whole.lstrip("-")
    whole = f"{int(whole):,}"
    return f"{sign}{whole}" + (f".{frac}" if frac else "")


def safe_round(v: float, d: int) -> float:
    """Round, refusing a value so close to a rounding midpoint that students could land either way."""
    scaled = abs(v) * 10 ** d
    if abs((scaled - math.floor(scaled)) - 0.5) < 1e-6:
        raise Refuse(f"value {v!r} sits on a rounding midpoint at {d} decimals")
    return round(v, d)


def norm_choice(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip().casefold()


# ----------------------------------------------------------------------------- checkpoints

def checkpoint(
    cid: str, heading: str, stem: str, correct: str, distractors: list[tuple[str, str]],
    explanation: str, level: str, rng: random.Random, *, computed: dict | None = None,
    cite_terms: list[str] | None = None,
) -> dict:
    """Build one gradeable four-choice checkpoint with a computed/looked-up key.

    `distractors` is exactly three (text, misconception) pairs. The misconception names the
    reasoning error that leads to that choice; it is what the student is told for a wrong pick.
    Raises Refuse when two choices are the same text (a tie the key cannot survive).

    `computed` documents how the key was obtained so a test can re-derive it:
    {"kind": <derive.DERIVE key or "table:<name>">, "inputs": {...}, "answer": <raw value>}.
    `cite_terms` are words the enrichment step uses to pick which source passages the block cites.
    """
    if len(distractors) != 3:
        raise Refuse(f"{cid}: need exactly 3 distractors, got {len(distractors)}")
    if level not in {"recall", "application", "transfer"}:
        raise Refuse(f"{cid}: bad cognitive level {level!r}")
    texts = [correct] + [d[0] for d in distractors]
    if len({norm_choice(t) for t in texts}) != 4:
        raise Refuse(f"{cid}: duplicate choice text {texts}")
    if not explanation.strip():
        raise Refuse(f"{cid}: empty explanation")
    order = list(range(4))
    rng.shuffle(order)
    choices = [texts[i] for i in order]
    correct_index = order.index(0)
    misconception = {}
    for new_pos, old_pos in enumerate(order):
        if old_pos != 0:
            misconception[str(new_pos)] = distractors[old_pos - 1][1]
    block = {
        "type": "checkpoint", "id": cid, "heading": heading, "question": stem,
        "choices": choices, "correct_index": correct_index, "explanation": explanation,
        "misconception_by_choice": misconception, "cognitive_level": level,
        "generated_by": "fw_course_computed_v1",
    }
    if computed:
        block["computed"] = computed
    if cite_terms:
        block["cite_terms"] = cite_terms
    return block


def numeric_choices(
    cid: str, heading: str, stem: str, answer: float, wrong: list[tuple[float, str]],
    fmt, explanation: str, level: str, rng: random.Random, *, computed: dict | None = None,
    cite_terms: list[str] | None = None,
) -> dict:
    """A numeric checkpoint whose distractors are COMPUTED common errors.

    `wrong` is three (value, misconception) pairs: each value is what a student gets by making
    that specific mistake. Refuses when a wrong value formats to the same text as the key (the
    error lands inside the rounding), so no distractor can also be correct.
    """
    return checkpoint(
        cid, heading, stem, fmt(answer), [(fmt(v), m) for v, m in wrong], explanation, level,
        rng, computed=computed or {"answer": answer}, cite_terms=cite_terms)


def match_item(
    cid: str, heading: str, rows: list[dict], i: int, rng: random.Random, *,
    direction: str = "desc_to_term", level: str = "recall", cite_terms: list[str] | None = None,
    lead: str | None = None,
) -> dict:
    """A matching item whose key comes straight from a vetted table.

    `rows` are {"term", "desc"} (optional "group": confusable terms share a group and are
    preferred as distractors). `direction="desc_to_term"` shows the description and asks for the
    term; `"term_to_desc"` shows the term and asks for its description. Each distractor's
    misconception is the OTHER row's own definition, so it is true by construction.
    """
    row = rows[i]
    others = [r for j, r in enumerate(rows) if j != i and norm_choice(r["term"]) != norm_choice(row["term"])
              and norm_choice(r["desc"]) != norm_choice(row["desc"])]
    same = [r for r in others if row.get("group") and r.get("group") == row.get("group")]
    rest = [r for r in others if r not in same]
    rng.shuffle(same)
    rng.shuffle(rest)
    picks = (same + rest)[:3]
    if len(picks) < 3:
        raise Refuse(f"{cid}: table too small for distractors")
    if direction == "desc_to_term":
        stem = (lead or "Which term matches this description?") + f" {row['desc']}"
        correct = row["term"]
        wrong = [(r["term"], f"{r['term']} means: {r['desc']} That is not what the description says.")
                 for r in picks]
        explanation = f"{row['term']}: {row['desc']}"
    else:
        stem = (lead or "Which description matches the term") + f" \"{row['term']}\"?"
        correct = row["desc"]
        wrong = [(r["desc"], f"That describes {r['term']}, not {row['term']}.") for r in picks]
        explanation = f"{row['term']}: {row['desc']}"
    return checkpoint(cid, heading, stem, correct, wrong, explanation, level, rng,
                      computed={"kind": "table:match", "term": row["term"], "direction": direction},
                      cite_terms=cite_terms)


def worked_example(heading: str, prompt: str, steps: list[str], *, cite_terms: list[str] | None = None,
                   computed: dict | None = None) -> dict:
    if len(steps) < 3:
        raise Refuse(f"worked example {heading!r} needs at least three steps")
    block = {"type": "worked_example", "heading": heading, "prompt": prompt, "steps": steps,
             "generated_by": "fw_course_computed_v1"}
    if cite_terms:
        block["cite_terms"] = cite_terms
    if computed:
        block["computed"] = computed
    return block


# ----------------------------------------------------------------------------- figures

@dataclass
class FigureRef:
    slug: str            # lesson slug
    name: str            # short name, unique within the lesson
    alt: str
    label: str
    note: str
    generator: str
    seed: str = ""
    filename: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def url(self) -> str:
        return f"{MEDIA_URL}/{self.filename}"

    def as_image(self) -> dict:
        return {"url": self.url, "alt": self.alt, "label": self.label, "note": self.note,
                "attribution": FIG_ATTRIBUTION, "license": FIG_LICENSE}


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 10, "axes.titlesize": 11.5, "axes.titleweight": "bold",
        "axes.labelsize": 10, "font.family": "DejaVu Sans",
        "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
        "axes.grid": False, "svg.fonttype": "none"})
    return plt


class Figures:
    """Saves a lesson's figures. `write=False` (tests, dry runs) returns refs without drawing."""

    def __init__(self, slug: str, write: bool = True, media_dir: Path | None = None):
        self.slug = slug
        self.write = write
        self.media_dir = Path(media_dir or MEDIA_DIR)
        self.refs: list[FigureRef] = []

    def new(self, w: float = 8.0, h: float = 6.0, **kw):
        """A fresh 4:3 canvas (the reader shows images at 4:3)."""
        plt = _plt()
        fig, ax = plt.subplots(figsize=(w, h), **kw)
        return fig, ax

    def save(self, fig, name: str, *, alt: str, label: str, note: str, generator: str,
             seed: str = "") -> FigureRef:
        ref = FigureRef(slug=self.slug, name=name, alt=alt, label=label, note=note,
                        generator=generator, seed=seed,
                        filename=f"{self.slug.removeprefix('fw-')}-{name}.png")
        if self.write:
            self.media_dir.mkdir(parents=True, exist_ok=True)
            fig.savefig(self.media_dir / ref.filename, format="png", dpi=125,
                        facecolor="white", metadata={"Software": None},
                        bbox_inches="tight", pad_inches=0.15)
        import matplotlib.pyplot as plt
        plt.close(fig)
        self.refs.append(ref)
        return ref


# ----------------------------------------------------------------------------- lesson extras

@dataclass
class LessonExtras:
    figures: list[FigureRef] = field(default_factory=list)
    worked_examples: list[dict] = field(default_factory=list)
    checkpoints: list[dict] = field(default_factory=list)
    teaching: list[dict] = field(default_factory=list)   # extra property_cards a checkpoint's term needs (grounded via cite_terms)
    facts: dict = field(default_factory=dict)       # computed numbers a test can re-derive
    figure_intro: str = ""                           # one sentence for the gallery block body

    def gallery_block(self, slug: str, heading: str = "See it in data") -> dict | None:
        if not self.figures:
            return None
        return {
            "type": "image_gallery", "id": f"fw-gallery-{slug.removeprefix('fw-')}",
            "kicker": "Look closely", "heading": heading,
            "body": self.figure_intro or "Read each drawing before the questions that use it.",
            "images": [f.as_image() for f in self.figures],
            "figure_ids": [f.filename for f in self.figures],
        }


@dataclass
class BuildCtx:
    slug: str
    figs: Figures

    def rng(self, salt: str = "") -> random.Random:
        return rng_for(self.slug, salt)
