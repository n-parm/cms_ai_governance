"""Run every step in order and stop at the first failure.

    python src/run_all.py                 # all steps
    python src/run_all.py --skip-download # skip the framework download/hash check (no network needed)

Order: framework file check -> MIPS regulation text (eCFR, 2026-11-09) -> fact-sheet extract -> framework text extract -> screening log -> CMS pipeline -> control matrix -> CMS coverage coding -> results table.
Needs pypdf for the two extract steps (see requirements.txt). Hand-written files (src/*_seed.py, outputs/decisions_log.md)
are never touched.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
STEPS = [
    "download_frameworks",
    "download_regulations",
    "extract_fact_sheet",
    "extract_framework_text",
    "build_screening_log",
    "run_pipeline",
    "framework_matrix",
    "code_coverage",
    "make_results_table",
    "leave_one_out",
    "extract_cms_burden",
    "requirement_analysis",
    "make_evidence_set",
    "build_manuscript",
]


def main(argv: list[str]) -> int:
    steps = [s for s in STEPS if not (s == "download_frameworks" and "--skip-download" in argv)]
    for step in steps:
        print(f"== {step}", flush=True)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")  # no __pycache__; UTF-8 console output
        args = ["--no-network"] if (step == "download_regulations" and "--skip-download" in argv) else []
        rc = subprocess.run([sys.executable, str(SRC / f"{step}.py"), *args], env=env).returncode
        if rc != 0:
            print(f"FAILED: {step} (exit {rc}); stopping.", flush=True)
            return rc
    print("All steps finished.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
