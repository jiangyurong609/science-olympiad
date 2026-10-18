"""Oracles for fork B's lessons. Written from the 'must' sentences of the rules as a predicate table, with exact
fractions for energy, and without importing the production derive / legality modules."""
from fractions import Fraction

# (rule id, predicate over the design dict) -- one row per 'must' sentence
_PREDICATES = [
    ("3.b", lambda d: d.get("h_cm", 0) > 60 or d.get("w_cm", 0) > 30 or d.get("l_cm", 0) > 80),
    ("3.c", lambda d: d.get("ball_diameter_cm", 1) < 1 or bool(d.get("ball_hidden"))),
    ("3.d", lambda d: "release" in d and d["release"] != "pencil"),
    ("3.e", lambda d: bool(d.get("participant_push"))),
    ("3.e.stored", lambda d: bool(d.get("stored_energy"))),
    ("3.f", lambda d: d.get("start_lines", 1) != 1 or d.get("finish_lines", 1) != 1
     or d.get("lines_labeled", True) is False or d.get("lines_perpendicular", True) is False),
    ("3.g", lambda d: bool(d.get("lines_moved_after_impound"))),
    ("3.h", lambda d: d.get("stop_mechanism", True) is False),
    ("3.i", lambda d: any(d.get(k) for k in ("magnets", "electrical", "electronic"))),
    ("6.g", lambda d: bool(d.get("track_enclosed")) and d.get("enclosed_track_clear", True) is False),
    ("2.c", lambda d: d.get("eye_protection", True) is False),
    ("3.j", lambda d: len({e["type"] for e in d.get("elevators", [])}) > 2
     or any(e["type"] not in (1, 2) for e in d.get("elevators", []))),
]


def _broken(d):
    return sorted(rid for rid, pred in _PREDICATES if pred(d))


def violations(i):
    return _broken(i["design"])


def legal_feature(i):
    legal = [o["name"] for o in i["options"] if not _broken(o["design"])]
    assert len(legal) == 1, legal
    return legal[0]


def tier(i):
    if not i["impounded"]:
        return 3
    return 2 if _broken(i["design"]) else 1


def margins(i):
    return [600 - i["h_t"], 300 - i["w_t"], 800 - i["l_t"]]


def min_margin(i):
    return float(Fraction(min(margins(i)), 10))


def pe_mj(i):
    # m (g) -> kg, h (cm) -> m, J -> mJ, with exact fractions
    return float(Fraction(i["m_g"], 1000) * Fraction(98, 10) * Fraction(i["h_cm"], 100) * 1000)


def equal_pe_height(i):
    # m1 g h1 = m2 g h2, solved by searching whole millimetres
    target = i["m1_g"] * i["h1_cm"]
    for mm in range(1, 100000):
        if i["m2_g"] * Fraction(mm, 10) == target:
            return mm / 10
    raise AssertionError("no height found")


ORACLES = {"B.violations": violations, "B.legal_feature": legal_feature, "B.tier": tier, "B.margins": margins,
           "B.min_margin": min_margin, "B.pe_mj": pe_mj, "B.equal_pe_height": equal_pe_height}
