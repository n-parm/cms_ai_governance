"""Build the AI Governance Evidence Set table and check that every item traces to data.

    python src/make_evidence_set.py

Checks (fails if any is broken):
  * every control in an item exists, is recommended by 2 or 3 source families (data/control_matrix.csv), and was coded
    0 or 1 by the researcher (data/cms_coverage_coding.csv);
  * no control appears in two items;
  * every strong-consensus (3 of 3) control coded 0 or 1 is covered by an item;
  * every supported-tier gap is either covered or listed in NOT_INCLUDED with a reason;
  * the risk-proportion quote occurs in the framework text.
For each control the strong deployer/shared framework quotes are pulled from data/framework_control_extraction.csv.
Writes data/evidence_set.csv and outputs/evidence_set.md. Standard library only.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence_set_seed import COMMON, ITEMS, NOT_INCLUDED, RISK_PROPORTION_QUOTE  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
STRONG, SUPPORTED = "strong consensus (3 of 3)", "supported (2 of 3)"
CODE = {"0": "absent", "1": "partial", "2": "explicit"}


def read(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def key(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def main() -> int:
    cov = {r["control_id"]: r for r in read("cms_coverage_coding.csv")}
    ext = read("framework_control_extraction.csv")
    problems, seen = [], {}
    for it in ITEMS:
        for c in it["controls"]:
            r = cov.get(c)
            if r is None:
                problems.append(f"{it['id']}: unknown control {c}")
                continue
            if r["consensus_tier"] not in (STRONG, SUPPORTED):
                problems.append(f"{it['id']}: {c} is {r['consensus_tier']}, not 2 or 3 families")
            if r["cms_code"] not in ("0", "1"):
                problems.append(f"{it['id']}: {c} is coded {r['cms_code']} (not a gap)")
            if c in seen:
                problems.append(f"{c} appears in {seen[c]} and {it['id']}")
            seen[c] = it["id"]
    gaps = {c for c, r in cov.items() if r["consensus_tier"] in (STRONG, SUPPORTED) and r["cms_code"] in ("0", "1")}
    for c in sorted(gaps - set(seen)):
        if cov[c]["consensus_tier"] == STRONG:
            problems.append(f"strong-consensus gap {c} {cov[c]['control']} is not covered by any item")
        elif c not in NOT_INCLUDED:
            problems.append(f"supported gap {c} {cov[c]['control']} is neither covered nor listed in NOT_INCLUDED")
    for c in NOT_INCLUDED:
        if c in seen or c not in gaps:
            problems.append(f"NOT_INCLUDED lists {c}, which is covered or not a gap")
    fname, loc, quote = RISK_PROPORTION_QUOTE
    if key(quote) not in key((ROOT / "frameworks" / "text" / fname).read_text(encoding="utf-8", errors="ignore")):
        problems.append("risk-proportion quote not found in framework text")
    if problems:
        print("PROBLEMS:", *problems, sep="\n  ")
        return 1

    rows = []
    for it in ITEMS:
        for c in it["controls"]:
            r = cov[c]
            quotes = [f"{e['framework']} ({e['source_location']}): \"{e['source_quote_verbatim']}\"" for e in ext
                      if e["control_id"] == c and e["strength"] == "strong" and e["actor"] in ("deployer", "shared")]
            rows.append({"item_id": it["id"], "item": it["name"], "control_id": c, "control": r["control"],
                         "consensus_tier": r["consensus_tier"], "cms_code": r["cms_code"], "cms_coverage": CODE[r["cms_code"]],
                         "artifact": it["artifact"], "frequency": it["frequency"], "frequency_detail": it["frequency_detail"],
                         "where_kept": COMMON["where_kept"], "reporting_step": COMMON["reporting_step"],
                         "target_auditability": "3 (performance checkable: a dated record an auditor can inspect)",
                         "framework_quotes": " || ".join(quotes)})
    with (DATA / "evidence_set.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    L = ["# Proposed AI Governance Evidence Set (DRAFT)", "",
         "Drafted with AI assistance for the researcher to revise. Every item traces to controls recommended by 2 or 3 independent framework "
         "families and coded absent or partial in the CMS text (checked by `src/make_evidence_set.py`).", "",
         f"- Where evidence is kept: {COMMON['where_kept']}",
         f"- Reporting step: {COMMON['reporting_step']}",
         f"- Risk proportion: frequency and depth scale with how close a tool is to clinical decisions, following the Joint Commission\u2013CHAI guidance ({loc}): \"{quote}\"", "",
         "| Item | Evidence artifact | Frequency | Controls covered (tier; CMS code) |", "|---|---|---|---|"]
    for it in ITEMS:
        ctl = "; ".join(f"{c} {cov[c]['control']} ({'3/3' if cov[c]['consensus_tier'] == STRONG else '2/3'}; {CODE[cov[c]['cms_code']]})" for c in it["controls"])
        L.append(f"| {it['id']} {it['name']} | {it['artifact']} | {it['frequency']}: {it['frequency_detail']} | {ctl} |")
    L += ["", "## Gaps not included (to keep the set minimal)", ""]
    L += [f"- {c} {cov[c]['control']} (2/3; {CODE[cov[c]['cms_code']]}): {why}" for c, why in NOT_INCLUDED.items()]
    L += ["", f"Coverage check: all {sum(1 for c in gaps if cov[c]['consensus_tier'] == STRONG)} strong-consensus gaps are covered; "
          f"{sum(1 for c in gaps if cov[c]['consensus_tier'] == SUPPORTED and c in seen)} of "
          f"{sum(1 for c in gaps if cov[c]['consensus_tier'] == SUPPORTED)} supported gaps are covered."]
    OUT.mkdir(exist_ok=True)
    (OUT / "evidence_set.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"evidence set: {len(ITEMS)} items covering {len(seen)} controls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
