"""Extra check (never a gate): ask the LLM whether each "distinguishing property" rubric statement holds.

The keys of the original station tests are computed from the reviewed property table. The
"what property differentiates X from Y" items carry a rubric of statements derived from the same
table; this script gives the model only the two material NAMES and the statements and asks it to
dispute any that do not hold for typical hand specimens. It cannot see photos and it never changes
a key: a disputed statement is a prompt for a human to fix the table (mark the field uncertain).

    PYTHONPATH=. python -m scripts.check_rm_rubrics_with_llm [--out PATH]

The shell's OPENAI_API_KEY shadows .env, so the three LLM variables are loaded from .env first
(see CLAUDE.md). Keys are never printed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "data" / "review" / "rm-generated-stations" / "tests.json"
TABLE = ROOT / "data" / "rocks_minerals" / "specimen_properties_2027.json"
SYSTEM = ("You are a careful geology teacher checking an answer key for a Science Olympiad Rocks and Minerals test. "
          "For each statement, decide whether it is true for typical hand specimens of the two named materials as a "
          "student would test them. Be strict: say holds=false if the statement is wrong, misleading, or depends on an "
          "unusual specimen. Return strict JSON: "
          "{\"statements\":[{\"index\":0,\"holds\":true|false,\"note\":\"<=20 words\"}]}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "review" / "rm-generated-stations" / "llm_rubric_check.json")
    args = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT))
    from scripts.vision_import_past_test import load_llm_env
    load_llm_env()
    from app.services.model_provider import OpenAICompatibleProvider
    provider = OpenAICompatibleProvider()
    if not provider.configured:
        print("no model provider configured (OPENAI_* in .env)", file=sys.stderr)
        return 2
    spec = json.loads(SPEC.read_text())
    rows = {r["slug"]: r for r in json.loads(TABLE.read_text())["rows"]}
    seen, out = set(), []
    for t in spec["tests"]:
        for it in t["items"]:
            if it["kind"] != "explain" or (it["spec"]["a"], it["spec"]["b"]) in seen:
                continue
            a, b = it["spec"]["a"], it["spec"]["b"]
            seen.add((a, b))
            stmts = [s.strip() for s in it["rubric"].split(" | ")]
            stmts[0] = re.sub(r"^Full credit for any listed property with the correct contrast:\s*", "", stmts[0])
            stmts[-1] = re.sub(r"\. Naming a property without the contrast earns half\.$", "", stmts[-1])
            user = json.dumps({"material_A": rows[a]["list_name"], "material_B": rows[b]["list_name"],
                               "statements": stmts})
            res = provider.generate_json(SYSTEM, user).payload
            out.append({"test": t["test_id"], "label": it["label"], "a": rows[a]["list_name"],
                        "b": rows[b]["list_name"], "statements": stmts, "verdicts": res.get("statements", res)})
    disputed = [(o["a"], o["b"], s, v.get("note")) for o in out for s, v in zip(o["statements"], o["verdicts"])
                if not v.get("holds")]
    args.out.write_text(json.dumps({"model": provider.model, "pairs": out, "disputed": disputed}, indent=1) + "\n")
    for d in disputed:
        print("DISPUTED", *d, sep=" | ")
    print(f"{len(out)} pairs, {sum(len(o['statements']) for o in out)} statements, {len(disputed)} disputed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
