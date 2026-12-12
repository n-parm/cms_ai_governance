"""Build the report-ready results table: external-framework concordance beside CMS coverage, one row per control.

    python src/make_results_table.py

Reads data/control_matrix.csv and data/cms_coverage_coding.csv only (no new coding, no judgment added).
Writes data/results_table.csv and outputs/results_table.md. Standard library only; deterministic.
Run after framework_matrix.py and code_coverage.py (run_all.py does this).
"""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
FAMILIES = ["NIST", "JC-CHAI+Duke", "FUTURE-AI"]
TIER_ORDER = ["strong consensus (3 of 3)", "supported (2 of 3)", "single-source (1 of 3)"]
CODE_WORD = {"0": "Absent", "1": "Partial", "2": "Explicit"}


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def cell(row: dict, fam: str) -> str:
    v = row[fam]
    note = row.get(fam + "_note", "")
    return v + ("\u2020" if v == "0" and note else "")  # dagger: 0, but weak-only or developer-only evidence exists


def main() -> int:
    matrix = {r["control_id"]: r for r in read(DATA / "control_matrix.csv")}
    cov = {r["control_id"]: r for r in read(DATA / "cms_coverage_coding.csv")}
    if set(matrix) != set(cov):
        print("control sets differ between control_matrix.csv and cms_coverage_coding.csv")
        return 1
    rows = []
    for cid, m in matrix.items():
        c = cov[cid]
        rows.append({
            "control_id": cid, "control": m["control"], "nearest_protocol_domain": m["nearest_protocol_domain"],
            "consensus_tier": c["consensus_tier"], "families_recommending": m["families_primary"],
            **{f: m[f] for f in FAMILIES}, **{f + "_note": m.get(f + "_note", "") for f in FAMILIES},
            "cms_code": c["cms_code"], "cms_coverage": CODE_WORD[c["cms_code"]], "alternative_code": c["alternative_code"],
            "ambiguous": c["ambiguous"], "researcher_note": c["researcher_note"], "coded_by": c["coded_by"],
        })
    rows.sort(key=lambda r: (TIER_ORDER.index(r["consensus_tier"]), -int(r["cms_code"]), r["control_id"]))
    fields = list(rows[0].keys())
    with (DATA / "results_table.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    cnt = Counter(r["cms_code"] for r in rows)
    alt_cnt = Counter((r["alternative_code"] or r["cms_code"]) for r in rows)
    L = ["# Results: external AI-governance consensus and CMS coverage of IA_AHW_4", "",
         "One row per governance control. Source: `data/results_table.csv` (built from `data/control_matrix.csv` and `data/cms_coverage_coding.csv`).", "",
         "## How to read this", "",
         "- **External columns:** 1 = the source family recommends the control to the organisation that deploys AI (strong recommendation); 0 = not found. "
         "\u2020 = 0, but the family mentions it only weakly or only for AI developers.",
         "- **Consensus tier:** strong = all 3 independent source families recommend it; supported = 2 of 3; single-source = 1 of 3. "
         "NIST (RMF + Playbook), JC-CHAI+Duke and FUTURE-AI are the 3 families.",
         "- **CMS coverage:** 0 = not identified in the CMS text coded; 1 = partly named; 2 = every element named. "
         "The text coded is the final-rule IA_AHW_4 materials: the CMS QPP fact sheet activity description and the final-rule discussion.",
         "- **Alt.:** the other defensible code the researcher recorded where the CMS wording is ambiguous.",
         "- CMS codes were assigned manually by the researcher.", "",
         "## Summary", "",
         f"- {n} controls. CMS coverage (primary codes): {cnt['0']} absent, {cnt['1']} partial, {cnt['2']} explicit. "
         f"If every ambiguous control took its alternative code: {alt_cnt['0']} absent, {alt_cnt['1']} partial, {alt_cnt['2']} explicit.", "",
         "| External consensus tier | Controls | CMS absent (0) | CMS partial (1) | CMS explicit (2) |", "|---|---|---|---|---|"]
    for t in TIER_ORDER:
        sub = [r for r in rows if r["consensus_tier"] == t]
        k = Counter(r["cms_code"] for r in sub)
        L.append(f"| {t} | {len(sub)} | {k['0']} | {k['1']} | {k['2']} |")
    L += ["", "## Concordance and CMS coverage by control", ""]
    for t in TIER_ORDER:
        sub = [r for r in rows if r["consensus_tier"] == t]
        L += [f"### {t[0].upper() + t[1:]}", "", "| ID | Control | NIST | JC-CHAI+Duke | FUTURE-AI | CMS | Alt. |", "|---|---|---|---|---|---|---|"]
        for r in sub:
            L.append(f"| {r['control_id']} | {r['control']} | " + " | ".join(cell({**{f: r[f] for f in FAMILIES}, **{f + '_note': r[f + '_note'] for f in FAMILIES}}, f) for f in FAMILIES)
                     + f" | {r['cms_code']} ({r['cms_coverage']}) | {r['alternative_code'] or '-'} |")
        L.append("")
    L += ["## Limitations to state with these results", "",
          "- Absence means only that a control was not identified in the CMS text coded. It does not show that organisations do not perform it, and it is not by itself a policy deficiency.",
          "- IA_AHW_4 is a voluntary improvement activity: CMS states that creating it does not compel any clinician to participate.",
          "- The official activity description comes from a CMS-authored fact sheet, because the Federal Register Appendix 2 table is image-only. It was not compared word for word with that table.",
          "- CMS codes were assigned by one researcher; inter-rater agreement with an independent second coder is pending. The controls, framework evidence mapping, and strength and actor labels were drafted with AI assistance and reviewed by the researcher.",
          "- Only three independent source families were eligible, so the consensus tiers rest on small numbers. The NIST Playbook was used in part and NIST AI 600-1 was not extracted.",
          "- Consensus tier describes external agreement only. It was fixed before CMS coding and is not a weighting of importance."]
    OUT.mkdir(exist_ok=True)
    (OUT / "results_table.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote results_table for {n} controls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
