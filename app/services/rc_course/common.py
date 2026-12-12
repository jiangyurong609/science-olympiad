"""Block builders, figures and the lesson container shared by every rc-* lesson module.

A lesson module is plain data plus calls into `derive.py`. It never talks to a database or a model. The
serving shape is the one the reader already renders (opening / property_cards / steps / image_gallery /
worked_example / checkpoint / summary); everything answer-revealing is kept under `spec`, which the loader
strips before storing (`rm_course_loader.served_blocks`).
"""
from __future__ import annotations

import hashlib
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.services.rc_course import rules as R
from app.services.rc_course.derive import Refuse, fnum, safe_round  # noqa: F401  (re-exported for lesson modules)

MEDIA_DIR = Path(__file__).resolve().parents[2] / "static" / "media" / "roller-coaster-2027-course"
MEDIA_URL = "/static/media/roller-coaster-2027-course"
FIG_LICENSE = "self-drawn"
FIG_ATTRIBUTION = "Science Olympiad Platform, drawn from the lesson's own worked data"
GENERATED_BY = "rc_course_computed_v1"
COURSE_VERSION = "rc-course-2027-v1"

# colour-blind-safe palette shared by every figure
C_BLUE = "#1f77b4"
C_ORANGE = "#d95f02"
C_GREEN = "#2a7f3f"
C_RED = "#c0392b"
C_PURPLE = "#6a3d9a"
C_GREY = "#7f7f7f"
C_LIGHT = "#d9d9d9"
C_INK = "#222222"
C_GOLD = "#b8860b"

BANNED_STUDENT_TEXT = re.compile(
    r"the (passage|source packet|supplied (evidence|material))|according to the source|"
    r"\b(figure|graph|map|table|image|diagram)\s+\d+\b|available evidence|not stated in", re.I)


def rng_for(slug: str, salt: str = "") -> random.Random:
    seed = int(hashlib.sha256(f"{slug}|{salt}".encode()).hexdigest()[:12], 16)
    return random.Random(seed)


