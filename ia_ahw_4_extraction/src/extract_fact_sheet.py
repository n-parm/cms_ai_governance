"""Extract the IA_AHW_4 row (Appendix F, page 52) from the CMS QPP fact sheet PDF.

Needs pypdf (the main pipeline does not). Run only when regenerating the text file:
    python src/extract_fact_sheet.py [path-to-2027-qpp-final-rule-fact-sheet.pdf]
Writes data/ia_ahw_4_official_description_fact_sheet.txt (unedited pypdf text plus file hash).
"""
import hashlib
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "2027-qpp-final-rule-fact-sheet.pdf"
h = hashlib.sha256(pdf.read_bytes()).hexdigest()
text = PdfReader(str(pdf)).pages[51].extract_text()
out = (
    "SOURCE: CMS 'Calendar Year (CY) 2027 Medicare Physician Fee Schedule (PFS) Final Rule: Quality Payment Program (QPP) Fact Sheet and Policy Comparison Table'\n"
    f"FILE: {pdf.name}\nSHA256: {h}\n"
    "LOCATION: Appendix F, PDF page 52 (printed page 52). Row: Clinician Use of Artificial Intelligence (AI) to Improve Patient Care\n"
    "NOTE: CMS-authored fact sheet, not the Federal Register Appendix 2 image table itself. Text extracted with pypdf, unedited.\n"
    f"----- BEGIN EXTRACTED TEXT -----\n{text}\n----- END -----\n"
)
(ROOT / "data").mkdir(exist_ok=True)
(ROOT / "data" / "ia_ahw_4_official_description_fact_sheet.txt").write_text(out, encoding="utf-8", newline="\n")
print("sha256", h)
