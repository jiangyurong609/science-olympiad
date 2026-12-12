"""Build a reviewable freshwater revision and independent visual training scenarios."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
from pathlib import Path

from app.services import dp_exam_assembler as asm
from app.services import dp_figures
from app.services.fw_course.wetland_checkpoint import corrected as correct_wetland_checkpoint
from app.services.fw_course.common import checkpoint, rng_for
from app.services.fw_course.revision_2027 import REVISION, UNITS, VISUALS, revise_blocks

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/courses/dynamic-planet-b-2027-revision.json"
MEDIA = ROOT / "app/static/media/dynamic-planet-2027-training"
READING = ROOT / "app/static/media/dynamic-planet-2027-reading"


def build(render=False, material_dir=None):
    base = json.loads((ROOT / "data/courses/dynamic-planet-b-2027-fw.bundle.json").read_text())
    training_plan = {"test_id": "dp-training-2027", "seed": 20271022}
    visuals, scenarios = {}, []
    MEDIA.mkdir(parents=True, exist_ok=True)
    for slug, (kind, ask) in VISUALS.items():
        sc = asm.build_scenario(training_plan, kind, 1, len(scenarios) + 1, asks=[ask])
        item = sc["items"][0]
        assert item["question_type"] in {"single_choice", "numeric"}
        filename = sc["figure_file"]
        path = MEDIA / filename
        if render:
            dp_figures.render(kind, sc["data"], path)
        if not path.exists():
            raise ValueError(f"Missing training figure {filename}; build with --render")
        numeric = item["question_type"] == "numeric"
        block = checkpoint(
            f"{slug}-visual-transfer", "Read unfamiliar evidence", item["stem"],
            f"{item['answer']:.{item['decimals']}f}" if numeric else item["key_text"],
            [(f"{text:.4g}" if numeric else text, f"That choice does not match the evidence: {reason}.")
             for text, reason in item["error_values"]], item["explanation"], "transfer", rng_for(slug, REVISION))
        block.update(revision=REVISION, generated_by="fw_visual_transfer_v1",
                     derivation={"kind": kind, "ask": ask, "data": sc["data"], "key_value": item["key_value"]},
                     images=[{"url": f"/static/media/dynamic-planet-2027-training/{filename}",
                              "alt": "Practice figure with labeled observations; read the labels, axes, units, and legend to answer the question.",
                              "label": "Independent practice data", "license": "Original work, project-owned",
                              "attribution": "Science Olympiad Platform; original figure drawn from this exercise's data"}])
        if slug == "fw-wetlands-types-hydrology":
            block = correct_wetland_checkpoint(block)
        visuals[slug] = block
        sc["figure_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        scenarios.append(sc)
    lessons, seen = [], set()
    for lesson in base["lessons"]:
        revised = copy.deepcopy(lesson)
        unit = lesson["unit_slug"]
        revised["blocks"] = revise_blocks(lesson, visuals, anchor=unit not in seen)
        revised["estimated_minutes"] = lesson["estimated_minutes"] + 5 + (4 if unit not in seen else 0)
        lessons.append(revised)
        seen.add(unit)
    assert seen == set(UNITS)
    if material_dir:
        READING.mkdir(parents=True, exist_ok=True)
        for original, target in [("Dynamic_Planet_Freshwaters_Study_Handbook.pdf", "study-handbook.pdf"),
                                 ("Dynamic_Planet_Freshwaters_Glossary_Formulas.pdf", "glossary-formulas.pdf")]:
            shutil.copyfile(Path(material_dir).expanduser() / original, READING / target)
    payload = {"revision": REVISION, "event_slug": base["event_slug"], "season": 2027,
               "lessons": lessons, "visual_scenarios": scenarios,
               "basis": {"science": "2027 Division B rules and named primary scientific sources",
                         "teaching": "Coach-supplied October 12 handbook and glossary",
                         "assessment_form": "Rickards Division B Nov 2021 and UT Regional 2023 B/C; original questions and data",
                         "review_status": "AI authored; no human SME certification asserted"}}
    OUT.write_text(json.dumps(payload, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({"lessons": len(lessons), "visual_transfer_checks": len(visuals),
                      "unit_reasoning_cases": len(seen), "artifact": str(OUT.relative_to(ROOT))}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--material-dir")
    args = ap.parse_args()
    build(args.render, args.material_dir)
