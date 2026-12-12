"""Exercise the actual grader on correct, partial, swapped, blank and numeric-boundary answers."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from copy import deepcopy
from pathlib import Path
from app.services.rm_b086_corrected import SPEC_PATH as SOURCE
from app.services.rm_paper_expansion import SPEC_PATH as MOCKS
from app.services.rm_exam_loader import _answer_spec
from app.services.answer_grading import grade_single

REPORT = SOURCE.parent / "grading-calibration.json"


def cases():
    source = json.loads(SOURCE.read_text())
    suite = json.loads(MOCKS.read_text())
    jobs = []

    def add(name, item, text, expected, source_item=False):
        spec = deepcopy(item["answer_spec"] if source_item else _answer_spec(item))
        jobs.append(
            {
                "name": name,
                "snapshot": {
                    "question_type": item["question_type"],
                    "stem": item["stem"],
                    "answer_spec": spec,
                },
                "student_answer": {"text": text},
                "expected_points": expected,
            }
        )

    for label, test, is_source in [("b086", source, True)] + [
        (t["test_id"], t, False) for t in suite["tests"]
    ]:
        final = test["items"][-1]
        points = final["points"]
        reference = final["answer_spec"]["answer"] if is_source else final["reference_answer"]
        answers = reference.split("; ")
        add(label + " all25", final, reference, points, is_source)
        add(label + " first10", final, "; ".join(answers[:10]), points * 10 / 25, is_source)
        a, b = (v.split(": ", 1)[1] for v in answers[:2])
        swapped = ["A: " + b, "B: " + a] + answers[2:]
        add(label + " two swapped", final, "; ".join(swapped), points * 23 / 25, is_source)
        add(label + " blank", final, "", 0, is_source)
        if not is_source:
            item = test["items"][5]
            add(label + " complete calculation", item, item["reference_answer"], item["points"])
            add(
                label + " one calculation criterion",
                item,
                item["spec"]["criteria"][0],
                item["points"] / len(item["spec"]["criteria"]),
            )
            add(label + " wrong value/units", item, "The result is 7000 kilograms per second.", 0)
    by = {i["position"]: i for i in source["items"]}
    add("b086 first question partial", by[1], "Igneous rocks.", 1, True)
    add(
        "b086 labeled phenocrysts partial",
        by[14],
        "A: quartz; B: biotite, rhyolite; C: calcite; D: not answered",
        3,
        True,
    )
    add("b086 QFL partial", by[37], "A: lithic greywacke, E; B: feldspathic greywacke, D", 3, True)
    add(
        "b086 primary-secondary first five",
        by[62],
        "A: primary; B: primary; C: secondary; D: primary; E: secondary",
        2.5,
        True,
    )
    add(
        "b086 optical names without mechanisms",
        by[69],
        "C: aventurescence; E: chatoyancy; F: play of color",
        2,
        True,
    )
    add("b086 depth correct", by[57], "1.15", 1, True)
    add("b086 depth tolerance boundary", by[57], "1.16", 1, True)
    add("b086 depth wrong units scale", by[57], "1150", 0, True)
    add("b086 Bowen partial sequence", by[8], "A: olivine, pyroxene, amphibole", 0.75, True)
    add("b086 weighted pearl formation partial", by[85], "A: A pearl sac forms from mantle epithelial cells.; B: Akoya", 2, True)
    add("b086 pearl duplicate category rejected", by[85], "B: Akoya; C: Akoya", 1, True)
    return jobs


def main():
    jobs = cases()
    report = {
        "spec_hashes": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE, MOCKS)
        },
        "grader_sha256": hashlib.sha256(
            Path("app/services/answer_grading.py").read_bytes()
        ).hexdigest(),
        "cases": jobs,
        "results": {},
        "passed": False,
    }
    REPORT.write_text(json.dumps(report, indent=2))

    def run(i, j):
        correct, points, diagnostic = grade_single(j["snapshot"], j["student_answer"])
        return i, {
            "points": points,
            "expected_points": j["expected_points"],
            "passed": abs(points - j["expected_points"]) < 0.02,
            "correct": correct,
            "diagnostic": diagnostic,
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        fs = {pool.submit(run, i, j): i for i, j in enumerate(jobs)}
        for f in as_completed(fs):
            i = fs[f]
            try:
                _, result = f.result()
            except Exception as e:
                result = {"passed": False, "error": str(e)[:300]}
            report["results"][str(i)] = result
            print(jobs[i]["name"], json.dumps(result), flush=True)
            REPORT.write_text(json.dumps(report, indent=2))
    report["passed"] = len(report["results"]) == len(jobs) and all(
        r["passed"] for r in report["results"].values()
    )
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print("ALL PASSED:", report["passed"], "CASES:", len(jobs), flush=True)
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
