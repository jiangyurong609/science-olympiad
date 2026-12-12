"""No-figure items of the ORIGINAL Roller Coaster B 2027 practice tests: computed calculation templates.

Every number is drawn by the generator and printed in the stem; every key is computed by `rc_course.derive` /
`rc_course.legality` / `rc_course.rulefacts` (never asked of a model). Each item records
`spec = {"template", "params", "mode"}` so tests/test_rc_original_tests.py can re-derive the key with an independent
oracle. A scenario that would need a tie, a rounding midpoint, a value that depends on how 'full second' is read
(rule 5.e, see contested_facts.json) or a wrong-method value inside the tolerance raises `Refuse`.

This event has no real written paper, so there is no past test to copy: the item mix is set by the rules' own
score structure and topic list (see rc_exam_profile).
"""
from __future__ import annotations

import math

from app.services.dp_core import Refuse, fnum, mc_item, numeric_item, safe_round
from app.services.rc_course import derive as D
from app.services.rc_course import legality
from app.services.rc_course import rules as R
from app.services.rc_course import rulefacts

LEVEL_TARGETS = {"Regional": list(range(30, 61, 5)), "State": list(range(30, 61, 2)), "National": list(range(30, 61))}
G = D.G


def _guard(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except D.Refuse as exc:
        raise Refuse(str(exc)) from exc


def _distinct_errors(key, d, errors):
    """Drop a wrong-method value that coincides with the key at the item's precision (it would score as correct)."""
    tol = max(0.5 * 10 ** (-d), 0.01 * abs(key)) + 1e-9
    kept = [(v, lbl) for v, lbl in errors if abs(v - key) > tol]
    if len(kept) < 2:
        raise Refuse("fewer than two distinct wrong methods")
    return kept


def _num_or_mc(rng, mode, *, template, params, topic, ask, stem_num, stem_mc, key, d, errors, unit, points_num, tier, why,
               extra_wrong=(0.5, 2.0, 1.25, 0.8)):
    errors = _distinct_errors(safe_round(key, d), d, errors)
    if mode == "numeric":
        it = numeric_item(kind="calc", topic=topic, ask=ask, stem=stem_num, key=key, d=d, points=points_num, tier=tier,
                          errors=errors, needs_figure=False, why=why)
    else:
        answer = safe_round(key, d)
        if answer <= 0:
            raise Refuse(f"{ask}: key {answer} is not positive")
        wrong = [(f"{fnum(v, d)} {unit}".strip(), lbl) for v, lbl in errors]
        for f in extra_wrong:
            wrong.append((f"{fnum(answer * f, d)} {unit}".strip(), "scaled"))
        for v, lbl in errors:
            if abs(safe_round(v, d) - answer) < 10 ** (-d) / 2:
                raise Refuse(f"{ask}: wrong method '{lbl}' equals the key at display precision")
        it = mc_item(kind="calc", topic=topic, ask=ask, stem=stem_mc, key_text=f"{fnum(answer, d)} {unit}".strip(), key_value=answer,
                     wrong=wrong, rng=rng, points=2.0, tier=tier, needs_figure=False, why=why)
    it["spec"] = {"template": template, "params": params, "mode": mode}
    return it


def _cmt(t: int) -> str:
    return D.fmt_tenths(t)


# ----------------------------------------------------------------------------- scoring (rules 5.a-5.i)
def t_size_score(rng, mode):
    h, w, l = rng.randrange(180, 560), rng.randrange(80, 290), rng.randrange(300, 780)
    p = {"h_t": h, "w_t": w, "l_t": l}
    key = _guard(D.size_score_t, h, w, l) / 10
    errs = [((h + w + l) / 10, "dimensions added instead of subtracted from the limits"),
            ((D.ENVELOPE_H_T - h + D.ENVELOPE_W_T - w) / 10 if hasattr(D, "ENVELOPE_H_T") else (600 - h + 300 - w) / 10, "length term left out"),
            ((800 - h + 300 - w + 600 - l) / 10, "the 80 and 60 swapped between length and height")]
    base = f"A Roller Coaster measures {_cmt(h)} cm high, {_cmt(w)} cm wide and {_cmt(l)} cm long when it sits flat. Using rule 5.d, what is its Size Score?"
    return _num_or_mc(rng, mode, template="size_score", params=p, topic="scoring", ask="size_score", key=key, d=1, errors=errs, unit="points",
                      points_num=2, tier="easy", stem_num=base + " Give the number only, in points, to one decimal place.", stem_mc=base,
                      why=f"(60 - {_cmt(h)}) + (30 - {_cmt(w)}) + (80 - {_cmt(l)}) = {key:.1f}.")


def t_time_score(rng, mode):
    level = rng.choice(list(LEVEL_TARGETS))
    T = rng.choice(LEVEL_TARGETS[level])
    secs = rng.randrange(max(8, T - 14), min(2 * T - 3, T + 12))
    frac = rng.choice([0, 0, 10, 20, 30, 40])
    cs = secs * 100 + frac
    if not _guard(D.time_reading_safe, cs, T):
        raise Refuse("reading-dependent run time")
    p = {"target_s": T, "run_cs": cs}
    key = _guard(D.time_score, cs, T)
    if key <= 0:
        raise Refuse("non-positive time score")
    bonus_only = 5 * (cs // 100)
    errs = [(bonus_only, "every full second counted as bonus, even those past the target"),
            (5 * min(cs // 100, T) + 5 * max(0, cs // 100 - T), "penalty added instead of subtracted"),
            (5 * min(cs // 100, T), "penalty ignored")]
    base = (f"At a {level} tournament the Target Time is {T} s. A scorable run finishes (the ball crosses the Finish Line) with a Run Time of {D.fmt_cs(cs)} s. "
            f"Using rule 5.e, what is the Time Score?")
    return _num_or_mc(rng, mode, template="time_score", params=p, topic="scoring", ask="time_score", key=key, d=0, errors=errs, unit="points",
                      points_num=2, tier="easy", stem_num=base + " Give the number only, in points.", stem_mc=base,
                      why=f"Run Time {D.fmt_cs(cs)} s completes {cs // 100} full seconds (rounded down). Bonus 5 x {min(cs // 100, T)} = {5 * min(cs // 100, T)}; penalty 5 x {max(0, cs // 100 - T)} = {5 * max(0, cs // 100 - T)}; Time Score {key}.")


def t_elev_loop(rng, mode):
    ok = rng.choice([(1,), (2,), (1, 2)])
    failed = [t for t in (1, 2) if t not in ok]
    loop = rng.randrange(80, 260)
    if loop % 10 == 0:
        raise Refuse("whole-cm loop height: floor and exact value coincide")
    p = {"elevators": list(ok), "loop_t": loop}
    key = _guard(D.elevator_score, ok) + _guard(D.loop_score, loop)
    parts = [f"its Type {t} Elevator met every requirement of rule 3.j, lifted the ball at least 10 cm and the ball kept travelling" for t in ok]
    parts += [f"its Type {t} Elevator jammed and the ball never reached the track at the top" for t in failed]
    wrong_e = 50 * 2
    errs = [(_guard(D.elevator_score, ok) + 3 * loop / 10, "loop height not rounded down to whole centimeters"),
            (wrong_e + _guard(D.loop_score, loop), "both Elevator types counted"),
            (_guard(D.elevator_score, ok) + 3 * (loop // 10 + 1), "loop height rounded up")]
    if len(ok) == 2:
        errs[1] = (50 + _guard(D.loop_score, loop), "only one Elevator counted")
    base = (f"In a scorable run {' and '.join(parts)}. The ball completed its Loop (it met every requirement of rule 3.k), whose height from the POI to the highest inside point "
            f"is labeled {_cmt(loop)} cm. Using rules 5.f and 5.g, what are the Elevator Score and Loop Score together?")
    return _num_or_mc(rng, mode, template="elev_loop", params=p, topic="scoring", ask="elev_loop", key=key, d=1, errors=errs, unit="points",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in points.", stem_mc=base,
                      why=f"Elevator {_guard(D.elevator_score, ok)} + Loop 3 x {loop // 10} whole cm = {key}.")


def _sheet(rng, target):
    h, w, l = rng.randrange(220, 540), rng.randrange(100, 290), rng.randrange(350, 780)
    secs = rng.randrange(max(10, target - 12), min(2 * target - 4, target + 9))
    cs = secs * 100 + rng.choice([0, 10, 20, 30, 40])
    if not D.time_reading_safe(cs, target):
        raise Refuse("reading-dependent")
    elev = rng.choice([(), (1,), (2,), (1, 2)])
    loop = rng.choice([None, rng.randrange(60, 240)])
    return {"h_t": h, "w_t": w, "l_t": l, "run_cs": cs, "target_s": target, "finished": True, "elevators": list(elev), "loop_t": loop}


def _run(d):
    return D.Run(d["h_t"], d["w_t"], d["l_t"], d["run_cs"], d["target_s"], d["finished"], tuple(d["elevators"]), d["loop_t"])


def _sheet_text(i, d):
    el = "no Elevator succeeded" if not d["elevators"] else "Elevator type" + ("s " if len(d["elevators"]) > 1 else " ") + " and ".join(map(str, d["elevators"])) + " succeeded"
    lp = "no Loop" if d["loop_t"] is None else f"a completed Loop of height {_cmt(d['loop_t'])} cm"
    return (f"{i}: {_cmt(d['h_t'])} cm high, {_cmt(d['w_t'])} cm wide, {_cmt(d['l_t'])} cm long; Run Time {D.fmt_cs(d['run_cs'])} s; "
            f"{el}; {lp}.")


def t_run_score(rng, mode):
    T = rng.choice(LEVEL_TARGETS["State"])
    d = _sheet(rng, T)
    p = {"sheet": d}
    key = _guard(lambda: _run(d).score_t()) / 10
    r = _run(d)
    errs = [((r.score_t() - 10 * r.time_pts()) / 10, "Time Score left out"),
            (key + r.size_t() / 10 * 0 + (50 * len(d["elevators"]) if d["elevators"] else 20), "components double-counted"),
            ((r.score_t() - r.size_t()) / 10, "Size Score left out")]
    base = (f"The Target Time is {T} s. One scorable run was recorded: {_sheet_text('Run', d)} Using rule 5.c, what is its Run Score?")
    return _num_or_mc(rng, mode, template="run_score", params=p, topic="scoring", ask="run_score", key=key, d=1, errors=errs, unit="points",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, in points, to one decimal place.", stem_mc=base,
                      why=f"Size {r.size_t() / 10} + Time {r.time_pts()} + Elevators {D.elevator_score(d['elevators'])} + Loop {D.loop_score(d['loop_t'])}.")


def t_final_score(rng, mode):
    T = rng.choice(LEVEL_TARGETS["Regional"])
    a, b = _sheet(rng, T), _sheet(rng, T)
    sa, sb = _run(a).score_t(), _run(b).score_t()
    if abs(sa - sb) < 100:
        raise Refuse("two runs too close: the 'which run' reading is not robust")
    p = {"sheets": [a, b]}
    key = max(sa, sb) / 10
    errs = [((sa + sb) / 10, "the two Run Scores added"), (min(sa, sb) / 10, "the lower Run Score taken"),
            ((sa + sb) / 20, "the two Run Scores averaged")]
    base = (f"The Target Time is {T} s. A team made two scorable runs. {_sheet_text('Run 1', a)} {_sheet_text('Run 2', b)} "
            f"Using rules 5.b and 5.c, what is the team's Final Score?")
    return _num_or_mc(rng, mode, template="final_score", params=p, topic="scoring", ask="final_score", key=key, d=1, errors=errs, unit="points",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, in points, to one decimal place.", stem_mc=base,
                      why=f"Run scores {sa / 10} and {sb / 10}; the higher counts.")


def t_unfinished(rng, mode):
    T = rng.choice(LEVEL_TARGETS["State"])
    h, w, l = rng.randrange(250, 520), rng.randrange(120, 280), rng.randrange(400, 760)
    loop = rng.randrange(70, 200)
    if loop % 10 == 0:
        raise Refuse("whole-cm loop")
    p = {"h_t": h, "w_t": w, "l_t": l, "loop_t": loop, "elevators": [1], "target_s": T}
    size = _guard(D.size_score_t, h, w, l)
    key = (size + 10 * (D.elevator_score([1]) + D.loop_score(loop))) / 10
    errs = [(key + 5 * T / 1, "a Time Score added although the ball never finished"), ((size + 10 * D.loop_score(loop)) / 10, "Elevator points dropped"),
            (size / 10, "everything except the Size Score dropped")]
    base = (f"The Target Time is {T} s. In a scorable run the Type 1 Elevator lifted the ball at least 10 cm and the ball kept travelling, the ball then completed a Loop meeting every requirement of rule 3.k, "
            f"of height {_cmt(loop)} cm, and the ball stopped on a flat section and never crossed the Finish Line. The device measured {_cmt(h)} cm high, "
            f"{_cmt(w)} cm wide and {_cmt(l)} cm long. Using rules 4.k and 5.c, what is the Run Score?")
    return _num_or_mc(rng, mode, template="unfinished", params=p, topic="scoring", ask="unfinished_run", key=key, d=1, errors=errs, unit="points",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, in points, to one decimal place.", stem_mc=base,
                      why="No finish gives a Time Score of zero (4.k); Size, Elevator and Loop still count.")


def _design_score(d, T):
    return D.Run(d["h_t"], d["w_t"], d["l_t"], d["cs"], T, True, tuple(d["elev"]), d["loop_t"]).score_t()


def t_best_design(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    T = rng.choice(LEVEL_TARGETS["State"])
    designs = []
    for name in "ABCD":
        secs = rng.randrange(max(10, T - 10), T + 6)
        d = {"name": name, "h_t": rng.randrange(220, 520), "w_t": rng.randrange(100, 280), "l_t": rng.randrange(380, 760),
             "cs": secs * 100 + rng.choice([0, 10, 20, 30]), "elev": rng.choice([[], [1], [2]]), "loop_t": rng.choice([None, rng.randrange(60, 220)])}
        if not D.time_reading_safe(d["cs"], T):
            raise Refuse("reading-dependent")
        designs.append(d)
    scores = {d["name"]: _design_score(d, T) for d in designs}
    ordered = sorted(scores.values(), reverse=True)
    if ordered[0] - ordered[1] < 80:
        raise Refuse("best design not clear enough")
    win = max(scores, key=scores.get)
    lines = " ".join(f"Design {d['name']}: {_cmt(d['h_t'])} x {_cmt(d['w_t'])} x {_cmt(d['l_t'])} cm (high x wide x long), Run Time {D.fmt_cs(d['cs'])} s, "
                     f"{'no Elevator' if not d['elev'] else 'a successful Type ' + str(d['elev'][0]) + ' Elevator'}, "
                     f"{'no Loop' if d['loop_t'] is None else 'a completed Loop ' + _cmt(d['loop_t']) + ' cm high'}." for d in designs)
    stem = f"The Target Time is {T} s. Each design below completed one finishing scorable run. {lines} Which design has the highest Run Score?"
    wrong = [(f"Design {n}", f"Design {n} scores {scores[n] / 10:.1f}, below the best.") for n in "ABCD" if n != win]
    it = mc_item(kind="calc", topic="scoring", ask="best_design", stem=stem, key_text=f"Design {win}", key_value=win, wrong=wrong, rng=rng, points=3.0,
                 tier="hard", needs_figure=False, why="Run Scores: " + ", ".join(f"Design {n} = {scores[n] / 10:.1f}" for n in "ABCD") + ".")
    it["spec"] = {"template": "best_design", "params": {"T": T, "designs": designs}, "mode": mode}
    return it


def t_tradeoff(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    options = []
    # (a) add an Elevator: +50 for a type, costs dh cm of height and dl cm of length (1 point per cm, rule 5.d)
    dh, dl = rng.randrange(8, 30), rng.randrange(0, 25)
    options.append(("add a Type 1 Elevator that raises the device height by %d cm and its length by %d cm" % (dh, dl), 50 - dh - dl))
    # (b) add a loop of height L that raises the device height by x cm
    L, x = rng.randrange(9, 22), rng.randrange(4, 24)
    options.append(("add a Loop %d cm high that raises the device height by %d cm" % (L, x), 3 * L - x))
    # (c) trim length
    t = rng.randrange(1, 12)
    options.append(("trim %d cm off the length of the device with no other change" % t, t))
    # (d) change the run time by whole seconds toward the target
    s = rng.randrange(1, 6)
    options.append(("move the Run Time %d full seconds closer to the Target Time (still on the same side)" % s, 5 * s))
    gains = [g for _, g in options]
    if len(set(gains)) != 4:
        raise Refuse("tie between options")
    top = sorted(gains, reverse=True)
    if top[0] - top[1] < 5:
        raise Refuse("best option not clear")
    best = max(options, key=lambda o: o[1])
    stem = ("A team has one more hour of work and can do exactly one of these, using the exchange rates of rules 5.d to 5.g "
            "(1 point per centimeter of device size, 5 points per full second of Time Score, 50 points per Elevator type, 3 points per whole centimeter of Loop). "
            "Assume each change works as described and nothing else changes. Which gives the largest gain in Run Score?")
    stem += " " + " ".join(f"({'abcd'[i]}) {o[0]};" for i, o in enumerate(options))
    letters = {o[0]: "abcd"[i] for i, o in enumerate(options)}
    wrong = [(f"({letters[o[0]]}) {o[0].split(' that ')[0] if ' that ' in o[0] else o[0]}", f"That option nets {g} points, less than the best.") for o, g in zip(options, gains) if o is not best]
    key_text = f"({letters[best[0]]}) {best[0].split(' that ')[0] if ' that ' in best[0] else best[0]}"
    it = mc_item(kind="calc", topic="scoring", ask="tradeoff", stem=stem, key_text=key_text, key_value=best[1], wrong=wrong, rng=rng, points=3.0,
                 tier="hard", needs_figure=False, why="Net gains in points: " + "; ".join(f"({'abcd'[i]}) {g}" for i, g in enumerate(gains)) + ".")
    it["spec"] = {"template": "tradeoff", "params": {"dh": dh, "dl": dl, "L": L, "x": x, "t": t, "s": s}, "mode": mode}
    return it


def t_tiebreak(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    # two teams with the same Run Score but different parts; the first differing tie-breaker (5.i) decides
    base = rng.randrange(120, 200)
    a = {"loop": rng.choice([0, 12, 18, 24, 30, 36]), "size": rng.randrange(60, 120), "time": rng.randrange(150, 225, 5), "t_run": rng.randrange(30, 60)}
    b = dict(a)
    which = rng.choice(["loop", "size", "time"])
    delta = rng.choice([6, 9, 12])
    b[which] = a[which] - delta
    # keep totals equal by shifting a lower-priority component
    shift_to = {"loop": "size", "size": "time", "time": "t_run"}[which]
    if which == "time":
        # time is third; the fourth criterion cannot rebalance the total, so rebalance with size above it (size must tie)
        raise Refuse("skip: keep the ladder to loop/size/time with a rebalance")
    b[shift_to] = a[shift_to] + delta
    if shift_to == "t_run":
        raise Refuse("n/a")
    ta, tb = (a["loop"], a["size"], a["time"]), (b["loop"], b["size"], b["time"])
    if sum(ta) != sum(tb) or ta == tb:
        raise Refuse("totals differ or tie")
    win = "Team A" if ta > tb else "Team B"
    crit = ["Loop Score", "Size Score", "Time Score"][[x != y for x, y in zip(ta, tb)].index(True)]
    stem = (f"Two teams finish with the same Final Score. Team A's counted run has Loop Score {a['loop']}, Size Score {a['size']} and Time Score {a['time']}. "
            f"Team B's counted run has Loop Score {b['loop']}, Size Score {b['size']} and Time Score {b['time']}. "
            f"Using the order of rule 5.i, which team ranks higher, and why?")
    key = f"{win}, because of the higher {crit}"
    wrong = []
    for team in ("Team A", "Team B"):
        for c in ("Loop Score", "Size Score", "Time Score"):
            t = f"{team}, because of the higher {c}"
            if t != key:
                wrong.append((t, "The first criterion in the order of rule 5.i on which the teams differ decides."))
    rng.shuffle(wrong)
    it = mc_item(kind="calc", topic="scoring", ask="tiebreak", stem=stem, key_text=key, key_value=win, wrong=wrong, rng=rng, points=3.0, tier="hard",
                 needs_figure=False, why=f"Rule 5.i order: Loop Score, Size Score, Time Score. The teams first differ in the {crit}; {win} is higher there.")
    it["spec"] = {"template": "tiebreak", "params": {"a": a, "b": b}, "mode": mode}
    return it


# ----------------------------------------------------------------------------- rules and legality
_VIOLATION_PHRASE = {
    "3.b": ("The device measures {w:.1f} cm wide, {l:.1f} cm long and {h:.1f} cm high when it sits flat.", {"w_cm": 30.0, "l_cm": 80.0, "h_cm": 60.0}),
}
_DESCRIPTIONS = {
    "3.b": lambda rng: ({"h_cm": 60.0 + rng.choice([2.5, 4.0, 6.5]), "w_cm": 24.0, "l_cm": 71.0},
                        "Its frame measures a total of {h_cm:.1f} cm high, 24.0 cm wide and 71.0 cm long when it sits flat."),
    "3.c": lambda rng: ({"ball_diameter_cm": rng.choice([0.6, 0.8, 0.9])},
                        "The team's ball is {ball_diameter_cm} cm in diameter."),
    "3.e.stored": lambda rng: ({"stored_energy": True}, "A stretched rubber band near the Start Line gives the ball a push when the pencil comes out."),
    "3.i": lambda rng: ({"electronic": True}, "A small battery-powered fan blows on the ball in the flat section."),
    "3.h": lambda rng: ({"stop_mechanism": False}, "After the Finish Line the track simply ends and the ball falls to the table."),
    "3.f": lambda rng: ({"finish_lines": 2}, "The track has one labeled Start Line and two labeled Finish Lines, so the ball can finish at either one."),
    "3.g": lambda rng: ({"lines_moved_after_impound": True}, "The team moved the Finish Line 10 cm after impound to shorten the run."),
    "3.d": lambda rng: ({"release": "latch"}, "The team releases the ball with a hand-tripped latch instead of the pencil."),
    "2.c": lambda rng: ({"eye_protection": False}, "Both participants take their eye protection off during the scorable run (the participants, not the device, break the rule)."),
}
_RULE_TITLE = {
    "3.b": "Rule 3.b: the size envelope", "3.c": "Rule 3.c: the ball diameter and visibility", "3.e.stored": "Rule 3.e: no stored energy such as rubber bands", "3.j": "Rule 3.j: at most two types of Elevator",
    "3.i": "Rule 3.i: no magnets, electrical or electronic parts", "3.h": "Rule 3.h: a mechanism that stops the ball after the Finish Line",
    "3.f": "Rule 3.f: exactly one Start Line and one Finish Line", "3.g": "Rule 3.g: the lines are fixed after impound",
    "3.d": "Rule 3.d: the pencil release", "2.c": "Rule 2.c: eye protection at all times",
}


def t_legality(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    code = rng.choice(sorted(_DESCRIPTIONS))
    design, text = _DESCRIPTIONS[code](rng)
    got = _guard(legality.violations, design)
    if got != [code]:
        raise Refuse(f"design breaks {got}, not exactly {code}")
    stem = "A team is checked before a scorable run, and this is the only thing wrong. " + text.format(**design) + " Which rule is broken?"
    wrong = [(_RULE_TITLE[c], "That rule is about something else.") for c in sorted(_RULE_TITLE) if c != code]
    rng.shuffle(wrong)
    it = mc_item(kind="rules", topic="rules_build", ask="legality", stem=stem, key_text=_RULE_TITLE[code], key_value=code, wrong=wrong, rng=rng, points=2.0,
                 tier="medium", needs_figure=False, why=f"This is a violation of rule {code.split('.stored')[0]}; no other rule is broken.")
    it["spec"] = {"template": "legality", "params": {"design": design}, "mode": mode}
    return it


def t_tier(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    cases = [
        ({"impounded": True, "design": {}}, "Tier 1"),
        ({"impounded": True, "design": {"stop_mechanism": False}}, "Tier 2"),
        ({"impounded": True, "design": {"magnets": True}}, "Tier 2"),
        ({"impounded": False, "design": {}}, "Tier 3"),
    ]
    case, key = rng.choice(cases)
    desc = {"Tier 1": "The Roller Coaster and ball were impounded on time and the run broke no construction or competition rule.",
            "Tier 2": "The Roller Coaster and ball were impounded on time, but the device " + ("has no mechanism to stop the ball after the Finish Line." if "stop_mechanism" in case["design"] else "uses a magnet to hold a gate shut.")
            if case["design"] else "",
            "Tier 3": "The team brought its Roller Coaster and ball to the event area after the impound period had ended."}[key]
    if not case["impounded"]:
        got = "Tier 3"
    else:
        got = "Tier 2" if _guard(legality.violations, case["design"]) else "Tier 1"
    if got != key:
        raise Refuse("classification mismatch")
    stem = f"{desc} Using rule 5.h, which tier does this run fall in?"
    wrong = [(t, "Check rule 5.h.i-iii for what each tier describes.") for t in ("Tier 1", "Tier 2", "Tier 3") if t != key]
    wrong.append(("The run scores zero points", "Rule 5.h defines tiers; it does not zero the score."))
    it = mc_item(kind="rules", topic="rules_build", ask="tier", stem=stem, key_text=key, key_value=key, wrong=wrong, rng=rng, points=2.0, tier="medium",
                 needs_figure=False, why="Rule 5.h: Tier 1 is a run with no violations; Tier 2 is a run with any construction or competition violations (5.h.ii); Tier 3 is a Roller Coaster or ball not impounded during the impound period (5.h.iii).")
    it["spec"] = {"template": "tier", "params": case, "mode": mode}
    return it


def t_fact(rng, mode, taken=None):
    if mode != "mc":
        raise Refuse("mc only")
    f = rng.choice(rulefacts.FACTS)
    if taken is not None and f["id"] in taken:
        raise Refuse("fact already used")
    stem = f"Which statement about {f['topic']} matches the 2027 Roller Coaster B rules?"
    wrong = [(w, "This contradicts the wording of the rule.") for w in f["false"]]
    it = mc_item(kind="rules", topic="rules_build", ask=f"fact:{f['id']}", stem=stem, key_text=f["true"], key_value=f["id"], wrong=wrong, rng=rng, points=2.0,
                 tier="easy", needs_figure=False, why=f"Rule {R.section_label(f['rule'])}: {R.gloss(f['rule'])}")
    it["spec"] = {"template": "fact", "params": {"fact": f["id"]}, "mode": mode}
    return it


# ----------------------------------------------------------------------------- energy, rolling, losses
def t_v_roll(rng, mode):
    ball = rng.choice([("solid", D.K_SOLID, "a solid sphere"), ("shell", D.K_SHELL, "a thin hollow shell")])
    h = rng.randrange(12, 60)
    p = {"h_cm": h, "k": round(ball[1], 6)}
    key = _guard(D.v_drop, h / 100, ball[1])
    errs = [(_guard(D.v_drop, h / 100, 0.0), "no spin energy (the sliding formula)"),
            (_guard(D.v_drop, h / 100, D.K_SOLID if ball[0] == "shell" else D.K_SHELL), "the other ball's moment of inertia"),
            (math.sqrt(G * h / 100), "KE written as m v^2 instead of 1/2 m v^2")]
    base = (f"{ball[2][0].upper() + ball[2][1:]} starts from rest and rolls without slipping down a track until its center has dropped {h} cm. "
            f"Ignore all losses and use g = 9.8 m/s^2 (for a solid sphere I = 2/5 m r^2; for a thin hollow shell I = 2/3 m r^2). What is its speed at the bottom?")
    return _num_or_mc(rng, mode, template="v_roll", params=p, topic="energy_rolling", ask="v_roll", key=key, d=2, errors=errs, unit="m/s",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in m/s, to two decimal places.", stem_mc=base,
                      why=f"v = sqrt(2 g h / (1 + k)) with k = {ball[1]:.3f}.")


def t_slope_accel(rng, mode):
    length = rng.choice([40, 50, 60, 80])
    rise = rng.choice([2, 3, 4, 5, 6])
    p = {"rise_cm": rise, "length_cm": length, "k": D.K_SOLID}
    key = _guard(D.accel_slope, rise, length, D.K_SOLID) * 100        # cm/s^2
    errs = [(G * rise / length * 100, "spin ignored (sliding)"), (G * rise / length / 1.0 * 100 * 5 / 7 * 1.4, "factor 1+k applied twice the wrong way"),
            (G * math.atan2(rise, length) / 1.4 * 100, "angle in radians used in place of its sine... rounding to the angle")]
    errs = [(e, l) for e, l in errs if abs(e - key) > 0.01]
    base = (f"A solid steel sphere rolls without slipping down a straight slope that falls {rise} cm over a slope length of {length} cm. "
            f"Use g = 9.8 m/s^2 and I = 2/5 m r^2. What is its acceleration along the slope?")
    return _num_or_mc(rng, mode, template="slope_accel", params=p, topic="slopes_time", ask="slope_accel", key=key, d=1, errors=errs, unit="cm/s^2",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in cm/s^2, to one decimal place.", stem_mc=base,
                      why=f"a = g x (drop/length) / (1 + 2/5) = {key:.1f} cm/s^2.")


def t_slope_time(rng, mode):
    length = rng.choice([60, 80, 100])
    rise = rng.choice([2, 3, 4, 5])
    p = {"rise_cm": rise, "length_cm": length, "k": D.K_SOLID, "s_cm": length}
    a = _guard(D.accel_slope, rise, length, D.K_SOLID)
    key = _guard(D.slope_time, length / 100, a)
    errs = [(_guard(D.slope_time, length / 100, G * rise / length), "spin ignored"), (length / 100 / a, "distance divided by acceleration"),
            (math.sqrt(length / 100 / a), "t = sqrt(s / a)")]
    base = (f"A solid sphere starts from rest at the top of a straight slope that falls {rise} cm over a slope length of {length} cm and rolls without "
            f"slipping the whole way. Use g = 9.8 m/s^2 and I = 2/5 m r^2. How long does it take to roll the {length} cm?")
    return _num_or_mc(rng, mode, template="slope_time", params=p, topic="slopes_time", ask="slope_time", key=key, d=2, errors=errs, unit="s",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in seconds, to two decimal places.", stem_mc=base,
                      why=f"a = g (drop/length)/(1+k) = {a:.4f} m/s^2; t = sqrt(2 s / a) = {key:.2f} s.")


def t_rise_for_time(rng, mode):
    T = rng.choice([30, 40, 45, 50, 60])
    length = rng.choice([200, 240, 300])
    p = {"target_s": T, "length_cm": length, "k": D.K_SOLID}
    a = 2 * (length / 100) / T ** 2
    key = a * (1 + D.K_SOLID) / G * length * 10          # mm
    errs = [(a / G * length * 10, "spin ignored"), (2 * length / 100 / T * 1000, "speed instead of rise"), (key * T, "multiplied by the time")]
    base = (f"A team wants a solid sphere to roll without slipping down a total path of {length} cm of uniform, nearly level slope in {T} s, starting from rest at the high end. "
            f"Use g = 9.8 m/s^2, I = 2/5 m r^2 and constant acceleration. How far must the path drop, in total, from start to end?")
    return _num_or_mc(rng, mode, template="rise_for_time", params=p, topic="slopes_time", ask="rise_for_time", key=key, d=2, errors=errs, unit="mm",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, in millimeters, to two decimal places.", stem_mc=base,
                      why=f"a = 2 s / T^2 = {a * 1000:.3f} mm/s^2, then drop = a (1+k) s / g = {key:.2f} mm.")


def t_stop_distance(rng, mode):
    v = rng.choice([0.15, 0.2, 0.25, 0.3, 0.4])
    crr = rng.choice([0.01, 0.015, 0.02, 0.03])
    p = {"v": v, "crr": crr, "k": D.K_SOLID}
    key = _guard(D.stop_distance, v, crr, D.K_SOLID) * 100
    errs = [(v * v / (2 * crr * G) * 100, "spin energy ignored"), (v / (crr * G) * 100, "v / a instead of v^2 / 2a"), (v * v / (crr * G) * 100 * 1.4, "the factor of 2 left out")]
    base = (f"A solid sphere (I = 2/5 m r^2) rolls without slipping on a level track at {v} m/s. Suppose the rolling resistance acts as a force of {crr} times the ball's weight, "
            f"I = 2/5 m r^2, g = 9.8 m/s^2. How far does it roll before it stops?")
    return _num_or_mc(rng, mode, template="stop_distance", params=p, topic="energy_rolling", ask="stop_distance", key=key, d=1, errors=errs, unit="cm",
                      points_num=3, tier="hard", stem_num=base + " Give the number only, in centimeters, to one decimal place.", stem_mc=base,
                      why=f"Energy lost Crr m g d equals total kinetic energy 1/2 m v^2 (1+k): d = {key:.1f} cm.")


def t_efficiency(rng, mode):
    h = rng.choice([20, 30, 40, 50])
    ratio = rng.choice([0.80, 0.85, 0.90, 0.92])
    v_ideal = D.v_drop(h / 100, D.K_SOLID)
    v_meas = round(v_ideal * ratio, 2)
    p = {"h_cm": h, "v_meas": v_meas, "k": D.K_SOLID}
    key = 100 * (1 - (v_meas / v_ideal) ** 2)
    errs = [(100 * (1 - v_meas / v_ideal), "speeds compared instead of energies"), (100 * (v_meas / v_ideal) ** 2, "the energy kept, not the energy lost"),
            (100 * (1 - (v_meas / D.v_drop(h / 100, 0.0)) ** 2), "ideal speed taken without spin")]
    base = (f"A solid sphere is released from rest and its center drops {h} cm. A speed gate at the bottom measures {v_meas} m/s. "
            f"The ball rolls without slipping; take the ideal rolling speed from energy conservation with no losses (g = 9.8 m/s^2, I = 2/5 m r^2). What percent of the original potential energy was lost to resistance?")
    return _num_or_mc(rng, mode, template="efficiency", params=p, topic="energy_rolling", ask="efficiency", key=key, d=0, errors=errs, unit="%",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, as a whole percent.", stem_mc=base,
                      why=f"v_ideal = sqrt(2 g h / 1.4) = {v_ideal:.3f} m/s; lost fraction = 1 - (v_measured / v_ideal)^2 = {key:.1f} percent.")


def t_rail_accel(rng, mode):
    r = rng.choice([0.8, 0.95, 1.0, 1.25])
    d = rng.choice([0.5, 0.6, 0.7, 0.8]) * r * 2 * rng.choice([0.55, 0.65, 0.75]) / 0.65
    d = round(d, 2)
    if not 0 < d < 2 * r:
        raise Refuse("rail spacing outside the ball")
    slope = rng.choice([0.01, 0.02, 0.03, 0.04])
    p = {"r_cm": r, "d_cm": d, "slope": slope, "k_ball": D.K_SOLID}
    k_eff = _guard(D.k_rail, r, d)
    a = G * slope / (1 + k_eff)                      # sin ~ rise/length used directly as the sine
    errs = [(G * slope / (1 + D.K_SOLID), "the rails' wider spacing ignored (k = 0.4)"), (G * slope / (1 + D.K_SOLID * r * r / (d * d / 4)), "rho taken as half the spacing"),
            (G * slope, "spin ignored")]
    base = (f"A solid steel sphere of radius {r} cm rolls on two parallel rails {d} cm apart. The rails fall {slope * 100:.0f} cm for every 100 cm of rail length "
            f"(use sin(theta) = {slope}). Model: the ball rolls on an effective radius rho = sqrt(r^2 - (d/2)^2), so its effective k = 0.4 (r/rho)^2. "
            f"Use g = 9.8 m/s^2. What is its acceleration along the rails?")
    return _num_or_mc(rng, mode, template="rail_accel", params=p, topic="slopes_time", ask="rail_accel", key=a * 100, d=1,
                      errors=[(e * 100, l) for e, l in errs], unit="cm/s^2", points_num=4, tier="hard",
                      stem_num=base + " Give the number only, in cm/s^2, to one decimal place.", stem_mc=base,
                      why=f"rho = sqrt(r^2 - (d/2)^2) = {D.rail_rho(r, d):.3f} cm; k_eff = 0.4 (r/rho)^2 = {k_eff:.3f}; a = g sin(theta) / (1 + k_eff) = {a * 100:.1f} cm/s^2.")


def t_wider_rails(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    r = rng.choice([0.8, 1.0, 1.25])
    d1, d2 = sorted(rng.sample([round(0.4 * r, 2), round(0.7 * r, 2), round(1.0 * r, 2), round(1.3 * r, 2)], 2))
    a1 = 1 / (1 + D.k_rail(r, d1))
    a2 = 1 / (1 + D.k_rail(r, d2))
    stem = (f"The same solid sphere (radius {r} cm) can be run on rails set {d1} cm apart or {d2} cm apart on the same slope. "
            f"Using the effective-radius model rho = sqrt(r^2 - (d/2)^2), which setting makes the run take longer?")
    key = f"The {d2} cm spacing, because the ball rolls on a smaller effective radius and more of its energy goes into spin"
    wrong = [(f"The {d1} cm spacing, because the ball is held more tightly", "A wider spacing lowers the contact radius and raises the spin energy."),
             ("Neither: spacing does not change the time", "Spacing changes the effective rolling radius and so the acceleration."),
             (f"The {d1} cm spacing, because the ball sits lower", "Sitting lower does not change the slope.")]
    it = mc_item(kind="calc", topic="slopes_time", ask="wider_rails", stem=stem, key_text=key, key_value=[d1, d2], wrong=wrong, rng=rng, points=2.0, tier="medium",
                 needs_figure=False, why="Wider rails shrink rho, raise k_eff and lower the acceleration.")
    it["spec"] = {"template": "wider_rails", "params": {"r": r, "d1": d1, "d2": d2}, "mode": mode}
    return it


# ----------------------------------------------------------------------------- loops and curves
def t_loop_min_drop(rng, mode):
    R_in = rng.choice([6, 7, 8, 9, 10, 12])
    r = rng.choice([0.8, 1.0, 1.25])
    k = rng.choice([D.K_SOLID, 0.0])
    p = {"R_cm": R_in, "r_cm": r, "k": round(k, 6)}
    rc = (R_in - r) / 100
    key = _guard(D.loop_min_drop, rc, k) * 100
    errs = [(2 * R_in, "just the loop height 2R"), (2.5 * R_in, "sliding formula with the wrong radius"),
            (_guard(D.loop_min_drop, R_in / 100, k) * 100, "ball radius ignored")]
    errs = [(e, l) for e, l in errs if abs(e - key) > 0.06]
    kind = "a solid sphere (I = 2/5 m r^2)" if k else "a ball that slides without spinning (I = 0)"
    base = (f"The inside radius of a circular Loop is {R_in} cm and the ball has a radius of {r} cm, so its center follows a circle of radius {R_in - r:.2f} cm. "
            f"The ball is {kind}, released from rest and rolling without slipping (no slipping, no losses); k = I/(m r^2) is the ratio of its spin energy to its translational kinetic energy. To just stay in contact at the top, the ball needs v^2 = g x (center-path radius) there. "
            f"what is the least starting height of the ball's center above its own position at the bottom of the Loop that lets it stay on the track?")
    return _num_or_mc(rng, mode, template="loop_min_drop", params=p, topic="loops_forces", ask="loop_min_drop", key=key, d=1, errors=errs, unit="cm",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, in centimeters, to one decimal place.", stem_mc=base,
                      why=f"Starting center height H above its bottom position: g H = 2 g Rc + (1+k) g Rc / 2 with Rc = {R_in - r:.2f} cm and k = {k:.1f}: H = {key:.1f} cm.")


def t_loop_completes(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    R_in = rng.choice([6, 8, 10])
    r = 1.0
    rc = (R_in - r) / 100
    need = _guard(D.loop_min_drop, rc, D.K_SOLID) * 100
    drop = round(need * rng.choice([0.80, 0.90, 0.94, 1.08, 1.15, 1.3]), 1)
    if abs(drop / need - 1) < 0.05:
        raise Refuse("too close to the boundary")
    ok = drop > need
    stem = (f"A solid sphere (radius {r} cm, I = 2/5 m r^2) is released from rest and rolls without slipping, with no losses. Its center starts {drop} cm above its own position at the bottom of a circular Loop of "
            f"inside radius {R_in} cm (so its center follows a circle of radius {R_in - r:.2f} cm). Does it stay in contact with the track over the top?")
    key = "Yes, the drop is at least the minimum needed" if ok else "No, the drop is less than the minimum needed"
    wrong = [("No, the drop is less than the minimum needed" if ok else "Yes, the drop is at least the minimum needed", "Compare the drop with 2.7 times the center-path radius."),
             ("Yes, any ball that reaches the Loop completes it", "The ball must keep enough speed at the top."),
             ("No, a ball can never stay on the inside of a Loop at the top", "It can, provided its speed at the top is at least sqrt(g Rc).")]
    it = mc_item(kind="calc", topic="loops_forces", ask="loop_completes", stem=stem, key_text=key, key_value=ok, wrong=wrong, rng=rng, points=3.0, tier="hard",
                 needs_figure=False, why=f"Minimum starting center height above the bottom position {need:.1f} cm; available {drop} cm.")
    it["spec"] = {"template": "loop_completes", "params": {"R_cm": R_in, "r_cm": r, "drop_cm": drop}, "mode": mode}
    return it


def t_g_load(rng, mode):
    H = rng.choice([22, 26, 30, 34, 40])
    Rc = rng.choice([5, 6, 7, 8])
    p = {"drop_cm": H, "rc_cm": Rc, "k": D.K_SOLID}
    key = _guard(D.bottom_g, H / 100, Rc / 100, D.K_SOLID)
    errs = [(2 * H / (1.4 * Rc), "the 1 g of weight left out"), (1 + 2 * H / Rc, "spin energy ignored"), (1 + H / (1.4 * Rc), "the 2 left out of v^2 = 2 g H / (1+k)")]
    base = (f"A solid sphere (I = 2/5 m r^2) is released from rest and rolls without slipping, with no losses; its center starts {H} cm above its position at the bottom of a circular Loop whose center path has radius {Rc} cm. "
            f"At the bottom the track pushes with a force N, where N = m g + m v^2 / (center-path radius). Ignoring losses, what is N in units of the ball's weight m g?")
    return _num_or_mc(rng, mode, template="g_load", params=p, topic="loops_forces", ask="g_load", key=key, d=2, errors=errs, unit="x m g",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, to two decimal places.", stem_mc=base,
                      why=f"v^2 = 2 g H / (1 + k) = {2 * G * H / 100 / 1.4:.3f} m^2/s^2; N/(m g) = 1 + v^2/(g Rc) = {key:.2f}.")


def t_centripetal(rng, mode):
    v = rng.choice([0.4, 0.6, 0.8, 1.0, 1.2])
    r = rng.choice([5, 8, 10, 15, 20])
    p = {"v": v, "r_cm": r}
    key = v * v / (r / 100)
    errs = [(v / (r / 100), "v/r"), (v * v * (r / 100), "v^2 x r"), (2 * v * v / (r / 100), "an extra factor of 2")]
    base = f"A ball moves at a steady {v} m/s around a curve of radius {r} cm. What is its centripetal acceleration?"
    return _num_or_mc(rng, mode, template="centripetal", params=p, topic="loops_forces", ask="centripetal", key=key, d=1, errors=errs, unit="m/s^2",
                      points_num=2, tier="easy", stem_num=base + " Give the number only, in m/s^2, to one decimal place.", stem_mc=base, why="a = v^2 / r.")


# ----------------------------------------------------------------------------- levers and Elevators
def t_lever_ima(rng, mode):
    e, l = rng.choice([4, 6, 8, 10, 12]), rng.choice([2, 3, 5, 9, 15])
    if e == l:
        raise Refuse("tie")
    p = {"effort_arm_cm": e, "load_arm_cm": l}
    key = e / l
    errs = [(l / e, "inverted"), (e + l, "arms added"), (e - l if e > l else l - e + 0.37, "arms subtracted")]
    base = f"A lever has an effort arm of {e} cm and a load arm of {l} cm. What is its ideal mechanical advantage (IMA = effort distance / load distance)?"
    return _num_or_mc(rng, mode, template="lever_ima", params=p, topic="elevators", ask="lever_ima", key=key, d=2, errors=errs, unit="",
                      points_num=2, tier="easy", stem_num=base + " Give the number only, to two decimal places.", stem_mc=base, why=f"{e}/{l}.")


def t_compound_ima(rng, mode):
    e1, l1 = rng.choice([(3, 6), (4, 10), (5, 8), (6, 15)])
    rw, ra = rng.choice([(1.0, 2.5), (2.0, 4.0), (1.5, 3.0), (2.0, 5.0)])
    p = {"effort_arm_cm": e1, "load_arm_cm": l1, "r_effort_cm": rw, "r_load_cm": ra}
    key = (e1 / l1) * (rw / ra)
    errs = [(e1 / l1 + rw / ra, "IMAs added"), ((e1 / l1) / (rw / ra), "one IMA inverted"), (e1 / l1, "wheel and axle ignored")]
    base = (f"A lever with an effort arm of {e1} cm and a load arm of {l1} cm drives a wheel and axle. The effort acts on the wheel at a radius of {rw} cm and the load "
            f"hangs from the axle at a radius of {ra} cm... wait for the combination: treat the wheel-and-axle IMA as effort radius / load radius. "
            f"What is the IMA of the combination, taking the compound IMA as the product of the two IMAs?")
    base = (f"A lever with an effort arm of {e1} cm and a load arm of {l1} cm is combined with a wheel and axle whose effort radius is {rw} cm and load radius is {ra} cm. "
            f"The IMA of a wheel and axle is effort radius / load radius, and the IMA of a combination is the product of the IMAs of its parts. What is the IMA of the combination?")
    return _num_or_mc(rng, mode, template="compound_ima", params=p, topic="elevators", ask="compound_ima", key=key, d=3, errors=errs, unit="",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, to three decimal places.", stem_mc=base, why=f"Lever IMA {e1}/{l1} = {e1 / l1:.3f}; wheel and axle IMA {rw}/{ra} = {rw / ra:.3f}; product {key:.3f}.")


def t_effort_travel(rng, mode):
    ima = rng.choice([0.25, 0.4, 0.5, 0.8])
    lift = rng.choice([10, 12, 15])
    p = {"ima": ima, "lift_cm": lift}
    key = ima * lift
    errs = [(lift / ima, "load travel divided by the IMA"), (lift * (1 - ima), "lift x (1 - IMA)"), (lift + ima, "added")]
    base = (f"An Elevator has a combined IMA of {ima} (IMA = effort distance / load distance). To lift the ball vertically {lift} cm, how far must the effort point move "
            f"in an ideal, friction-free machine?")
    return _num_or_mc(rng, mode, template="effort_travel", params=p, topic="elevators", ask="effort_travel", key=key, d=2, errors=errs, unit="cm",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in centimeters, to two decimal places.", stem_mc=base,
                      why="effort distance = IMA x load distance.")


def t_lift_work(rng, mode):
    m = rng.choice([4, 5, 8, 12, 16, 28])
    h = rng.choice([10, 12, 15, 20])
    p = {"m_g": m, "lift_cm": h}
    key = D.lift_work_mj(m, h)
    errs = [(key / 1000, "joules read as millijoules"), (key * 100, "centimeters used as meters"), (m * h / 1000.0 * 1000 * 0.1, "g left out")]
    base = (f"A ball of mass {m} g is raised {h} cm. Using g = 9.8 m/s^2, what is the least work an ideal Elevator must do on it?")
    return _num_or_mc(rng, mode, template="lift_work", params=p, topic="elevators", ask="lift_work", key=key, d=2, errors=errs, unit="mJ",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in millijoules, to two decimal places.", stem_mc=base, why="W = m g h.")


def t_lever_class(rng, mode):
    if mode != "mc":
        raise Refuse("mc only")
    pos = rng.sample([2, 5, 9, 14, 20], 3)
    f, l, e = pos
    cls = _guard(D.lever_class, f, l, e)
    stem = (f"Along a bar marked in centimeters from one end, the fulcrum is at {f} cm, the load is at {l} cm and the effort is applied at {e} cm. "
            f"Which class of lever is it?")
    names = {1: "First-class (fulcrum between effort and load)", 2: "Second-class (load between fulcrum and effort)", 3: "Third-class (effort between fulcrum and load)"}
    wrong = [(names[c], "Look at which of the three points lies in the middle.") for c in (1, 2, 3) if c != cls]
    wrong.append(("It is not a lever, because the points are not evenly spaced", "A lever needs only a fulcrum, a load and an effort."))
    it = mc_item(kind="calc", topic="elevators", ask="lever_class", stem=stem, key_text=names[cls], key_value=cls, wrong=wrong, rng=rng, points=2.0, tier="easy",
                 needs_figure=False, why="The middle point names the class.")
    it["spec"] = {"template": "lever_class", "params": {"f": f, "l": l, "e": e}, "mode": mode}
    return it


# ----------------------------------------------------------------------------- tuning, analysis and the day
def t_avg_speed(rng, mode):
    L = rng.choice([180, 240, 300, 360, 420])
    T = rng.choice([30, 35, 40, 45, 50, 55, 60])
    p = {"path_cm": L, "target_s": T}
    key = L / T
    errs = [(T / L, "time / length"), (L * T, "length x time"), (2 * L / T, "twice the path")]
    base = f"A track's total path is {L} cm long and the Target Time is {T} s. What average speed along the path gives a Run Time equal to the Target Time?"
    return _num_or_mc(rng, mode, template="avg_speed", params=p, topic="tuning", ask="avg_speed", key=key, d=1, errors=errs, unit="cm/s",
                      points_num=2, tier="easy", stem_num=base + " Give the number only, in cm/s, to one decimal place.", stem_mc=base + " (to one decimal place)", why=f"speed = length / time = {L} / {T} = {L / T:.3f} cm/s.")


def _calib_points(rng):
    xs = sorted(rng.sample(range(2, 20), 4))
    t0 = rng.randrange(30, 44)
    slope = rng.choice([-1.2, -0.9, 0.8, 1.1, 1.5])
    pts = [(x, round(t0 + slope * (x - xs[0]) + rng.choice([-0.1, 0.0, 0.1]), 1)) for x in xs]
    ts = [t for _, t in pts]
    if not (all(b > a for a, b in zip(ts, ts[1:])) or all(b < a for a, b in zip(ts, ts[1:]))):
        raise Refuse("not monotone")
    return pts


def t_interpolate(rng, mode):
    pts = _calib_points(rng)
    ts = [t for _, t in pts]
    lo, hi = min(ts), max(ts)
    target = rng.randrange(int(lo) + 1, int(hi))
    if target in ts:
        raise Refuse("target equals a point")
    p = {"points": pts, "target_s": target}
    key = _guard(D.interpolate_setting, pts, target)
    table = "; ".join(f"setting {x} mm: {t} s" for x, t in pts)
    errs = [(min(pts, key=lambda q: abs(q[1] - target))[0], "nearest measured setting used"), (sum(x for x, _ in pts) / len(pts), "average of all settings"),
            (key + 1.5 * (pts[1][0] - pts[0][0]), "interpolated between the wrong pair")]
    base = (f"A team's calibration runs gave these Run Times: {table}. The Target Time is {target} s. Assuming the time changes steadily between neighboring "
            f"measured settings, which setting should it try?")
    return _num_or_mc(rng, mode, template="interpolate", params=p, topic="tuning", ask="interpolate", key=key, d=1, errors=errs, unit="mm",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, in millimeters, to one decimal place.", stem_mc=base,
                      why="Linear interpolation between the two runs that bracket the target.")


def t_sensitivity_adjust(rng, mode):
    sens = rng.choice([-2.0, -1.5, -1.2, 0.8, 1.0, 1.6])
    setting = rng.choice([6, 8, 10, 12])
    T = rng.choice([40, 45, 50, 55])
    measured = T + rng.choice([-3.5, -2.5, 2.5, 3.5, 4.5])
    p = {"sens_s_per_mm": sens, "setting_mm": setting, "target_s": T, "measured_s": measured}
    key = setting + (T - measured) / sens
    if key <= 0:
        raise Refuse("non-positive setting")
    errs = [(setting + (measured - T) / sens, "adjusted the wrong way"), (setting + (T - measured), "error added to the setting with no sensitivity"),
            (setting + (T - measured) * sens, "error multiplied by the sensitivity")]
    base = (f"On the day a team's tunable device is set to {setting} mm and a practice run takes {measured} s. Calibration showed the Run Time changes by "
            f"{sens:+} s for each +1 mm of setting, and the Target Time is {T} s. Assuming a steady change, what setting should the team try next?")
    return _num_or_mc(rng, mode, template="sensitivity_adjust", params=p, topic="tuning", ask="sensitivity_adjust", key=key, d=2, errors=errs, unit="mm",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in millimeters, to two decimal places.", stem_mc=base,
                      why="new setting = setting + (target - measured) / sensitivity.")


def t_stats(rng, mode):
    n = rng.choice([5, 6])
    base_t = rng.randrange(36, 52)
    runs = [round(base_t + rng.choice([-0.8, -0.5, -0.3, 0.0, 0.2, 0.4, 0.7, 1.0]), 1) for _ in range(n)]
    which = rng.choice(["mean", "sd", "median"])
    p = {"runs": runs, "stat": which}
    if which == "mean":
        key, d = D.mean(runs), 2
        errs = [(min(runs), "the smallest"), (max(runs), "the largest"), (sum(runs) / (n - 1), "divided by n - 1")]
        q = "What is the mean Run Time?"
    elif which == "sd":
        key, d = D.sample_sd(runs), 2
        errs = [(math.sqrt(sum((x - D.mean(runs)) ** 2 for x in runs) / n), "divided by n instead of n - 1"), (max(runs) - min(runs), "the range"),
                (sum(abs(x - D.mean(runs)) for x in runs) / n, "mean absolute deviation")]
        q = "What is the sample standard deviation of the Run Times (divide by n - 1)?"
    else:
        key, d = sorted(runs)[len(runs) // 2] if n % 2 else (sorted(runs)[n // 2 - 1] + sorted(runs)[n // 2]) / 2, 2
        errs = [(D.mean(runs), "the mean"), (runs[len(runs) // 2], "the middle run in time order, not in size order"), (max(runs), "the largest")]
        q = "What is the median Run Time?"
    errs = [(e, l) for e, l in errs if abs(e - key) > 0.006]
    if len(errs) < 3:
        raise Refuse("not enough distinct wrong methods")
    base = f"A team's {n} runs at one setting took {', '.join(map(str, runs))} s. {q}"
    return _num_or_mc(rng, mode, template="stats", params=p, topic="analysis_strategy", ask="stats_" + which, key=key, d=d, errors=errs, unit="s",
                      points_num=3, tier="medium", stem_num=base + " Give the number only, in seconds, to two decimal places.", stem_mc=base,
                      why=f"{which} of {runs} = {key:.4f}.")


def t_median_timekeepers(rng, mode):
    a, b, c = (round(rng.uniform(38, 52), 1) for _ in range(3))
    if len({a, b, c}) < 3:
        raise Refuse("tie")
    p = {"times": [a, b, c]}
    key = sorted((a, b, c))[1]
    errs = [(D.mean([a, b, c]), "the mean"), (min(a, b, c), "the fastest"), (max(a, b, c), "the slowest")]
    errs = [(e, l) for e, l in errs if abs(e - key) > 0.06]
    if len(errs) < 3:
        raise Refuse("distinct")
    base = f"Three timekeepers record {a} s, {b} s and {c} s for one scorable run. Rule 4.i records the median of the three times as the Run Time. What Run Time is recorded?"
    return _num_or_mc(rng, mode, template="median_timekeepers", params=p, topic="analysis_strategy", ask="median3", key=key, d=1, errors=errs, unit="s",
                      points_num=2, tier="easy", stem_num=base + " Give the number only, in seconds, to one decimal place.", stem_mc=base, why="Sorted, the middle of the three times is the Run Time (rule 4.i: the median).")


def t_practice_runs(rng, mode):
    T = rng.choice([30, 40, 45, 55, 60])
    setup = rng.choice([60, 90, 120])
    over = rng.choice([15, 20, 25, 30])
    scor = 2
    p = {"target_s": T, "setup_s": setup, "overhead_s": over}
    key = _guard(D.practice_runs_possible, R.SETUP_SECONDS, setup, over, T, scor)
    if key < 1:
        raise Refuse("no practice runs fit")
    errs = [((R.SETUP_SECONDS - setup) // (T + over), "the two scorable runs not reserved"), (R.SETUP_SECONDS // (T + over) - scor, "set-up time not subtracted"),
            ((R.SETUP_SECONDS - setup - scor * T) // (T + over), "reset time left out of the scorable runs")]
    errs = [(e, l) for e, l in errs if e != key]
    if len(errs) < 3:
        raise Refuse("not distinct")
    base = (f"The Target Time is {T} s. A team has 8 minutes (480 s) under rule 4.d. It spends {setup} s setting up, then makes P practice runs, then makes both of its two scorable runs. "
            f"Each run, practice or scorable, takes exactly {T} s plus {over} s to reset the ball. Plan so that set-up and all runs are finished by the end of the 480 s "
            f"(a planning convention, stricter than rule 4.f). What is the largest whole number P?")
    return _num_or_mc(rng, mode, template="practice_runs", params=p, topic="analysis_strategy", ask="practice_runs", key=key, d=0, errors=errs, unit="runs",
                      points_num=3, tier="medium", stem_num=base + " Give the number only.", stem_mc=base,
                      why=f"(480 - {setup} - 2 x ({T} + {over})) // ({T} + {over}).", extra_wrong=(2.0, 0.5, 1.5, 3.0))


def t_expected_time_score(rng, mode):
    T = rng.choice([40, 45, 50])
    n = 5
    runs = [round(T + rng.choice([-2.4, -1.3, -0.4, 0.3, 0.6, 1.4, 2.2, 3.3]), 1) for _ in range(n)]
    p = {"target_s": T, "runs": runs}
    scores = [D.time_score(int(round(x * 100)), T) for x in runs]
    key = sum(scores) / n
    errs = [(5 * T, "the maximum score assumed for every run"), (max(scores), "the best run only"), (sum(scores), "the scores added, not averaged")]
    base = (f"The Target Time is {T} s. Suppose five timed runs at one setting, each finishing at the Finish Line, took {', '.join(map(str, runs))} s. Count only whole seconds completed (round each Run Time "
            f"DOWN to whole seconds), then apply rule 5.e to each run as if it were scored. What is the average of the five Time Scores?")
    return _num_or_mc(rng, mode, template="expected_time_score", params=p, topic="analysis_strategy", ask="expected_time_score", key=key, d=1, errors=errs, unit="points",
                      points_num=4, tier="hard", stem_num=base + " Give the number only, in points, to one decimal place.", stem_mc=base,
                      why=f"Time Scores {scores}; their mean is {key:.1f}.")


TEMPLATES = {
    "size_score": t_size_score, "time_score": t_time_score, "elev_loop": t_elev_loop, "run_score": t_run_score, "final_score": t_final_score,
    "unfinished": t_unfinished, "best_design": t_best_design, "tradeoff": t_tradeoff, "tiebreak": t_tiebreak,
    "legality": t_legality, "tier": t_tier, "fact": t_fact,
    "v_roll": t_v_roll, "slope_accel": t_slope_accel, "slope_time": t_slope_time, "rise_for_time": t_rise_for_time, "stop_distance": t_stop_distance,
    "efficiency": t_efficiency, "rail_accel": t_rail_accel, "wider_rails": t_wider_rails,
    "loop_min_drop": t_loop_min_drop, "loop_completes": t_loop_completes, "g_load": t_g_load, "centripetal": t_centripetal,
    "lever_ima": t_lever_ima, "compound_ima": t_compound_ima, "effort_travel": t_effort_travel, "lift_work": t_lift_work, "lever_class": t_lever_class,
    "avg_speed": t_avg_speed, "interpolate": t_interpolate, "sensitivity_adjust": t_sensitivity_adjust, "stats": t_stats,
    "median_timekeepers": t_median_timekeepers, "practice_runs": t_practice_runs, "expected_time_score": t_expected_time_score,
}
MC_ONLY = {"best_design", "tradeoff", "tiebreak", "legality", "tier", "fact", "wider_rails", "loop_completes", "lever_class"}
