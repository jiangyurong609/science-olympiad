"""Unit 0, lesson 4: the Size Score (rules 5.d, 3.b, 4.l)."""
from __future__ import annotations

from app.services.rc_course import common as C
from app.services.rc_course import derive as D
from app.services.rc_course.lessons import _h_a as H

SLUG = "rc-score-size"
SEQ = 4
TITLE = "The Size Score: Smaller Earns More"
SUMMARY = "How rule 5.d turns the three dimensions into points, why the envelope is the zero point, and what one centimeter is worth."
RULES = ["3.b", "4.l", "5.d", "5.d.tenths"]
CONTESTED = [
    {"id": "C4", "statement": "What happens to a device larger than the 3.b envelope.",
     "why": "Rule 3.b says the device must be no larger than 30.0 x 80.0 x 60.0 cm; rule 5.h.ii makes any construction violation a Tier 2 run. The manual defines no negative or reduced Size Score.",
     "reading_used": "The lesson calls an oversize device a rule 3.b violation and does not assert a Size Score for it."},
    {"id": "C10", "statement": "Whether the final position of an Elevator counts toward the height measured at the end of a run (rule 4.l).",
     "why": "Rule 4.l measures height at the conclusion of each scorable run and rule 3.b limits the device at all times; combining them is our inference.",
     "reading_used": "The lesson says height is measured at the end of the run and tells students to ask the Event Supervisor about parts that move; it does not assert a result."}]


def _size(h, w, l):
    return D.size_score_t(D.to_tenths(h), D.to_tenths(w), D.to_tenths(l))


def _fig_views(figs: C.Figures):
    pl = C.plt()
    h, w, l = 42.3, 18.6, 55.0
    fig, (a1, a2) = pl.subplots(1, 2, figsize=(9.0, 4.8), gridspec_kw={"width_ratios": [30, 80]})
    a1.add_patch(pl.Rectangle((0, 0), 30, 60, fill=False, ls="--", ec=C.C_GREY, lw=1.5))
    a1.add_patch(pl.Rectangle((0, 0), w, h, fc=C.C_BLUE, alpha=0.55, ec=C.C_INK))
    a1.set_xlim(-2, 32), a1.set_ylim(-2, 62)
    a1.set_xlabel("Width (cm)"), a1.set_ylabel("Height (cm)"), a1.set_title("Front view", fontsize=10)
    a1.set_aspect("equal")
    a2.add_patch(pl.Rectangle((0, 0), 80, 60, fill=False, ls="--", ec=C.C_GREY, lw=1.5))
    a2.add_patch(pl.Rectangle((0, 0), l, h, fc=C.C_ORANGE, alpha=0.55, ec=C.C_INK))
    a2.set_xlim(-2, 82), a2.set_ylim(-2, 62)
    a2.set_xlabel("Length (cm)"), a2.set_ylabel("Height (cm)"), a2.set_title("Side view", fontsize=10)
    a2.set_aspect("equal")
    a2.text(l / 2, h / 2, f"{l:g} x {h:g}", ha="center")
    fig.suptitle("Example device (solid) inside the 3.b envelope (dashed)", fontweight="bold")
    return figs.save(fig, "views", alt=("Front and side outline drawings to scale: the dashed rectangles are the 30 by 60 cm front and 80 by 60 cm side envelope, "
                                         "and the solid rectangles show an example device 18.6 cm wide, 55.0 cm long and 42.3 cm high inside them."),
                     label="An example device inside the envelope", note="Example: 42.3 cm high, 18.6 cm wide, 55.0 cm long. Rule 3.b limits are 60.0 high, 30.0 wide, 80.0 long.",
                     generator="matplotlib rectangles from the example dimensions")


def _fig_terms(figs: C.Figures):
    h, w, l = 42.3, 18.6, 55.0
    vals = [60 - h, 30 - w, 80 - l]
    fig, ax = figs.new(8.0, 4.8)
    bars = ax.bar(["60 - height", "30 - width", "80 - length"], vals, color=[C.C_BLUE, C.C_GREEN, C.C_ORANGE])
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.6, f"{v:.1f}", ha="center")
    ax.set_ylabel("Points")
    ax.set_xlabel("Term of the Size Score (rule 5.d)")
    ax.set_title(f"Size Score of the example device: {sum(vals):.1f} points")
    ax.set_ylim(0, 32)
    return figs.save(fig, "terms", alt="Bar chart of the three terms of the example device's Size Score: 17.7 points for height, 11.4 for width and 25.0 for length, adding to 54.1 points.",
                     label="The three terms of a Size Score", note="Each term is the envelope limit minus the measured dimension.", generator="rule 5.d terms for 42.3 x 18.6 x 55.0")


