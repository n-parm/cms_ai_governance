"""Convert the downloaded framework documents in frameworks/raw to plain text in frameworks/text.

PDFs: pypdf (pip install pypdf), one '[[PAGE n]]' marker per page.  HTML: standard library only.
Run after download_frameworks.py:
    python src/extract_framework_text.py
Output files use LF line endings. Raw files are never modified. src/framework_matrix.py reads the text files and
checks that every curated quote still occurs in them (whitespace, hyphen and apostrophe insensitive).
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "frameworks" / "raw"
TEXT = ROOT / "frameworks" / "text"

# raw file -> output text file
JOBS = [
    ("F01_nist_ai_rmf_1_0.pdf", "F01_nist_ai_rmf_1_0.txt"),
    ("F02_nist_playbook.pdf", "F02_nist_playbook.txt"),
    ("F03_nist_ai_600_1.pdf", "F03_nist_ai_600_1.txt"),
    ("F04_jc_chai_ruaih.pdf", "F04_jc_chai_ruaih.txt"),
    ("F05_future_ai_bmj.pdf", "F05_future_ai_bmj.txt"),
    ("F07_duke_jamia_pmc.pdf", "F07_duke_jamia_ocad221.txt"),
    ("F08_chai_blueprint_v1.pdf", "F08_chai_blueprint_v1.txt"),
    ("F09_chai_responsible_ai_guide.pdf", "F09_chai_responsible_ai_guide.txt"),
    ("F12_who_lmm_2024.pdf", "F12_who_lmm_2024.txt"),
]


def pdf_text(path: Path) -> str:
    from pypdf import PdfReader

    out = []
    for i, page in enumerate(PdfReader(str(path)).pages, 1):
        try:
            tx = page.extract_text() or ""
        except Exception as e:  # noqa: BLE001 - keep going, mark the page
            tx = f"[[EXTRACT ERROR {e}]]"
        out.append(f"\n[[PAGE {i}]]\n{tx}")
    return "".join(out)


def html_text(path: Path) -> str:
    h = path.read_text(encoding="utf-8", errors="ignore")
    h = re.sub(r"(?is)<(script|style).*?</\1>", "", h)
    t = html.unescape(re.sub(r"(?s)<[^>]+>", "\n", h))
    return re.sub(r"\n\s*\n+", "\n", t)


def main() -> int:
    TEXT.mkdir(parents=True, exist_ok=True)
    missing = 0
    for raw_name, out_name in JOBS:
        src = RAW / raw_name
        if not src.exists():
            print(f"MISSING {raw_name} (run download_frameworks.py)")
            missing += 1
            continue
        t = pdf_text(src) if src.suffix.lower() == ".pdf" else html_text(src)
        (TEXT / out_name).write_text(t, encoding="utf-8", newline="\n")
        print(f"{out_name}: {len(t)} chars")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
