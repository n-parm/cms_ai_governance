"""Score inter-rater agreement between the researcher and the independent second coder.

    python src/score_recode.py [--researcher DIR] [--second DIR] [--out DIR]

Coders:
  researcher    recode/completed/      (primary coding)
  second coder  recode/second_coder/   (independent coder)
Writes recode/agreement_report.md covering all three sheets.
Statistics: n, exact agreement, Cohen's kappa; quadratic-weighted kappa for ordinal codes (coverage 0-2,
auditability 0-3, specificity count 0-6). Kappa is unstable with few items or skewed categories and undefined when a
coder uses one value for every item, so the agreement tables and disagreement lists are the main output.
Missing files or blank cells are reported, never guessed. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ["who_acts_1_0", "action_1_0", "object_1_0", "criteria_or_method_1_0", "timing_or_frequency_1_0", "threshold_or_measure_1_0"]
EVIDENCE = ["none", "policy", "process", "outcome", "trace"]
MECH = ["none", "attestation", "documentation", "audit", "other"]
BURDEN = ["one-time", "recurring", "none"]


def read(path: Path):
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {r["recode_id"]: r for r in csv.DictReader(fh)}


def kappa(a, b, cats, weighted=False):
    n = len(a)
    if n == 0:
        return None
    k = len(cats)
    ix = {c: i for i, c in enumerate(cats)}
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[ix[x]][ix[y]] += 1
    ra = [sum(obs[i]) for i in range(k)]
    rb = [sum(obs[i][j] for i in range(k)) for j in range(k)]

    def w(i, j):
        return ((i - j) ** 2) / ((k - 1) ** 2) if weighted else (0 if i == j else 1)

    den = sum(w(i, j) * ra[i] * rb[j] for i in range(k) for j in range(k)) / (n * n)
    if den == 0:
        return None
    return 1 - (sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k)) / n) / den


def f2(x):
    return "undefined" if x is None else f"{x:.2f}"


def norm_int(v, allowed):
    v = (v or "").strip()
    return int(v) if v.isdigit() and int(v) in allowed else None


def norm_cat(v, allowed):
    v = (v or "").strip().lower()
    return v if v in allowed else None


def compare(L, title, A, B, ids, getter, cats, weighted, label):
    pairs, missing = [], []
    for rid in ids:
        a = getter(A[rid]) if rid in A else None
        b = getter(B[rid]) if rid in B else None
        if a is None or b is None:
            missing.append(rid)
        else:
            pairs.append((rid, a, b))
    n = len(pairs)
    agree = sum(1 for _, a, b in pairs if a == b)
    xa, xb = [a for _, a, _ in pairs], [b for _, _, b in pairs]
    L += [f"#### {title}", "",
          f"- Items compared: {n} of {len(ids)}" + (f" (missing or invalid: {', '.join(missing)})" if missing else ""),
          f"- Exact agreement: {agree}/{n}" + (f" = {agree / n:.0%}" if n else ""),
          f"- Cohen's kappa: {f2(kappa(xa, xb, cats))}" + (f"; quadratic-weighted kappa: {f2(kappa(xa, xb, cats, True))}" if weighted else ""),
          "", "| Researcher \\ Second coder | " + " | ".join(str(c) for c in cats) + " |", "|---|" + "---|" * len(cats)]
    for x in cats:
        L.append(f"| {x} | " + " | ".join(str(sum(1 for _, a, b in pairs if a == x and b == y)) for y in cats) + " |")
    dis = [(rid, a, b) for rid, a, b in pairs if a != b]
    L += ["", "Disagreements: " + ("none" if not dis else "; ".join(f"{label(rid)}: researcher {a}, second coder {b}" for rid, a, b in dis)), ""]


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--researcher", default=str(ROOT / "recode" / "completed"))
    ap.add_argument("--second", default=str(ROOT / "recode" / "second_coder"))
    ap.add_argument("--out", default=str(ROOT / "recode"))
    a = ap.parse_args(argv)
    R, S = Path(a.researcher), Path(a.second)
    blank = ROOT / "recode" / "blank"
    bcov = read(blank / "coverage_recode.csv") or {}
    bcell = read(blank / "framework_cell_recode.csv") or {}
    breq = read(blank / "requirement_coding.csv") or {}
    cov_label = lambda rid: f"{rid} {bcov.get(rid, {}).get('control', '')}".strip()
    cell_label = lambda rid: f"{rid} {bcell.get(rid, {}).get('control', '')} / {bcell.get(rid, {}).get('source_family', '')}"
    req_label = lambda rid: f"{rid} {breq.get(rid, {}).get('requirement_id', '')} ({breq.get(rid, {}).get('this_row_is_about', '')})"

    L = ["# Inter-rater agreement report", "",
         "Researcher = primary coder (recode/completed). Second coder = independent coder (recode/second_coder).", ""]
    names = ("coverage_recode.csv", "framework_cell_recode.csv", "requirement_coding.csv")
    files = {(who, n): read(d / n) for who, d in (("researcher", R), ("second coder", S)) for n in names}
    L += ["## Files", "", "| Coder | Sheet | Status |", "|---|---|---|"]
    L += [f"| {who} | {n} | {'found' if files[(who, n)] is not None else 'not yet saved'} |" for who in ("researcher", "second coder") for n in names] + [""]

    L += ["## Agreement", ""]
    scored = False
    for n, ids, title, fn, cats, w, lab in (
        ("coverage_recode.csv", list(bcov), "Sheet 1: CMS coverage code (0/1/2)", lambda r: norm_int(r.get("your_code_0_1_2"), {0, 1, 2}), [0, 1, 2], True, cov_label),
        ("framework_cell_recode.csv", list(bcell), "Sheet 2: framework cell (1/0)", lambda r: norm_int(r.get("your_value_1_0"), {0, 1}), [0, 1], False, cell_label),
    ):
        A, B = files[("researcher", n)], files[("second coder", n)]
        if A is None or B is None:
            L += [f"#### {title}", "", "Not scored: both coders' files are needed.", ""]
            continue
        scored = True
        compare(L, title, A, B, ids, fn, cats, w, lab)

    A, B = files[("researcher", "requirement_coding.csv")], files[("second coder", "requirement_coding.csv")]
    if A is None or B is None:
        L += ["#### Sheet 3: requirement-level coding", "", "Not scored: both coders' files are needed.", ""]
    else:
        scored = True
        ids = list(breq)

        def spec_count(r):
            vals = [norm_int(r.get(c), {0, 1}) for c in SPEC]
            return None if any(v is None for v in vals) else sum(vals)

        for col in SPEC:
            compare(L, f"Sheet 3 specificity element: {col}", A, B, ids, lambda r, c=col: norm_int(r.get(c), {0, 1}), [0, 1], False, req_label)
        compare(L, "Sheet 3 operational specificity (count of 6 elements)", A, B, ids, spec_count, list(range(7)), True, req_label)
        compare(L, "Sheet 3 evidence level", A, B, ids, lambda r: norm_cat(r.get("evidence_level"), EVIDENCE), EVIDENCE, False, req_label)
        compare(L, "Sheet 3 auditability (0-3)", A, B, ids, lambda r: norm_int(r.get("auditability_0_1_2_3"), {0, 1, 2, 3}), [0, 1, 2, 3], True, req_label)
        compare(L, "Sheet 3 verification mechanism named", A, B, ids, lambda r: norm_cat(r.get("verification_mechanism_named"), MECH), MECH, False, req_label)
        compare(L, "Sheet 3 burden type", A, B, ids, lambda r: norm_cat(r.get("burden_type"), BURDEN), BURDEN, False, req_label)

    L += ["## How to use this", "",
          "- A disagreement means the definition, the text, or a coder's reading needs a second look; it does not say who is right.",
          "- Resolve disagreements by re-reading the source text together after both coders finish; record each decision in outputs/decisions_log.md.",
          "- Report this as inter-rater reliability. The researcher's codes (after resolution) are the primary results."]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "agreement_report.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {out / 'agreement_report.md'}" + ("" if scored else " (no researcher/second-coder pair available yet)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