def _size_cp(b, cid, heading, dims, level, rng):
    h, w, l = dims
    key = _size(h, w, l)
    ht, wt, lt = D.to_tenths(h), D.to_tenths(w), D.to_tenths(l)
    wrong = H.pick_wrong(key, [(ht + wt + lt, "Adds the three dimensions instead of subtracting each from its limit."),
                                (600 - ht, "Scores only the height term."),
                                (key - (800 - lt), "Leaves out the length term (80 - length)."),
                                (key - (300 - wt), "Leaves out the width term (30 - width)."),
                                ((600 - ht) + (300 - lt // 2) + (800 - wt), "Matches each dimension with the wrong limit.")])
    b.check(C.numeric_checkpoint(cid, heading, f"A device within the rule 3.b limits measures {h} cm high, {w} cm wide and {l} cm long. Rule 5.d gives Size Score = (60 - height) + (30 - width) + (80 - length), in cm. What is its Size Score?",
                                 key, wrong, H.pts_t, f"(60 - {h}) + (30 - {w}) + (80 - {l}) = {key / 10:g} points.", level, rng, kind="A.size_score",
                                 inputs={"h_t": ht, "w_t": wt, "l_t": lt}, rules=["5.d", "3.b"]))


def build(figs: C.Figures) -> C.Lesson:
    b = C.LessonBuilder(SLUG, TITLE, 0, SEQ, SUMMARY, RULES, figs, minutes=20)
    rng = b.rng_for("x")
    b.opening("Scoring", "One point for every centimeter you save",
              "Rule 5.d gives the Size Score as (60 - height) + (30 - width) + (80 - length), in centimeters. The numbers 60, 30 and 80 are the "
              "envelope of rule 3.b, so the device earns the distance it stays below each limit. By the end you can compute a Size Score to 0.1 cm "
              "and say what one centimeter is worth.", ["5.d", "3.b"])
    b.cards("Reading the formula",
            "Three terms, one for each dimension. Each term is the limit minus what you measured.", [
                ("Height term", "60 - height", "The device must be no larger than 60.0 cm high (rule 3.b), so a 42.0 cm device earns 18 points here."),
                ("Width term", "30 - width", "The limit is 30.0 cm wide (rule 3.b)."),
                ("Length term", "80 - length", "The limit is 80.0 cm long (rule 3.b)."),
                ("To 0.1 cm", "How exact is the measurement?", "Rule 5.d says the dimensions are measured in 0.1 cm increments, so a Size Score can end in .1, .2 and so on."),
            ], ["5.d", "5.d.tenths", "3.b"])
    b.cards("What the formula implies",
            "Four facts follow from the arithmetic of rule 5.d. Each one is arithmetic, not a guess about how a judge will act.", [
                ("One cm is one point", "Any dimension", "Make any one dimension 1 cm smaller and the Size Score goes up exactly 1 point."),
                ("The envelope is the zero point", "A device at the limit", "A device exactly 60.0 high, 30.0 wide and 80.0 long scores 0 in Size. Rule 3.b does not allow anything larger."),
                ("The device is measured at the end of the run", "When is height taken?", "Rule 4.l: the Roller Coaster's height is measured at the conclusion of each scorable run. If a part of your device moves during a run, ask the Event Supervisor how it is measured; the manual does not say."),
                ("Oversize is not a negative score", "Over the limit", "A device larger than the envelope breaks rule 3.b. The manual does not define a negative or reduced Size Score, so do not plan on one."),
            ], ["5.d", "4.l", "3.b"])
    v = _fig_views(figs)
    t = _fig_terms(figs)
    b.gallery("An example device and its three terms", "Notice how much of the envelope the example leaves empty. Each empty centimeter is a point.", [v, t], ["5.d", "3.b"])
    key = _size(42.3, 18.6, 55.0)
    b.worked("Worked example: a Size Score to 0.1 cm",
             "A device measures 42.3 cm high, 18.6 cm wide and 55.0 cm long. What is its Size Score?",
             ["Height term: 60 - 42.3 = 17.7 points.", "Width term: 30 - 18.6 = 11.4 points.", "Length term: 80 - 55.0 = 25.0 points.",
              f"Size Score = 17.7 + 11.4 + 25.0 = {key / 10:g} points (rule 5.d)."],
             kind="A.size_score", inputs={"h_t": 423, "w_t": 186, "l_t": 550}, answer=key, rules=["5.d"])
    _size_cp(b, f"{SLUG}-c1", "Compute a Size Score", (38.0, 21.0, 49.0), "recall", rng)
    _size_cp(b, f"{SLUG}-c2", "Compute a Size Score to 0.1 cm", (35.6, 14.2, 63.8), "application", rng)
    _size_cp(b, f"{SLUG}-c3", "A near-envelope device", (58.5, 28.0, 77.4), "application", rng)
    da, db = (45.0, 20.0, 40.0), (38.0, 25.0, 60.0)
    sa, sb = _size(*da), _size(*db)
    if sa == sb:
        raise D.Refuse("tie")
    better = "A" if sa > sb else "B"
    b.check(C.checkpoint(
        f"{SLUG}-c4", "Which design scores higher?",
        "Design A is 45.0 cm high, 20.0 cm wide and 40.0 cm long. Design B is 38.0 cm high, 25.0 cm wide and 60.0 cm long. Which has the higher Size Score?",
        f"Design {better}", [(f"Design {'B' if better == 'A' else 'A'}", "Compares one dimension only; the Size Score uses all three."), ("They tie because each dimension is under its limit", "Being under the limit is required, but the score depends on how far under."),
                             ("Design B, because a longer device uses more of the envelope", "A longer device scores less, not more: the length term is 80 - length.")],
        f"Design A: {sa / 10:g} points. Design B: {sb / 10:g} points.", "application", rng, kind="A.size_compare",
        inputs={"a": [D.to_tenths(x) for x in da], "b": [D.to_tenths(x) for x in db]}, answer=better, rules=["5.d"]))
    trim = 65
    base = (430, 190, 700)
    key_t = D.size_score_t(base[0], base[1], base[2] - trim) - D.size_score_t(*base)
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c5", "Trim the long side",
        "A device is 43.0 cm high, 19.0 cm wide and 70.0 cm long. The team shortens the length by 6.5 cm and changes nothing else. How many points does the Size Score go up?",
        key_t, [(trim * 3, "Multiplies by 3 because there are three terms; only the length term changes."), (trim // 10, "Counts only the whole centimeters and drops the 0.5."),
                (trim * 2, "Doubles the change; each centimeter is worth exactly one point.")],
        H.pts_t, "Each centimeter off any dimension is worth 1 point, so 6.5 cm is 6.5 points.", "application", rng, kind="A.trim_gain",
        inputs={"h_t": base[0], "w_t": base[1], "l_t": base[2], "trim_t": trim}, rules=["5.d"]))
    b.check(C.checkpoint(
        f"{SLUG}-c6", "The zero point", "A device measures exactly 60.0 cm high, 30.0 cm wide and 80.0 cm long, the largest size rule 3.b allows. What is its Size Score?",
        "0 points", [("170 points", "That is 60 + 30 + 80, the sum of the limits, not the score at the limits."), ("60 points", "Counts only the height limit."), ("It is not allowed", "Rule 3.b allows a device exactly at the limits.")],
        "(60 - 60) + (30 - 30) + (80 - 80) = 0 points.", "recall", rng, kind="A.size_score", inputs={"h_t": 600, "w_t": 300, "l_t": 800}, answer=0, rules=["5.d", "3.b"]))
    b.check(C.numeric_checkpoint(
        f"{SLUG}-c7", "What one centimeter is worth", "A team makes its device 1 cm narrower and changes nothing else. By how many points does its Size Score rise under rule 5.d?",
        1, [(5, "Mixes up the rate with the 5 points per second of the Time Score."), (3, "Mixes up the rate with the 3 points per cm of the Loop Score."), (10, "Counts the 0.1 cm increments instead of whole centimeters.")],
        lambda v: "1 point" if v == 1 else f"{v} points", "Each term is a limit minus a dimension, so 1 cm less means 1 point more.", "recall", rng,
        kind="A.per_cm", inputs={}, rules=["5.d"]))
    b.summary(["Size Score = (60 - height) + (30 - width) + (80 - length), in cm to 0.1 cm (rule 5.d).",
               "One centimeter off any dimension is worth exactly one point.",
               "A device exactly at the rule 3.b limits scores 0 in Size; nothing larger is allowed.",
               "Height is measured at the end of each scorable run (rule 4.l); ask the Event Supervisor about parts that move."],
              "Next: Elevator and Loop points.")
    return b.done()
