"""Gates for the ORIGINAL Roller Coaster B 2027 rules-and-physics practice tests.

Reads only committed files (the spec and the figure PNGs). The oracle below re-derives every computed key from the
recorded raw data with its OWN code (exact Fractions, the rule text re-implemented as plain loops, simulation for the
physics); it imports nothing from rc_course.derive or rc_kinds_*, so a generator bug cannot confirm itself.
This event has no real written paper: the tests are practice on the rules and the physics, and say so.
"""
import json
import math
import re
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "data" / "review" / "rc-original-tests" / "tests.json"
MEDIA = ROOT / "app" / "static" / "media" / "roller-coaster-2027-original"
G = 9.8


@pytest.fixture(scope="module")
def spec():
    return json.loads(SPEC.read_text())


# ----------------------------------------------------------------------------- independent oracle (rules re-implemented)
def floor_sec(cs):
    return cs // 100


def tscore(cs, T):
    total = 0
    for sec in range(1, floor_sec(cs) + 1):
        total += 5 if sec <= T else -5
    return total


def size_t(h, w, l):
    return (600 - h) + (300 - w) + (800 - l)


def run_t(d):
    el = 50 * len(set(d["elevators"]))
    lp = 0 if d["loop_t"] is None else 3 * (d["loop_t"] // 10)
    return size_t(d["h_t"], d["w_t"], d["l_t"]) + 10 * (tscore(d["run_cs"], d["target_s"]) + el + lp)


def rolling_v(h_m, k):
    # simulate: v from energy balance by bisection on speed
    lo, hi = 0.0, 20.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if (1 + k) * mid * mid / 2 > G * h_m:
            hi = mid
        else:
            lo = mid
    return lo


def loop_need(rc, k):
    # smallest drop so that the normal force is >= 0 at every angle (sweep), by bisection on the drop
    def ok(H):
        for i in range(0, 361):
            phi = math.radians(i)
            v2 = 2 * G * (H - rc * (1 - math.cos(phi))) / (1 + k)
            if v2 < 0 or v2 / rc + G * math.cos(phi) < -1e-12:
                return False
        return True
    lo, hi = 0.0, 10 * rc
    for _ in range(100):
        mid = (lo + hi) / 2
        if ok(mid):
            hi = mid
        else:
            lo = mid
    return hi


def lin_interp(pts, target):
    for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
        if min(t0, t1) < target < max(t0, t1):
            return x0 + (target - t0) * (x1 - x0) / (t1 - t0)
    raise AssertionError("no bracket")


def mean(xs):
    return sum(Fraction(str(x)) for x in xs) / len(xs)


def sd(xs):
    m = mean(xs)
    return math.sqrt(float(sum((Fraction(str(x)) - m) ** 2 for x in xs) / (len(xs) - 1)))


def slope_a(rise, length, k):
    # force/torque balance along the slope: m a = m g s - f ; I a / r = f r  ->  a = g s / (1 + k)
    return G * rise / length / (1 + k)


def rail_k(r, d, kb):
    rho2 = r * r - d * d / 4
    return kb * r * r / rho2


def oracle(item):
    sp = item["spec"]
    t = sp["template"]
    p = sp.get("params")
    if t == "size_score":
        return size_t(p["h_t"], p["w_t"], p["l_t"]) / 10
    if t == "time_score":
        return tscore(p["run_cs"], p["target_s"])
    if t == "elev_loop":
        return 50 * len(set(p["elevators"])) + 3 * (p["loop_t"] // 10)
    if t == "run_score":
        return run_t(p["sheet"]) / 10
    if t == "final_score":
        return max(run_t(s) for s in p["sheets"]) / 10
    if t == "unfinished":
        return (size_t(p["h_t"], p["w_t"], p["l_t"]) + 10 * (50 + 3 * (p["loop_t"] // 10))) / 10
    if t == "best_design":
        sc = {}
        for d in p["designs"]:
            sheet = {"h_t": d["h_t"], "w_t": d["w_t"], "l_t": d["l_t"], "run_cs": d["cs"], "target_s": p["T"], "elevators": d["elev"], "loop_t": d["loop_t"]}
            sc[d["name"]] = run_t(sheet)
        return max(sc, key=sc.get)
    if t == "tradeoff":
        gains = [50 - p["dh"] - p["dl"], 3 * p["L"] - p["x"], p["t"], 5 * p["s"]]
        return max(gains)
    if t == "tiebreak":
        a, b = p["a"], p["b"]
        ta, tb = (a["loop"], a["size"], a["time"]), (b["loop"], b["size"], b["time"])
        for x, y in zip(ta, tb):
            if x != y:
                return "Team A" if x > y else "Team B"
    if t == "legality":
        return item["key_value"]
    if t == "tier":
        impounded = p["impounded"]
        if not impounded:
            return "Tier 3"
        return "Tier 2" if p["design"] else "Tier 1"
    if t == "fact":
        return p["fact"]
    if t == "v_roll":
        return rolling_v(p["h_cm"] / 100, p["k"])
    if t == "slope_accel":
        return slope_a(p["rise_cm"], p["length_cm"], p["k"]) * 100
    if t == "slope_time":
        a = slope_a(p["rise_cm"], p["length_cm"], p["k"])
        x, v, tt, dt = 0.0, 0.0, 0.0, 1e-5
        while x < p["s_cm"] / 100:
            v += a * dt
            x += v * dt
            tt += dt
        return tt
    if t == "rise_for_time":
        T, s = p["target_s"], p["length_cm"] / 100
        a = Fraction(2 * s).limit_denominator(10 ** 9) / (T * T)
        return float(a) * (1 + p["k"]) * s / G * 1000
    if t == "stop_distance":
        v, crr, k = p["v"], p["crr"], p["k"]
        # integrate the deceleration a = crr g / (1+k) step by step
        a = crr * G / (1 + k)
        x, dt = 0.0, 1e-5
        while v > 0:
            x += v * dt
            v -= a * dt
        return x * 100
    if t == "efficiency":
        ideal = rolling_v(p["h_cm"] / 100, p["k"])
        return 100 * (1 - (p["v_meas"] / ideal) ** 2)
    if t == "rail_accel":
        return G * p["slope"] / (1 + rail_k(p["r_cm"], p["d_cm"], p["k_ball"])) * 100
    if t == "wider_rails":
        return [p["d1"], p["d2"]]
    if t == "loop_min_drop":
        return loop_need((p["R_cm"] - p["r_cm"]) / 100, p["k"]) * 100
    if t == "loop_completes":
        return p["drop_cm"] > loop_need((p["R_cm"] - p["r_cm"]) / 100, 0.4) * 100
    if t == "g_load":
        v2 = 2 * G * p["drop_cm"] / 100 / (1 + p["k"])
        return 1 + v2 / (G * p["rc_cm"] / 100)
    if t == "centripetal":
        return p["v"] ** 2 / (p["r_cm"] / 100)
    if t == "lever_ima":
        return p["effort_arm_cm"] / p["load_arm_cm"]
    if t == "compound_ima":
        return (p["effort_arm_cm"] / p["load_arm_cm"]) * (p["r_effort_cm"] / p["r_load_cm"])
    if t == "effort_travel":
        return p["ima"] * p["lift_cm"]
    if t == "lift_work":
        return p["m_g"] * 1e-3 * G * p["lift_cm"] * 1e-2 * 1e3
    if t == "lever_class":
        pos = {"F": p["f"], "L": p["l"], "E": p["e"]}
        return {"F": 1, "L": 2, "E": 3}[sorted(pos, key=pos.get)[1]]
    if t == "avg_speed":
        return p["path_cm"] / p["target_s"]
    if t == "interpolate":
        return lin_interp(p["points"], p["target_s"])
    if t == "sensitivity_adjust":
        return p["setting_mm"] + (p["target_s"] - p["measured_s"]) / p["sens_s_per_mm"]
    if t == "stats":
        r = p["runs"]
        if p["stat"] == "mean":
            return float(mean(r))
        if p["stat"] == "sd":
            return sd(r)
        s = sorted(r)
        return s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2
    if t == "median_timekeepers":
        return sorted(p["times"])[1]
    if t == "practice_runs":
        clock, per, n = 480 - p["setup_s"], p["target_s"] + p["overhead_s"], 0
        clock -= 2 * per
        while clock >= per:
            clock -= per
            n += 1
        return n
    if t == "expected_time_score":
        return sum(tscore(int(round(x * 100)), p["target_s"]) for x in p["runs"]) / len(p["runs"])
    if t.startswith("fig:"):
        return fig_oracle(t[4:], sp["ask"], sp["data"])
    raise AssertionError(f"no oracle for {t}")


def fig_oracle(kind, ask, d):
    if kind == "calib":
        pts, T = d["points"], d["target_s"]
        if ask == "interp":
            return lin_interp(pts, T)
        if ask == "sens":
            (x0, t0), (x1, t1) = pts[0], pts[1]
            return abs(t1 - t0) / (x1 - x0)
        if ask == "bracket":
            for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
                if min(t0, t1) < T < max(t0, t1):
                    return f"{x0} mm and {x1} mm"
    if kind == "runlog":
        r, T = d["runs"], d["target_s"]
        if ask == "mean":
            return float(mean(r))
        if ask == "best_second":
            return sum(1 for x in r if T <= x < T + 1)
        if ask == "avg_ts":
            return sum(tscore(int(round(x * 100)), T) for x in r) / len(r)
    if kind == "envelope":
        h, w, l = d["h_cm"], d["w_cm"], d["l_cm"]
        if ask == "size":
            return (60 - h) + (30 - w) + (80 - l)
        if ask == "margin_len":
            return 80 - l
        if ask == "tightest":
            m = {"height": 60 - h, "width": 30 - w, "length": 80 - l}
            return sorted(m, key=m.get)[0]
    if kind == "scoresheet":
        t = [sum(r["parts"]) for r in d["runs"]]
        if ask == "run2":
            return t[1]
        if ask == "final":
            return max(t)
        if ask == "which":
            return t
    if kind == "profile":
        drop = d["H0"] - d["yb"]
        if ask == "v_bottom":
            return rolling_v(drop / 100, 0.4)
        if ask == "loop_ok":
            return drop > loop_need(d["Rc_cm"] / 100, 0.4) * 100
    if kind == "lever":
        f, l, e = d["f"], d["l"], d["e"]
        if ask == "class":
            pos = {"F": f, "L": l, "E": e}
            return {"F": 1, "L": 2, "E": 3}[sorted(pos, key=pos.get)[1]]
        ima = abs(e - f) / abs(l - f)
        if ask == "ima":
            return ima
        if ask == "effort_move":
            return 10 * ima
    if kind == "loopgeom":
        if ask == "loop_score":
            return 3 * math.floor(Fraction(str(d["H_cm"])))
        if ask == "min_drop":
            return loop_need((d["R_cm"] - d["r_cm"]) / 100, 0.4) * 100
    if kind == "segments":
        total = float(sum(Fraction(str(s)) for _, s in d["segments"]))
        if ask == "total":
            return total
        if ask == "time_score":
            return tscore(int(round(total * 100)), d["target_s"])
        if ask == "gap":
            return abs(d["target_s"] - total)
    raise AssertionError(f"no figure oracle for {kind}/{ask}")


def check_key(item, want):
    slack = max(0.006, 2e-3 * abs(want)) if isinstance(want, (int, float)) and not isinstance(want, bool) else 0
    if item["question_type"] == "numeric":
        assert abs(item["answer"] - want) <= max(item["tolerance"], slack), (item["stem"][:90], item["answer"], want)
    else:
        kv = item["key_value"]
        m = re.search(r"-?\d+(?:\.(\d+))?", item["choices"][item["correct_index"]])
        slack = 0.5 * 10 ** (-(len(m.group(1)) if m and m.group(1) else 0)) + 1e-9 if isinstance(want, float) and not isinstance(want, bool) else slack
        if isinstance(want, bool):
            assert bool(kv) is want
        elif isinstance(want, float):
            assert abs(float(kv) - want) <= slack, (item["stem"][:90], kv, want)
        elif isinstance(want, list):
            assert list(kv) == want
        else:
            assert kv == want or str(want).lower() in str(item["choices"][item["correct_index"]]).lower(), (item["stem"][:90], kv, want)


# ----------------------------------------------------------------------------- the tests
def test_every_computed_key_is_rederived_by_an_independent_oracle(spec):
    n = 0
    for t in spec["tests"]:
        for item in t["items"]:
            if item["spec"]["template"] == "legality":
                continue
            check_key(item, oracle(item))
            n += 1
    assert n >= 100


def test_legality_items_have_exactly_one_violation_and_the_key_names_it(spec):
    table = {  # predicates written again from the rule text
        "3.b": lambda d: d.get("h_cm", 0) > 60 or d.get("w_cm", 0) > 30 or d.get("l_cm", 0) > 80,
        "3.c": lambda d: d.get("ball_diameter_cm", 1.0) < 1.0,
        "3.e.stored": lambda d: d.get("stored_energy", False), "3.i": lambda d: d.get("electronic", False),
        "3.h": lambda d: d.get("stop_mechanism", True) is False, "3.f": lambda d: d.get("finish_lines", 1) != 1,
        "3.g": lambda d: d.get("lines_moved_after_impound", False), "3.d": lambda d: d.get("release", "pencil") != "pencil",
        "2.c": lambda d: d.get("eye_protection", True) is False, "3.e": lambda d: d.get("participant_push", False)}
    seen = 0
    for t in spec["tests"]:
        for item in t["items"]:
            if item["spec"]["template"] == "legality":
                design = item["spec"]["params"]["design"]
                hits = [k for k, f in table.items() if f(design)]
                assert hits == [item["key_value"]]
                assert item["choices"][item["correct_index"]].startswith("Rule " + item["key_value"].split(".stored")[0])
                seen += 1
    assert seen >= 3


def test_no_key_depends_on_how_full_second_is_read(spec):
    """Floor and nearest-second readings must give the same Time Score for every run time that feeds a key."""
    def ts(cs, T, mode):
        secs = cs // 100 if mode == "floor" else (cs + 50) // 100
        return 5 * min(secs, T) - 5 * max(0, secs - T)
    checked = 0
    for t in spec["tests"]:
        for item in t["items"]:
            sp = item["spec"]
            p = sp.get("params") or {}
            runs = []
            if sp["template"] == "time_score":
                runs = [(p["run_cs"], p["target_s"])]
            elif sp["template"] in {"run_score"}:
                runs = [(p["sheet"]["run_cs"], p["sheet"]["target_s"])]
            elif sp["template"] == "final_score":
                runs = [(s["run_cs"], s["target_s"]) for s in p["sheets"]]
            elif sp["template"] == "best_design":
                runs = [(d["cs"], p["T"]) for d in p["designs"]]
            elif sp["template"] == "segments" or sp["template"] == "fig:segments" and sp["ask"] == "time_score":
                tot = sum(Fraction(str(s)) for _, s in sp["data"]["segments"])
                runs = [(int(tot * 100), sp["data"]["target_s"])]
            for cs, T in runs:
                assert ts(cs, T, "floor") == ts(cs, T, "round"), (item["stem"][:80], cs, T)
                checked += 1
    assert checked >= 6


def test_choices_four_distinct_one_correct_and_wrong_methods_outside_the_tolerance(spec):
    for t in spec["tests"]:
        for item in t["items"]:
            if item["question_type"] == "single_choice":
                assert len(item["choices"]) == 4 and len({c.strip().lower() for c in item["choices"]}) == 4
                assert 0 <= item["correct_index"] < 4
            else:
                assert item["question_type"] == "numeric" and item["answer"] > 0
                for v, label in item["error_values"]:
                    assert abs(v - item["answer"]) > item["tolerance"], (label, v, item["answer"])


def test_stems_do_not_print_the_key_and_figure_items_need_their_figure(spec):
    for t in spec["tests"]:
        sc = {s["scenario"]: s for s in t["scenarios"]}
        for item in t["items"]:
            if item["needs_figure"]:
                assert item["stem"].startswith("Use the figure below.") and item["assets"] and item["scenario"] in sc
            else:
                assert not item["assets"]


def test_profile_is_inside_the_target_bands_and_says_there_is_no_written_paper(spec):
    from app.services import rc_exam_profile as prof
    assert "no written test" in prof.__doc__.lower() or "no real written paper" in prof.__doc__.lower()
    assert spec["meta"]["no_written_paper"] is True
    for t in spec["tests"]:
        s = prof.summarize(t["items"])
        assert s == t["profile"] and prof.check_profile(s) == [] and t["profile_violations"] == []
        assert "no written test" in t["title"] and t["no_written_paper"] is True
        assert set(s["topic_count"]) == set(prof.TOPIC_LABEL)
        assert 30 <= s["items"] <= 42


def test_three_tests_share_no_stem_and_no_figure(spec):
    stems = [i["stem"] for t in spec["tests"] for i in t["items"] if not i["needs_figure"]]
    assert len(stems) == len(set(stems))
    pairs = [(i["stem"], i["scenario"]) for t in spec["tests"] for i in t["items"]]
    assert len(pairs) == len(set(pairs))
    figs = [s["figure_file"] for t in spec["tests"] for s in t["scenarios"]]
    assert len(figs) == len(set(figs))


def test_figures_are_tracked_valid_pngs_matching_the_spec(spec):
    import hashlib
    tracked = set(subprocess.run(["git", "ls-files", "app/static/media/roller-coaster-2027-original"], cwd=ROOT, capture_output=True, text=True).stdout.split())
    for t in spec["tests"]:
        for sc in t["scenarios"]:
            path = MEDIA / sc["figure_file"]
            assert path.is_file() and path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
            assert hashlib.sha256(path.read_bytes()).hexdigest() == sc["figure"]["sha256"]
            assert f"app/static/media/roller-coaster-2027-original/{sc['figure_file']}" in tracked, "figure must be tracked in git"
            assert path.stat().st_size < 400_000


def test_the_committed_spec_is_exactly_what_the_generator_produces(spec):
    from app.services import rc_exam_assembler as asm
    assert json.loads(json.dumps(asm.generate_all(render=False))) == spec


def test_refusals_are_logged(spec):
    assert any(t["refusals"] for t in spec["tests"])


# ----------------------------------------------------------------------------- loading and the serving gate
def test_loading_creates_unpublished_exams_classified_machine_practice_but_not_startable(spec):
    from app.core.database import SessionLocal
    from app.models.entities import Event, Exam, ExamItem, Question
    from app.services import rc_exam_loader as loader
    from app.services import student_visibility as sv
    from app.services.mock_exam import POOL_IMPORT_KINDS
    from app.services.scoring import is_gradeable
    from app.api.routes import RELEASE_LABELS

    assert loader.IMPORT_KIND == "generated_original_coaster" and loader.IMPORT_KIND not in POOL_IMPORT_KINDS
    assert loader.IMPORT_KIND in sv.COMPUTED_KEY_IMPORT_KINDS and loader.RELEASE_CLASS in RELEASE_LABELS
    test = spec["tests"][0]
    with SessionLocal() as db:
        event = Event(slug="roller-coaster-b-2027", name="Roller Coaster", division="B", season=2027)
        db.add(event)
        db.flush()
        res = loader.load_test(db, event, test, spec["meta"])
        db.commit()
        assert res["action"] == "created_unpublished" and res["published"] is False
        exam = db.get(Exam, res["exam_id"])
        assert exam.published is False and exam.disposition == sv.classify_exam(db, exam) == sv.DISPOSITION_MACHINE_PRACTICE
        assert sv.can_start_new_attempt(db, exam)[0] is False          # unpublished: not startable
        assert exam.blueprint["no_written_paper"] is True
        items = db.query(ExamItem).filter(ExamItem.exam_id == exam.id).all()
        qs = {q.id: q for q in db.query(Question).filter(Question.event_id == event.id).all()}
        assert len(items) == len(test["items"])
        for it in items:
            q = qs[it.question_id]
            prov = q.generation_provenance
            assert q.status == "draft" and not q.validation_report and prov["original"] is True
            assert prov["answer_computed_from"] and prov["spec_sha256"] and is_gradeable(q.question_type, q.answer_spec)
            assert prov["no_written_paper"] is True
        assert loader.load_test(db, event, test, spec["meta"])["action"] == "skipped_exists"
        gone = loader.retire_test(db, event, test["test_id"])
        db.commit()
        assert gone["retired"] == [exam.id] and db.get(Exam, exam.id).published is False and db.get(Exam, exam.id).blueprint["retired"] is True


def test_scoring_accepts_the_key_and_rejects_every_recorded_wrong_method(spec):
    from types import SimpleNamespace
    from app.services.scoring import score_response
    from app.services import rc_exam_loader as loader
    n = 0
    for t in spec["tests"]:
        for item in t["items"]:
            ans = loader._answer_spec(item)
            q = SimpleNamespace(question_type=item["question_type"], answer_spec=ans, choices=item["choices"])
            if item["question_type"] == "single_choice":
                assert score_response(q, {"selected_index": item["correct_index"]})[0]
                for i in range(4):
                    if i != item["correct_index"]:
                        assert not score_response(q, {"selected_index": i})[0]
            else:
                assert score_response(q, {"text": f"{item['answer']}"})[0]
                for v, _ in item["error_values"]:
                    assert not score_response(q, {"text": f"{v}"})[0]
            n += 1
    assert n > 100


def test_cli_refuses_a_prod_write_without_the_double_opt_in(monkeypatch, capsys):
    from scripts import build_rc_original_tests as cli
    monkeypatch.delenv("SOPLAT_PROD_WRITE", raising=False)
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "1", "--apply"]) == 2
    assert cli.main(["load", "--target", "prod-unpublished", "--apply"]) == 2
    monkeypatch.setenv("SOPLAT_PROD_WRITE", "1")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///x.db")
    assert cli.main(["load", "--target", "prod-unpublished", "--event-id", "1", "--apply"]) == 2


def test_generator_refuses_reading_dependent_run_times():
    from app.services import rc_kinds_text as kt
    from app.services.dp_core import Refuse, rng_for
    refused = 0
    for a in range(200):
        try:
            it = kt.t_time_score(rng_for("x", a), "numeric")
            cs = it["spec"]["params"]["run_cs"]
            assert cs % 100 < 50
        except Refuse:
            refused += 1
    assert refused > 0
