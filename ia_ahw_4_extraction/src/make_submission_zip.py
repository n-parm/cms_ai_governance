"""Package the capstone for submission: one zip with the inputs, code, data, coding sheets, outputs and manuscript.

    python src/make_submission_zip.py

Writes <workspace>/Parmenter_Capstone_submission.zip with this layout (the pipeline's expected layout):
    Parmenter_Capstone/
        Federal Register ... proposed.html, Federal Register ... final.html, 2027-qpp-final-rule-fact-sheet.pdf   (inputs)
        ia_ahw_4_extraction/   (code, data, outputs, frameworks, regulations, recode, manuscript, README.md)
Anyone can unzip it and run  python ia_ahw_4_extraction/src/run_all.py --skip-download  to regenerate every result.
Excludes caches, Office lock files and '.new' download leftovers. Any manuscript PDF or edited .docx you save in
ia_ahw_4_extraction/manuscript/ is included automatically, so re-run this after exporting the PDF.
Note: frameworks/raw/ holds copyrighted framework PDFs. Fine for a course submission; remove them before posting publicly
(src/download_frameworks.py re-fetches all but the Duke PDF).
"""
from __future__ import annotations

import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
WORKSPACE = PROJECT.parent
OUT = WORKSPACE / "Parmenter_Capstone_submission.zip"
TOP = "Parmenter_Capstone"
INPUTS = ["Federal Register*proposed.html", "Federal Register*final.html", "2027-qpp-final-rule-fact-sheet.pdf"]


def skip(p: Path) -> bool:
    return "__pycache__" in p.parts or p.name.startswith("~$") or p.suffix == ".new" or p.suffix == ".pyc"


def main() -> int:
    files = []
    for pat in INPUTS:
        hits = sorted(WORKSPACE.glob(pat))
        if len(hits) != 1:
            print(f"expected one input matching {pat!r}, found {len(hits)}")
            return 1
        files.append((hits[0], f"{TOP}/{hits[0].name}"))
    for p in sorted(PROJECT.rglob("*")):
        if p.is_file() and not skip(p):
            files.append((p, f"{TOP}/{PROJECT.name}/{p.relative_to(PROJECT).as_posix()}"))
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for src, arc in files:
            z.write(src, arc)
    pdfs = [a for _, a in files if a.endswith(".pdf") and "/manuscript/" in a]
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB, {len(files)} files)")
    print("manuscript PDF included:" if pdfs else "NOTE: no manuscript PDF yet; export it from Word into ia_ahw_4_extraction/manuscript/ and re-run.", *pdfs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