def norm_choice(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip().casefold()


# ----------------------------------------------------------------------------- checkpoints
def checkpoint(cid: str, heading: str, stem: str, correct: str, distractors: list[tuple[str, str]],
               explanation: str, level: str, rng: random.Random, *, kind: str, inputs: dict | None = None,
               answer=None, rules: list[str] | None = None) -> dict:
    """One gradeable four-choice checkpoint. `distractors` is exactly three (text, misconception) pairs.

    `kind`/`inputs`/`answer` go under `spec` so a test can re-derive the key; `spec` is stripped on import.
    Refuses duplicate choices (a tie the key cannot survive)."""
    if len(distractors) != 3:
        raise Refuse(f"{cid}: need exactly 3 distractors, got {len(distractors)}")
    if level not in {"recall", "application", "transfer"}:
        raise Refuse(f"{cid}: bad cognitive level {level!r}")
    texts = [correct] + [d[0] for d in distractors]
    if len({norm_choice(t) for t in texts}) != 4:
        raise Refuse(f"{cid}: duplicate choice text {texts}")
    if not explanation.strip():
        raise Refuse(f"{cid}: empty explanation")
    for rid in rules or []:
        if rid not in R.RULES:
            raise Refuse(f"{cid}: unknown rule {rid!r}")
    order = list(range(4))
    rng.shuffle(order)
    choices = [texts[i] for i in order]
    correct_index = order.index(0)
    misconception = {str(new): distractors[old - 1][1] for new, old in enumerate(order) if old != 0}
    return {
        "type": "checkpoint", "id": cid, "heading": heading, "question": stem, "choices": choices,
        "correct_index": correct_index, "explanation": explanation, "misconception_by_choice": misconception,
        "cognitive_level": level, "generated_by": GENERATED_BY,
        "spec": {"kind": kind, "inputs": inputs or {}, "answer": answer, "rules": list(rules or [])},
    }


def numeric_checkpoint(cid, heading, stem, answer, wrong: list[tuple[float, str]], fmt, explanation, level, rng, *,
                       kind, inputs=None, rules=None) -> dict:
    """Numeric key plus three computed wrong-method values. Refuses when a wrong value formats like the key."""
    return checkpoint(cid, heading, stem, fmt(answer), [(fmt(v), m) for v, m in wrong], explanation, level, rng,
                      kind=kind, inputs=inputs, answer=answer, rules=rules)


# ----------------------------------------------------------------------------- figures
@dataclass
class FigureRef:
    slug: str
    name: str
    alt: str
    label: str
    note: str
    generator: str
    filename: str = ""
    data: dict = field(default_factory=dict)

    @property
    def url(self) -> str:
        return f"{MEDIA_URL}/{self.filename}"

    def as_image(self) -> dict:
        return {"url": self.url, "alt": self.alt, "label": self.label, "note": self.note,
                "attribution": FIG_ATTRIBUTION, "license": FIG_LICENSE}


def plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as _plt
    _plt.rcParams.update({
        "font.size": 10, "axes.titlesize": 11.5, "axes.titleweight": "bold", "axes.labelsize": 10,
        "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
        "figure.dpi": 100, "axes.grid": False})
    return _plt


class Figures:
    """Saves a lesson's figures. `write=False` returns refs without drawing (tests, dry runs)."""

    def __init__(self, slug: str, write: bool = True, media_dir: Path | None = None):
        self.slug = slug
        self.write = write
        self.media_dir = Path(media_dir or MEDIA_DIR)
        self.refs: list[FigureRef] = []

    def new(self, w: float = 8.0, h: float = 6.0, **kw):
        fig, ax = plt().subplots(figsize=(w, h), **kw)
        return fig, ax

    def save(self, fig, name: str, *, alt: str, label: str, note: str, generator: str, data: dict | None = None) -> FigureRef:
        """Every figure needs labelled axes (the caller sets them), alt text, a label and a note."""
        ref = FigureRef(slug=self.slug, name=name, alt=alt, label=label, note=note, generator=generator,
                        filename=f"{self.slug}-{name}.png", data=data or {})
        if self.write:
            self.media_dir.mkdir(parents=True, exist_ok=True)
            fig.savefig(self.media_dir / ref.filename, format="png", dpi=125, facecolor="white",
                        metadata={"Software": None}, bbox_inches="tight", pad_inches=0.15)
        plt().close(fig)
        self.refs.append(ref)
        return ref


# ----------------------------------------------------------------------------- lesson container
@dataclass
class Lesson:
    slug: str
    title: str
    unit: int
    sequence: int
    summary: str
    rules: list[str]
    blocks: list[dict] = field(default_factory=list)
    figures: list[FigureRef] = field(default_factory=list)
    minutes: int = 20
    physics: bool = True            # also rests on standard physics (listed in the citations)


class LessonBuilder:
    """Assembles a lesson in teaching order. Checkpoints are placed after the teaching they test by the
    caller's call order, so add teaching first and the checks after it."""

    def __init__(self, slug: str, title: str, unit: int, sequence: int, summary: str, rules: list[str],
                 figs: Figures, *, minutes: int = 20, physics: bool = True):
        self.lesson = Lesson(slug=slug, title=title, unit=unit, sequence=sequence, summary=summary,
                             rules=rules, minutes=minutes, physics=physics)
        self.figs = figs
        self.rng = rng_for(slug)
        self._n = {"cards": 0, "steps": 0, "ex": 0, "gal": 0}

    @property
    def slug(self) -> str:
        return self.lesson.slug

    def rng_for(self, salt: str) -> random.Random:
        return rng_for(self.slug, salt)

    def _bid(self, kind: str) -> str:
        self._n[kind] += 1
        return f"{self.slug}-{kind}-{self._n[kind]}"

    def opening(self, kicker: str, heading: str, body: str, rules: list[str] | None = None):
        self.lesson.blocks.append({"type": "opening", "kicker": kicker, "heading": heading, "body": body,
                                   "spec": {"rules": rules or []}})

    def cards(self, heading: str, body: str, cards: list[tuple[str, str, str]], rules: list[str] | None = None):
        """cards: (name, cue, detail)."""
        self.lesson.blocks.append({
            "id": self._bid("cards"), "type": "property_cards", "heading": heading, "body": body,
            "cards": [{"name": n, "cue": c, "detail": d} for n, c, d in cards], "spec": {"rules": rules or []}})

    def steps(self, heading: str, steps: list[tuple[str, str]], body: str = "", rules: list[str] | None = None):
        blk = {"id": self._bid("steps"), "type": "steps", "heading": heading,
               "steps": [{"label": l, "detail": d} for l, d in steps], "spec": {"rules": rules or []}}
        if body:
            blk["body"] = body
        self.lesson.blocks.append(blk)

    def gallery(self, heading: str, body: str, refs: list[FigureRef], rules: list[str] | None = None):
        self.lesson.blocks.append({
            "id": self._bid("gal"), "type": "image_gallery", "kicker": "Look closely", "heading": heading,
            "body": body, "images": [r.as_image() for r in refs],
            "spec": {"figures": [r.filename for r in refs], "rules": rules or []}})

    def worked(self, heading: str, prompt: str, steps: list[str], *, kind: str, inputs: dict | None = None,
               answer=None, rules: list[str] | None = None):
        if len(steps) < 3:
            raise Refuse(f"worked example {heading!r} needs at least three steps")
        self.lesson.blocks.append({
            "id": self._bid("ex"), "type": "worked_example", "heading": heading, "prompt": prompt, "steps": steps,
            "generated_by": GENERATED_BY,
            "spec": {"kind": kind, "inputs": inputs or {}, "answer": answer, "rules": rules or []}})

    def check(self, block: dict):
        self.lesson.blocks.append(block)

    def summary(self, points: list[str], next_step: str, heading: str = "What to carry with you"):
        self.lesson.blocks.append({"type": "summary", "heading": heading, "points": points, "next_step": next_step,
                                   "spec": {"rules": []}})

    def done(self) -> Lesson:
        self.lesson.figures = list(self.figs.refs)
        return self.lesson


# ----------------------------------------------------------------------------- shared text helpers
def pts(n: int | float) -> str:
    n = int(n) if float(n).is_integer() else n
    return f"{n} point" + ("" if n == 1 else "s")


def cm(t: int) -> str:
    from app.services.rc_course.derive import fmt_tenths
    return f"{fmt_tenths(t)} cm"
