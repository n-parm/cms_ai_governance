"""Extract CMS-stated burden statements for the improvement activities performance category from the final rule.

    python src/extract_cms_burden.py [--input-dir DIR]

Operationalizes "CMS-stated burden" (decisions log 2026-12-05): statements are quoted verbatim, located by fixed start and
end phrases, with the Federal Register page. No burden is estimated here. The script fails if any statement is not found.
Writes data/cms_burden_statements.csv and outputs/cms_burden.md. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

# id, where it sits in the rule, start phrase, end phrase (inclusive)
STATEMENTS = [
    ("B1", "Collection of information requirements, MIPS performance categories",
     "As with the CY 2026 PFS final rule", "for the Promoting Interoperability and improvement activity performance categories."),
    ("B2", "Collection of information requirements, MIPS performance categories",
     "Traditional MIPS reporting for the improvement activities performance", "All MVP participants are only required to attest to one improvement activity."),
    ("B3", "Collection of information requirements, MIPS performance categories",
     "For additional details on historic burden assumptions for the", "CY 2025 PFS final rule (89 FR 98492)."),
    ("B4", "Regulatory impact analysis, additional impacts to clinicians: modifications to the MIPS Improvement Activities Inventory",
     "We do not expect these changes to affect our burden", "remain unchanged for the CY 2027 performance period/2029 MIPS payment year."),
]


def flex(s: str) -> str:
    return r"\s+".join(re.escape(w) for w in s.split())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", default=str(config.DEFAULT_INPUT_DIR))
    a = ap.parse_args(argv)
    files = sorted(Path(a.input_dir).glob("*final.html"))
    if len(files) != 1:
        print(f"expected exactly one '*final.html' in {a.input_dir}, found {len(files)}")
        return 1
    raw = files[0].read_text(encoding="utf-8", errors="ignore")
    text = html.unescape(re.sub(r"<[^>]+>", "", raw))
    rows, problems = [], []
    for sid, where, start, end in STATEMENTS:
        m = re.search(flex(start) + r".*?" + flex(end), text, re.S)
        if not m:
            problems.append(f"{sid} not found: {start!r}")
            continue
        pages = re.findall(r"\[\[Page (\d+)\]\]", text[: m.start()])
        quote = re.sub(r"\s+", " ", re.sub(r"\[\[Page \d+\]\]", " ", m.group(0))).strip()
        rows.append({"statement_id": sid, "source": "Final rule (CMS-1848-F)", "fr_page": pages[-1] if pages else "",
                     "location": where, "quote_verbatim": quote})
    if problems:
        print("PROBLEMS:", *problems, sep="\n  ")
        return 1
    with (config.DATA_DIR / "cms_burden_statements.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    L = ["# CMS-stated burden for the improvement activities category (final rule)", "",
         "Verbatim statements; no burden is estimated by this project.", ""]
    for r in rows:
        L += [f"**{r['statement_id']}** (91 FR {r['fr_page']}; {r['location']})", "", f"> {r['quote_verbatim']}", ""]
    L += ["## What this shows", "",
          "- CMS counts improvement-activity burden as the reporting step (attesting to one or two activities). It did not estimate burden "
          "for traditional MIPS and MVPs separately for this category (B1, B2) and refers to the CY 2025 rule for its assumptions (B3).",
          "- CMS expects the CY 2027 inventory changes, which include IA_AHW_4, not to change its estimates of respondents or response time (B4).",
          "- None of the statements estimates the cost of establishing, maintaining, or monitoring AI policies, the work IA_AHW_4 asks for."]
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    (config.OUTPUT_DIR / "cms_burden.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"extracted {len(rows)} burden statements")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
