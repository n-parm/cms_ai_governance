"""Build the step 6 CMS coverage table from the researcher's manual coding.

Input (human coding, not regenerated): recode/completed/coverage_recode.csv, the researcher's filled copy of the blank
coverage sheet. Controls are matched to data/control_matrix.csv by control name. Checks: every control coded exactly
once, codes are 0/1/2, an ambiguous code has a valid alternative. Writes data/cms_coverage_coding.csv and
outputs/coverage_summary.md. No codes are added or changed here.
Run after framework_matrix.py:   python src/code_coverage.py
Standard library only.
"""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
CODING = ROOT / "recode" / "completed" / "coverage_recode.csv"
TIER = {3: "strong consensus (3 of 3)", 2: "supported (2 of 3)", 1: "single-source (1 of 3)", 0: "none"}


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    if not CODING.exists():
        print(f"MISSING researcher coding: {CODING}")
        return 1
    controls = read(DATA / "control_matrix.csv")
    by_name = {c["control"]: c for c in controls}
    coded = read(CODING)
    problems, seen, rows = [], set(), []
    for r in coded:
        c = by_name.get(r["control"])
        if c is None:
            problems.append(f"{r['recode_id']}: control name not in control_matrix.csv: {r['control']!r}")
            continue
        cid = c["control_id"]
        if cid in seen:
            problems.append(f"{cid} coded twice")
        seen.add(cid)
        code = r["your_code_0_1_2"].strip()
        amb = r["ambiguous_yes_no"].strip().lower()
        alt = r["alternative_code_if_ambiguous"].strip()
        if code not in ("0", "1", "2"):
            problems.append(f"{cid}: code {code!r} is not 0, 1 or 2")
        if amb not in ("yes", "no", ""):
            problems.append(f"{cid}: ambiguous {amb!r} is not yes or no")
        if alt and (alt not in ("0", "1", "2") or alt == code):
            problems.append(f"{cid}: alternative code {alt!r} is invalid")
        fam = int(c["families_primary"])
        rows.append({
            "control_id": cid, "control": c["control"], "definition": c["definition"],
            "consensus_tier": TIER[fam], "families_primary": fam,
            "cms_code": code, "alternative_code": alt, "ambiguous": amb or "not marked",
            "researcher_note": r["your_note_or_quote"].strip(), "coded_by": "researcher (manual)",
        })
    for c in controls:
        if c["control_id"] not in seen:
            problems.append(f"{c['control_id']} not coded")
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  ", p)
        return 1
    rows.sort(key=lambda r: r["control_id"])
    with (DATA / "cms_coverage_coding.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    def counts(vals):
        k = Counter(vals)
        return k["0"], k["1"], k["2"]

    prim = [r["cms_code"] for r in rows]
    alts = [r["alternative_code"] or r["cms_code"] for r in rows]
    L = ["# Step 6: CMS coverage of governance controls (IA_AHW_4)", "",
         "Coded manually by the researcher. Coding rule and corpus: see outputs/decisions_log.md.",
         "Absence means only that the control was not identified in the CMS text coded. It does not mean organisations do not do it.",
         "", "## Counts", "", "| | 0 absent | 1 partial | 2 explicit |", "|---|---|---|---|",
         "| Primary codes | %s | %s | %s |" % counts(prim),
         "| If every ambiguous control took its alternative code | %s | %s | %s |" % counts(alts),
         "", "## By external consensus tier", "", "| Consensus tier | Controls | 0 | 1 | 2 |", "|---|---|---|---|---|"]
    for t in (TIER[3], TIER[2], TIER[1]):
        sub = [r["cms_code"] for r in rows if r["consensus_tier"] == t]
        L.append(f"| {t} | {len(sub)} | " + " | ".join(str(x) for x in counts(sub)) + " |")
    L += ["", "## Ambiguous controls", ""]
    L += [f"- {r['control_id']} {r['control']}: coded {r['cms_code']}, alternative {r['alternative_code'] or 'none given'}" for r in rows if r["ambiguous"] == "yes"] or ["- none"]
    L += ["", "## Controls coded 1 or 2", ""]
    L += [f"- {r['control_id']} {r['control']}: {r['cms_code']} [{r['consensus_tier']}]" for r in rows if r["cms_code"] != "0"] or ["- none"]
    OUT.mkdir(exist_ok=True)
    (OUT / "coverage_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"coded {len(rows)} controls (researcher); primary 0/1/2 = {counts(prim)}; with alternatives = {counts(alts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
