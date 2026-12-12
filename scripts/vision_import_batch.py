"""Run the vision importer over every paper in docs/season_2027/real_paper_manifest.json.

Local only: each paper is dry-run extracted, figure crops are saved, and a LOCAL scratch
sqlite DB is built per paper (never prod). At most 3 papers run at once. Model calls are
cached, so a rerun is cheap.

    PYTHONPATH=. python -m scripts.vision_import_batch [--only id,id] [--workers 3]
    PYTHONPATH=. python -m scripts.vision_import_batch --print-prod-commands
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "docs" / "season_2027" / "real_paper_manifest.json"
CORPUS = ROOT / "docs" / "science_olympiad_tests" / "_extracted"
OUT = ROOT / "data" / "import-reports" / "vision-batch"


def resolve(rel: str) -> Path:
    return ROOT / rel if rel.startswith("data/") else CORPUS / rel


def base_args(p: dict) -> list[str]:
    args = ["--pdf", str(resolve(p["pdf"])), "--key", str(resolve(p["key"])),
            "--event-slug", p["event_slug"], "--division", p["division"].split("/")[0],
            "--tournament", p["tournament"], "--key-source", Path(p["key"]).name]
    if p.get("year"):
        args += ["--year", str(p["year"])]
    return args


def run_one(p: dict) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    log, js = OUT / f"{p['id']}.log", OUT / f"{p['id']}.json"
    db = OUT / f"{p['id']}.db"
    db.unlink(missing_ok=True)
    cmd = [sys.executable, "-m", "scripts.vision_import_past_test", *base_args(p), "--build",
           "--db-url", f"sqlite:///{db}", "--json-out", str(js)]
    with open(log, "w") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                            env={**__import__("os").environ, "PYTHONPATH": str(ROOT)}).returncode
    return {"id": p["id"], "rc": rc, "log": str(log)}


def prod_command(p: dict) -> str:
    rel = [a.replace(str(ROOT) + "/", "") for a in base_args(p)]
    parts = ["PYTHONPATH=.", "python", "-m", "scripts.vision_import_past_test", *rel,
             "--season", "2026", "--target", "prod-unpublished"]
    return " ".join(shlex.quote(x) if not x.startswith("PYTHONPATH") else x for x in parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--print-prod-commands", action="store_true")
    a = ap.parse_args()
    papers = json.loads(MANIFEST.read_text())
    if a.only:
        papers = [p for p in papers if p["id"] in set(a.only.split(","))]
    if a.print_prod_commands:
        for p in papers:
            print(prod_command(p))
        return 0
    with ThreadPoolExecutor(max_workers=min(a.workers, 3)) as ex:
        for r in ex.map(run_one, papers):
            print(f"{r['id']:<28} rc={r['rc']}  {r['log']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
