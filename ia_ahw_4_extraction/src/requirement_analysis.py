"""Requirement-level results and proposed-vs-final comparison, from the researcher's sheet 3 (no new coding).

    python src/requirement_analysis.py

Inputs: recode/completed/requirement_coding.csv (researcher's manual codes), data/atomic_requirements_draft.csv (verbatim text).
Outputs:
  data/requirement_results.csv            one row per requirement with the specificity count (0-6) added
  outputs/requirement_results.md          distributions of specificity, evidence level, auditability, mechanism and burden,
                                          overall and by source document
  data/proposed_final_comparison.csv      provision-by-provision comparison of the proposed preamble, final preamble, final
                                          rule response and CMS fact sheet, with the researcher's codes beside the text
  recode/completed/change_coding.csv      created ONLY if it does not exist: the sheet where the researcher classifies each
                                          provision change (added, removed, strengthened, weakened, clarified, unchanged).
                                          Never overwritten.
Standard library only; deterministic.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
CODING = ROOT / "recode" / "completed" / "requirement_coding.csv"
CHANGE_SHEET = ROOT / "recode" / "completed" / "change_coding.csv"
SPEC = ["who_acts_1_0", "action_1_0", "object_1_0", "criteria_or_method_1_0", "timing_or_frequency_1_0", "threshold_or_measure_1_0"]
SPEC_LABEL = ["who acts", "action", "object", "criteria or method", "timing or frequency", "threshold or measure"]
EVIDENCE = ["none", "policy", "process", "outcome", "trace"]
AUD = ["0", "1", "2", "3"]
AUD_LABEL = {"0": "not checkable", "1": "existence checkable", "2": "content checkable", "3": "performance checkable"}
MECH = ["none", "attestation", "documentation", "audit", "other"]
BURDEN = ["one-time", "recurring", "none"]
SOURCES = [("fact sheet", "CMS QPP fact sheet"), ("final rule", "Final rule"), ("proposed rule", "Proposed rule")]

# Provisions compared across documents: id, label, atomic rows per document (proposed preamble, final preamble,
# final rule response, fact sheet). Empty = not stated in that document's text.
PROVISIONS = [
    ("P1", "Activity statement: implement and participate in organizational AI initiatives",
     ["ATOM-PROP-0001"], ["ATOM-FINAL-0001"], [], ["ATOM-FS-0001"]),
    ("P2", "Policies or procedures exist (establish; establish and maintain)",
     ["ATOM-PROP-0002"], ["ATOM-FINAL-0002"], ["ATOM-FINAL-0011"], ["ATOM-FS-0003"]),
    ("P3", "Policies address evaluation of AI tools",
     ["ATOM-PROP-0002"], ["ATOM-FINAL-0002"], ["ATOM-FINAL-0012"], ["ATOM-FS-0004"]),
    ("P4", "Policies address deployment of AI tools",
     [], [], ["ATOM-FINAL-0013"], ["ATOM-FS-0005"]),
    ("P5", "Policies address monitoring of AI tools",
     ["ATOM-PROP-0003"], ["ATOM-FINAL-0003"], ["ATOM-FINAL-0014"], ["ATOM-FS-0006"]),
    ("P6", "Named criteria in the policies: fairness, appropriateness, validity, effectiveness",
     [], [], [], ["ATOM-FS-0007", "ATOM-FS-0008", "ATOM-FS-0009", "ATOM-FS-0010"]),
    ("P7", "Policies used for assessing performance, identifying event patterns, mitigation and escalation",
     [], [], [], ["ATOM-FS-0011", "ATOM-FS-0012", "ATOM-FS-0013", "ATOM-FS-0014"]),
    ("P8", "Relationship of the policy requirement to the innovation pathway ('or' vs 'and')",
     ["ATOM-PROP-0004"], ["ATOM-FINAL-0004"], [], ["ATOM-FS-0015"]),
    ("P9", "Attestation to policies that include appropriate safeguards",
     [], [], ["ATOM-FINAL-0015", "ATOM-FINAL-0019"], []),
]
DOCS = ["proposed preamble (CMS-1848-P)", "final preamble (CMS-1848-F)", "final rule response to comments", "CMS QPP fact sheet"]
# Verbatim connecting text shown for P8 (checked against the parent passage, ignoring spacing, punctuation and bullets).
CONTEXT = {
    ("P8", DOCS[0]): "Clinicians would establish policies for evaluating and monitoring AI tools or participate in developing and refining AI-enabled resources",
    ("P8", DOCS[1]): "Clinicians will establish policies for evaluating and monitoring AI tools or participate in developing and refining AI-enabled resources",
    ("P8", DOCS[3]): "determining appropriate risk mitigation and escalation actions and Engage in or support innovative initiatives",
}


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def dist(rows, col, cats):
    k = Counter(r[col] for r in rows)
    return [k.get(c, 0) for c in cats]


def main() -> int:
    if not CODING.exists():
        print(f"MISSING researcher coding: {CODING}")
        return 1
    coded = read(CODING)
    atomic = {a["requirement_id"]: a for a in read(DATA / "atomic_requirements_draft.csv")}
    problems = []
    for r in coded:
        for c in SPEC:
            if r[c].strip() not in ("0", "1"):
                problems.append(f"{r['recode_id']} {c}={r[c]!r}")
        for c, allowed in (("evidence_level", EVIDENCE), ("auditability_0_1_2_3", AUD), ("verification_mechanism_named", MECH), ("burden_type", BURDEN)):
            if r[c].strip() not in allowed:
                problems.append(f"{r['recode_id']} {c}={r[c]!r}")
    if problems:
        print("PROBLEMS (invalid values in the researcher's sheet):", *problems, sep="\n  ")
        return 1

    rows = []
    for r in coded:
        src = "fact sheet" if r["source"].startswith("CMS QPP") else ("final rule" if r["source"].startswith("Final") else "proposed rule")
        out = {"recode_id": r["recode_id"], "requirement_id": r["requirement_id"], "source": src, "this_row_is_about": r["this_row_is_about"],
               "cms_text_verbatim": r["cms_text_verbatim"], **{c: r[c].strip() for c in SPEC},
               "specificity_count_0_6": sum(int(r[c]) for c in SPEC),
               "evidence_level": r["evidence_level"].strip(), "auditability_0_1_2_3": r["auditability_0_1_2_3"].strip(),
               "verification_mechanism_named": r["verification_mechanism_named"].strip(), "burden_type": r["burden_type"].strip(),
               "researcher_note": r["note"].strip()}
        rows.append(out)
    with (DATA / "requirement_results.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    groups = [("All rows", rows)] + [(label, [r for r in rows if r["source"] == key]) for key, label in SOURCES]
    L = ["# Requirement-level results (IA_AHW_4)", "",
         "From the researcher's manual coding of sheet 3 (`recode/completed/requirement_coding.csv`), checked against the coding rules with AI help.",
         "Rows from different documents restate the same provisions, so the source breakdown is the main view; the fact sheet is the official description.",
         "Preliminary until inter-rater agreement with the independent second coder is available.", "",
         "## Operational specificity (rows stating each element)", "",
         "| Group | Rows | " + " | ".join(SPEC_LABEL) + " | Mean count (of 6) |", "|---|---|" + "---|" * (len(SPEC) + 1)]
    for label, g in groups:
        if g:
            L.append(f"| {label} | {len(g)} | " + " | ".join(str(sum(int(r[c]) for r in g)) for c in SPEC)
                     + f" | {sum(r['specificity_count_0_6'] for r in g) / len(g):.1f} |")
    for title, col, cats, lab in (("Evidence level implied", "evidence_level", EVIDENCE, None),
                                  ("Auditability", "auditability_0_1_2_3", AUD, AUD_LABEL),
                                  ("Verification mechanism named in the IA_AHW_4 text", "verification_mechanism_named", MECH, None),
                                  ("Burden type", "burden_type", BURDEN, None)):
        heads = [f"{c} {lab[c]}" if lab else c for c in cats]
        L += ["", f"## {title}", "", "| Group | Rows | " + " | ".join(heads) + " |", "|---|---|" + "---|" * len(cats)]
        for label, g in groups:
            if g:
                L.append(f"| {label} | {len(g)} | " + " | ".join(str(x) for x in dist(g, col, cats)) + " |")
    top = max(int(r["auditability_0_1_2_3"]) for r in rows)
    L += ["", "## Key points", "",
          f"- No requirement states timing or frequency ({sum(int(r['timing_or_frequency_1_0']) for r in rows)} of {n}) or a threshold or measure "
          f"({sum(int(r['threshold_or_measure_1_0']) for r in rows)} of {n}).",
          f"- Highest auditability coded: {top} ({AUD_LABEL[str(top)]}). No requirement is performance checkable."
          if top < 3 else f"- Highest auditability coded: {top}.",
          f"- Evidence implied is a policy in {sum(1 for r in rows if r['evidence_level'] == 'policy')} of {n} rows; process, outcome or trace evidence in "
          f"{sum(1 for r in rows if r['evidence_level'] in ('process', 'outcome', 'trace'))}.",
          f"- Verification mechanism named in the activity text: {', '.join(sorted({r['verification_mechanism_named'] for r in rows} - {'none'})) or 'none'} "
          f"({sum(1 for r in rows if r['verification_mechanism_named'] != 'none')} of {n} rows). General MIPS rules (attestation of a 90-day period, "
          "certification, 6-year retention, selective audit) apply to every activity; see regulations/text/."]
    OUT.mkdir(exist_ok=True)
    (OUT / "requirement_results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")

    # ---------------- proposed vs final comparison ----------------
    code_by_req = {r["requirement_id"]: r for r in rows}

    key = lambda s: re.sub(r"[^a-z0-9]+", "", s.lower())

    def cell(ids, pid=None, dname=None):
        extra = CONTEXT.get((pid, dname))
        if not ids and not extra:
            return "", "", "not stated"
        texts = []
        for i in ids:
            t = ws(atomic[i]["source_span_verbatim"])
            if t not in texts:
                texts.append(t)
        if extra:
            parent = key(atomic[ids[0]]["verbatim_parent_passage"]) if ids else ""
            if key(extra) not in parent:
                raise SystemExit(f"context phrase not found in parent text for {pid} / {dname}: {extra!r}")
            texts.append(f"[connecting text] {extra}")
        text = " || ".join(texts)
        cr = [code_by_req[i] for i in ids if i in code_by_req]
        codes = "; ".join(f"{c['requirement_id']}: spec {c['specificity_count_0_6']}, {c['evidence_level']}, aud {c['auditability_0_1_2_3']}, {c['burden_type']}" for c in cr) \
            or "not codable (not a governance requirement)"
        return " ; ".join(ids), text, codes

    comp = []
    for pid, label, *docs in PROVISIONS:
        row = {"provision_id": pid, "provision": label}
        for dname, ids in zip(DOCS, docs):
            ids_s, text, codes = cell(ids, pid, dname)
            row[f"{dname} | rows"] = ids_s
            row[f"{dname} | text"] = text
            row[f"{dname} | researcher codes"] = codes
        comp.append(row)
    with (DATA / "proposed_final_comparison.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(comp[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(comp)

    if not CHANGE_SHEET.exists():
        with CHANGE_SHEET.open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["provision_id", "provision", "proposed_text", "final_text", "change_type", "note"], lineterminator="\n")
            w.writeheader()
            for c in comp:
                prop = c[f"{DOCS[0]} | text"] or "(not stated in the proposed preamble)"
                fin = " || ".join(x for x in (c[f"{DOCS[3]} | text"], c[f"{DOCS[2]} | text"], c[f"{DOCS[1]} | text"]) if x)
                w.writerow({"provision_id": c["provision_id"], "provision": c["provision"], "proposed_text": prop, "final_text": fin, "change_type": "", "note": ""})
        print(f"created {CHANGE_SHEET} for the researcher to fill in (change_type: added, removed, strengthened, weakened, clarified, unchanged)")
    print(f"requirement results for {n} rows; {len(comp)} provisions compared")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
