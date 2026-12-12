"""Actual-grader checks for unfamiliar figure answers, partial credit, formulas and IDs."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib, json
from pathlib import Path
from app.services.rm_optimized_mocks import SPEC_PATH, OUT
from app.services.rm_exam_loader import _answer_spec
from app.services.answer_grading import grade_single

FULL = {
    11: {
        6: "40 degrees C/min initially and 10 degrees C/min later. One average hides the change from fast to slow cooling.",
        7: "The later 4-10 minute interval gives more time per degree. Final crystal size also depends on nucleation and composition.",
        23: "A is 60% sand; B is 80% mud, so B is more consistent with low-energy settling of fine sediment.",
        25: "Normal grading: grains get smaller upwards as the current wanes.",
        31: "The bedforms migrated east because their foresets dip east. This alone does not tell us a transport distance.",
        40: "Grade increases east; staurolite marks the highest grade shown. Bulk composition controls which minerals can form, so different compositions could give different assemblages at the same P-T.",
        48: "C loses least mass, 0.2%. B contains calcite which dissolves in acid, whereas quartz is relatively resistant.",
        50: "A solidification; B weathering and erosion; C compaction and cementation.",
        57: "rho = 84/20 = 4.2 g/cm3. SG = 4.2 (unitless). 15 cm3 weighs 63 g.",
        64: "A needlelike/acicular; D dendritic.",
        68: "X is heavier at equal volume: 84g rather than 54g at 20cm3. That does not tell us which scratches the other.",
        77: "Fluorescence. Visible emission appears while UV is on and returns to baseline at switch-off.",
        81: "X has the clearest excess, 120-20=100 counts/minute. Y may just fluctuate around background, so repeats and uncertainty are needed.",
        83: "B bladed; C botryoidal.",
    },
    12: {
        6: "X = 300/5 = 60 degrees C per minute. Y = 300/20 = 15 degrees C per minute. Y cools slower so crystals generally have longer to grow.",
        23: "P has 45% sand; Q has 60% gravel, supporting more energetic transport for Q because of its much larger coarse fraction.",
        25: "Westward migration, indicated by west-dipping foresets.",
        26: "R is better sorted because 90% is sand; S spans four grain sizes equally. Grain-size distributions do not tell grain shape or roundness.",
        31: "Oscillatory wave motion can make symmetric ripples, but similar ripples occur in multiple settings; the profile does not identify a unique environment.",
        40: "4.8/0.4=12 times. Contact metamorphism caused by heat from the intrusion.",
        50: "Parallel loading fails at 12kN. Foliation and aligned platy minerals form directional weaknesses.",
        57: "Density=80/25=3.2g/cm3. A 35cm3 piece is 112g; doubling sample amount leaves density unchanged at 3.2g/cm3.",
        64: "A radiating; B rosette.",
        77: "It may fluoresce only weakly at one excitation wavelength but strongly at another. The UV wavelength was changed, not the power or exposure.",
        81: "A transparent; B translucent; C opaque.",
        83: "C stalactitic; D cubic.",
    },
}


def cases():
    suite = json.loads(SPEC_PATH.read_text())
    result = []

    def add(t, pos, name, answer, expected):
        i = t["items"][pos - 1]
        result.append(
            {
                "name": f"{t['test_id']}/Q{pos}/{name}",
                "snapshot": {
                    "stem": i["stem"],
                    "question_type": i["question_type"],
                    "answer_spec": _answer_spec(i),
                },
                "student_answer": {"text": answer},
                "expected_points": expected,
            }
        )

    for t in suite["tests"]:
        number = int(t["test_id"].rsplit("-", 1)[1])
        for pos, answer in FULL[number].items():
            i = t["items"][pos - 1]
            add(t, pos, "equivalent full", answer, i["points"])
            add(
                t,
                pos,
                "one criterion",
                i["spec"]["criteria"][0],
                i["points"] / len(i["spec"]["criteria"]),
            )
        final = t["items"][-1]
        answers = final["reference_answer"].split("; ")
        add(t, 86, "all25", final["reference_answer"], 75)
        add(t, 86, "first10", "; ".join(answers[:10]), 30)
        a, b = (x.split(": ", 1)[1] for x in answers[:2])
        add(t, 86, "swapped two", "; ".join(["A: " + b, "B: " + a] + answers[2:]), 69)
        add(t, 86, "blank", "", 0)
        add(t, 57, "wrong dimensions", "7000 kilograms per second.", 0)
    a, b = suite["tests"]
    add(a, 61, "metal symbols", "A: Pb; C: Cu", 4)
    add(a, 61, "one metal only", "A: lead", 2)
    add(a, 66, "formula unicode", "CaCO₃; carbonate ion CO₃²⁻", 3)
    add(
        a,
        84,
        "wrong dated event",
        "It dates exactly when the mountain was exposed by erosion; lead gain does not matter.",
        0,
    )
    add(
        b,
        63,
        "family paraphrase",
        "NaCl is a halide, using chloride ions. Fluorapatite is a phosphate with phosphate anions.",
        4,
    )
    add(b, 82, "formula only", "Al2O3", 1.5)
    add(
        b,
        84,
        "crystallization versus sedimentation",
        "It records the earlier crystallization of zircon in its igneous source; later erosion, transport and deposition can make the sandstone much younger.",
        3,
    )
    add(b, 71, "official fluorapatite member", "Fluorapatite", 3)
    return result


def main():
    report = {
        "spec_sha256": hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest(),
        "grader_sha256": hashlib.sha256(
            Path("app/services/answer_grading.py").read_bytes()
        ).hexdigest(),
        "cases": cases(),
        "results": {},
        "passed": False,
    }
    dest = OUT / "grading-calibration.json"
    dest.write_text(json.dumps(report, indent=2) + "\n")

    def run(pair):
        n, c = pair
        correct, points, diag = grade_single(c["snapshot"], c["student_answer"])
        return n, {
            "points": points,
            "expected_points": c["expected_points"],
            "passed": abs(points - c["expected_points"]) < 0.01,
            "diagnostic": diag,
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(run, pair): pair[0] for pair in enumerate(report["cases"])}
        for f in as_completed(futures):
            n = futures[f]
            try:
                n, r = f.result()
            except Exception as exc:
                r = {"passed": False, "error": str(exc)[:200]}
            report["results"][str(n)] = r
            print(report["cases"][n]["name"], json.dumps(r), flush=True)
            dest.write_text(json.dumps(report, indent=2) + "\n")
    report["passed"] = all(r["passed"] for r in report["results"].values()) and len(
        report["results"]
    ) == len(report["cases"])
    dest.write_text(json.dumps(report, indent=2) + "\n")
    print("PASSED", report["passed"], "CASES", len(report["cases"]))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
