"""Leave-one-framework-out sensitivity analysis (prespecified in the proposal).

For each of the 3 source families, drop it and recompute which controls are recommended by BOTH remaining families
("consensus without family X"), then tabulate the researcher's CMS coverage codes for those controls. Shows whether the
coverage pattern among consensus controls depends on any single family.
Reads data/control_matrix.csv and data/cms_coverage_coding.csv (no new coding). Writes data/leave_one_framework_out.csv
and outputs/leave_one_framework_out.md. Standard library only; deterministic.
"""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
FAMILIES = ["NIST", "JC-CHAI+Duke", "FUTURE-AI"]


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    matrix = {r["control_id"]: r for r in read(DATA / "control_matrix.csv")}
    cov = {r["control_id"]: r for r in read(DATA / "cms_coverage_coding.csv")}
    rows = []
    scenarios = [("all 3 families (main analysis)", FAMILIES, 3)] + [(f"without {f}", [g for g in FAMILIES if g != f], 2) for f in FAMILIES]
    for label, fams, need in scenarios:
        ids = sorted(cid for cid, m in matrix.items() if sum(int(m[f]) for f in fams) == need)
        k = Counter(cov[c]["cms_code"] for c in ids)
        ka = Counter(cov[c]["alternative_code"] or cov[c]["cms_code"] for c in ids)
        rows.append({"scenario": label, "families_used": " + ".join(fams), "consensus_controls": len(ids),
                     "cms_absent": k["0"], "cms_partial": k["1"], "cms_explicit": k["2"],
                     "absent_share": f"{k['0'] / len(ids):.2f}" if ids else "",
                     "absent_if_alternatives": ka["0"], "control_ids": " ".join(ids)})
    with (DATA / "leave_one_framework_out.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    L = ["# Leave-one-framework-out sensitivity", "",
         "Consensus controls = recommended by every family in the scenario (all 3 in the main analysis; both remaining families when one is left out). "
         "CMS codes are the researcher's manual codes.", "",
         "| Scenario | Consensus controls | CMS absent (0) | Partial (1) | Explicit (2) | Share absent | Absent if ambiguous codes take alternatives |",
         "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['scenario']} | {r['consensus_controls']} | {r['cms_absent']} | {r['cms_partial']} | {r['cms_explicit']} | {r['absent_share']} | {r['absent_if_alternatives']} |")
    OUT.mkdir(exist_ok=True)
    (OUT / "leave_one_framework_out.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(r["scenario"], r["consensus_controls"], r["cms_absent"], r["cms_partial"], r["cms_explicit"], r["absent_if_alternatives"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
