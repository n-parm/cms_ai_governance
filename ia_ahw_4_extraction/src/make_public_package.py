"""Build a public-safe copy of the project for GitHub/Zenodo (no copyrighted framework files, no manuscript).
    python src/make_public_package.py
Writes <workspace>/public_release/ (rebuilt each run). Excludes frameworks/raw and frameworks/text (copyrighted
documents and text extracted from them), manuscript/ (unpublished), caches and Office lock files. Keeps the CMS inputs
(US government works), regulation text, curated quotes, all coding sheets and outputs. Adds LICENSE files and a
README_PUBLIC.md with the framework citation/URL/SHA-256 table (read from src/download_frameworks.py).
Then scans every text file for personal paths and reports hits.
Without frameworks/raw, run_all.py needs: python src/download_frameworks.py (fetches all but F07), plus F07 saved by hand.
"""
from __future__ import annotations
import re
import shutil
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
WORKSPACE = PROJECT.parent
OUT = WORKSPACE / "public_release"
INPUTS = ["Federal Register*proposed.html", "Federal Register*final.html", "2027-qpp-final-rule-fact-sheet.pdf"]
EXCLUDE_DIRS = {"__pycache__", "manuscript"}
EXCLUDE_PREFIX = [("frameworks", "raw"), ("frameworks", "text")]
PATTERNS = [r"250006361", r"GEHealthCare", r"OneDrive", r"C:\\Users", r"/Users/", r"@gehealthcare"]

MIT = """MIT License

Copyright (c) 2026 Nicole Parmenter

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

DATA_LICENSE = """Data and documentation license

Coding sheets, derived tables, decision log, agreement report and written documentation (everything except source code
and third-party material) are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0):
https://creativecommons.org/licenses/by/4.0/legalcode

Not covered: (1) US Federal Register and CMS documents (US government works, public domain); (2) short verbatim quotes
from the external frameworks listed in README_PUBLIC.md, which remain the property of their publishers and appear
only as brief excerpts for scholarly analysis. Source code is under the MIT License (see LICENSE).
"""


def _force(func, path, exc):
    import os
    import stat
    os.chmod(path, stat.S_IWRITE)
    func(path)


def skip(rel: Path) -> bool:
    parts = rel.parts
    if any(p in EXCLUDE_DIRS for p in parts):
        return True
    for pre in EXCLUDE_PREFIX:
        if parts[: len(pre)] == pre:
            return True
    n = rel.name
    return n.startswith("~$") or rel.suffix in {".new", ".pyc"}


def framework_table() -> str:
    src = (PROJECT / "src" / "download_frameworks.py").read_text(encoding="utf-8")
    rows = re.findall(r'\("(F\d+)",\s*"([^"]+)",\s*(None|"[^"]*"),\s*"([0-9a-f]{64})"', src)
    out = ["| ID | File name | Source URL | SHA-256 (pinned 2026-11-27) |", "|---|---|---|---|"]
    for fid, name, url, h in rows:
        u = "manual download (see below)" if url == "None" else url.strip('"')
        out.append(f"| {fid} | {name} | {u} | `{h}` |")
    return "\n".join(out)


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT, onexc=_force)
    OUT.mkdir()
    for pat in INPUTS:
        hits = sorted(WORKSPACE.glob(pat))
        if len(hits) != 1:
            print(f"expected one input matching {pat!r}, found {len(hits)}")
            return 1
        shutil.copy2(hits[0], OUT / hits[0].name)
    n = 0
    for p in sorted(PROJECT.rglob("*")):
        rel = p.relative_to(PROJECT)
        if p.is_file() and not skip(rel):
            dest = OUT / PROJECT.name / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            n += 1
    (OUT / "LICENSE").write_text(MIT, encoding="utf-8")
    (OUT / "LICENSE-DATA.txt").write_text(DATA_LICENSE, encoding="utf-8")
    readme = f"""# IA_AHW_4 governance study: public materials
Code, data and coding sheets for "From Attestation to Accountability: An Empirical Evaluation of Medicare's New Clinical
AI Governance Incentive" (Parmenter and Weaver). Start with `ia_ahw_4_extraction/README.md`.

Licenses: code MIT (`LICENSE`); data and documentation CC BY 4.0 (`LICENSE-DATA.txt`).

## What is not included
The external framework documents and the text extracted from them are copyrighted by their publishers, so
`ia_ahw_4_extraction/frameworks/raw/` and `frameworks/text/` are omitted, as is the unpublished manuscript. The
curated quotes used in the analysis remain in `ia_ahw_4_extraction/data/` and `src/framework_seed.py`.

## Re-creating the framework files
From `ia_ahw_4_extraction/`: `python src/download_frameworks.py` fetches every file below except F07 and checks its
SHA-256. F07 (Duke ABCDS, Economou-Zavlanos et al., JAMIA 2024, doi 10.1093/jamia/ocad221) must be saved by hand from
https://pmc.ncbi.nlm.nih.gov/articles/PMC10873841/ as `frameworks/raw/F07_duke_jamia_pmc.pdf`. Then run
`python src/run_all.py --skip-download`. Publishers can change files after the pin date; a hash mismatch is reported,
not overwritten.

{framework_table()}

Frameworks F03, F08, F09 and F12 were downloaded during screening but no controls were drawn from them; see
`data/framework_screening_log.csv`.
"""
    (OUT / "README_PUBLIC.md").write_text(readme, encoding="utf-8")
    print(f"wrote {OUT} ({n} project files)")

    hits = 0
    for p in sorted(OUT.rglob("*")):
        if p.name != "make_public_package.py" and p.is_file() and p.suffix.lower() in {".py", ".md", ".csv", ".txt", ".json", ".html", ".htm"}:
            try:
                t = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for pat in PATTERNS:
                if re.search(pat, t, re.I):
                    print(f"  PERSONAL-PATH HIT {pat!r}: {p.relative_to(OUT)}")
                    hits += 1
    print("scan: no personal-path hits" if not hits else f"scan: {hits} hit(s); review before posting")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
