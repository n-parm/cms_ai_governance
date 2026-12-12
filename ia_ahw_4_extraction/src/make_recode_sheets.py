"""Generate the blank coding sheets for the researcher (primary coder) and an independent second coder.

    python src/make_recode_sheets.py

Writes ONLY to recode/blank/. It never touches recode/completed/ (researcher) or recode/second_coder/
(independent coder), and it is deliberately NOT part of run_all.py (so a full rebuild cannot overwrite anyone's work).
Deterministic: ordering and sampling use SHA-256 of a fixed seed string, not random.
All sheets are coded only by the two human coders; no AI-drafted codes are used or kept.

Sheet 1 (CMS coverage, all 35 controls): the researcher codes 0/1/2 from the control definition and the CMS text only.
  Not shown: the consensus tier and the framework evidence rows.
Sheet 2 (framework cells, a stratified sample): the researcher decides whether a source family recommends a control.
  Hidden: the matrix value and the evidence quotes. Sample = SAMPLE_ZERO cells the matrix has as 0 and SAMPLE_ONE as 1.
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from framework_seed import FRAMEWORKS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BLANK = ROOT / "recode" / "blank"
SEED = "ia_ahw_4-recode-2026-11-28"
SAMPLE_ZERO = 12
SAMPLE_ONE = 12
FAMILIES = ["NIST", "JC-CHAI+Duke", "FUTURE-AI"]
CORPUS_PASSAGES = ["FINAL-P0041", "FINAL-P0045", "FINAL-P0046", "FINAL-P0047"]
SPEC_ELEMENTS = ["who_acts_1_0", "action_1_0", "object_1_0", "criteria_or_method_1_0", "timing_or_frequency_1_0", "threshold_or_measure_1_0"]
REQ_CODE_COLUMNS = SPEC_ELEMENTS + ["evidence_level", "auditability_0_1_2_3", "verification_mechanism_named", "burden_type", "note"]


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def write(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():  # leave an existing file alone when its content is already identical (it may be open in Excel)
        try:
            with path.open(encoding="utf-8-sig", newline="") as fh:
                rd = csv.DictReader(fh)
                same = rd.fieldnames == fields and [dict(r) for r in rd] == [{k: str(r[k]) for k in fields} for r in rows]
        except OSError:
            same = False
        if same:
            return
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def order_key(tag: str, ident: str) -> str:
    return hashlib.sha256(f"{SEED}|{tag}|{ident}".encode()).hexdigest()


def main() -> int:
    matrix = {r["control_id"]: r for r in read(DATA / "control_matrix.csv")}
    passages = {r["passage_id"]: r for r in read(DATA / "candidate_policy_passages.csv")}

    # ---------------- Sheet 1: CMS coverage ----------------
    ordered = sorted(matrix.values(), key=lambda r: order_key("cov", r["control_id"]))
    sheet1 = []
    for i, r in enumerate(ordered, 1):
        rid = f"R{i:02d}"
        sheet1.append({"recode_id": rid, "control": r["control"], "definition": r["definition"],
                       "your_code_0_1_2": "", "ambiguous_yes_no": "", "alternative_code_if_ambiguous": "", "your_note_or_quote": ""})
    write(BLANK / "coverage_recode.csv", sheet1,
          ["recode_id", "control", "definition", "your_code_0_1_2", "ambiguous_yes_no", "alternative_code_if_ambiguous", "your_note_or_quote"])

    # CMS corpus reference (verbatim, pulled from the generated files)
    fs = (DATA / "ia_ahw_4_official_description_fact_sheet.txt").read_text(encoding="utf-8")
    body = fs.partition("----- BEGIN EXTRACTED TEXT -----")[2].rpartition("----- END -----")[0].strip("\n")
    parts = ["CMS TEXT TO CODE AGAINST (final IA_AHW_4 materials only). Verbatim; nothing added.", "",
             "=== A. Official activity description: CMS QPP fact sheet, Appendix F, page 52 ===", body, ""]
    for pid in CORPUS_PASSAGES:
        p = passages[pid]
        parts += [f"=== B. Final rule, Federal Register p. {p['page_number']} ({p['passage_type_preliminary']}) [{pid}] ===", p["verbatim_text"].rstrip(), ""]
    (BLANK / "cms_text_to_code_against.txt").parent.mkdir(parents=True, exist_ok=True)
    (BLANK / "cms_text_to_code_against.txt").write_text("\n".join(parts), encoding="utf-8", newline="\n")

    # ---------------- Sheet 2: framework cells ----------------
    fam_docs = {}
    for fid, fam, short, ver, stem in FRAMEWORKS:
        fam_docs.setdefault(fam, []).append(f"{short} (frameworks/text/{stem}.txt)")
    cells = [(cid, fam, matrix[cid][fam]) for cid in matrix for fam in FAMILIES]
    zeros = sorted([c for c in cells if c[2] == "0"], key=lambda c: order_key("cell", f"{c[0]}|{c[1]}"))[:SAMPLE_ZERO]
    ones = sorted([c for c in cells if c[2] == "1"], key=lambda c: order_key("cell", f"{c[0]}|{c[1]}"))[:SAMPLE_ONE]
    sample = sorted(zeros + ones, key=lambda c: order_key("cellorder", f"{c[0]}|{c[1]}"))
    sheet2 = []
    for i, (cid, fam, val) in enumerate(sample, 1):
        rid = f"F{i:02d}"
        sheet2.append({"recode_id": rid, "control": matrix[cid]["control"], "definition": matrix[cid]["definition"],
                       "source_family": fam, "documents_in_this_family": " | ".join(fam_docs[fam]),
                       "your_value_1_0": "", "your_quote_and_location": ""})
    write(BLANK / "framework_cell_recode.csv", sheet2,
          ["recode_id", "control", "definition", "source_family", "documents_in_this_family", "your_value_1_0", "your_quote_and_location"])

    # ---------------- Sheet 3: requirement-level coding (specificity, evidence level, auditability, burden) ----------------
    atomic = read(DATA / "atomic_requirements_draft.csv")
    src_order = {"fact_sheet": 0, "final": 1, "proposed": 2}
    src_label = {"fact_sheet": "CMS QPP fact sheet (official activity description)", "final": "Final rule (CMS-1848-F)", "proposed": "Proposed rule (CMS-1848-P)"}
    reqs = [a for a in atomic if a["activity_id"] == "IA_AHW_4" and a["codable"] in ("yes", "review")]
    reqs.sort(key=lambda a: (src_order[a["stage"]], a["requirement_id"]))
    sheet3 = []
    for i, a in enumerate(reqs, 1):
        sheet3.append({
            "recode_id": f"Q{i:02d}", "requirement_id": a["requirement_id"], "source": src_label[a["stage"]], "page": a["page"],
            "cms_text_verbatim": re.sub(r"\s+", " ", a["source_span_verbatim"]).strip(), "this_row_is_about": a["anchor_text"],
            "row_summary_not_regulatory_text": a["atomic_requirement_paraphrase"],
            **{c: "" for c in REQ_CODE_COLUMNS},
        })
    write(BLANK / "requirement_coding.csv", sheet3, list(sheet3[0].keys()))

    reg_texts = []
    for p in sorted((ROOT / "regulations" / "text").glob("*.txt")):
        reg_texts += [f"=== C. MIPS verification regulation ({p.stem}) ===", p.read_text(encoding="utf-8").strip(), ""]
    prop = passages["PROP-P0018"]
    ref = ["REFERENCE TEXT FOR requirement_coding.csv. Verbatim; nothing added.",
           "Sections A and B (fact sheet and final rule) are in cms_text_to_code_against.txt.", "",
           f"=== B2. Proposed rule, Federal Register pp. {prop['page_number']}-{prop['page_number_end']} [PROP-P0018] ===", prop["verbatim_text"].rstrip(), ""] + reg_texts
    (BLANK / "requirement_reference_text.txt").write_text("\n".join(ref), encoding="utf-8", newline="\n")

    raw_dir = ROOT / "frameworks" / "raw"
    pdf_lines = []
    for fid, fam, short, ver, stem in FRAMEWORKS:
        pdf = sorted(raw_dir.glob(f"{fid}_*.pdf"))
        pdf_lines.append(f"    {fam:<13} {short}: frameworks/raw/{pdf[0].name if pdf else '(PDF missing; use frameworks/text/' + stem + '.txt)'}")
    pdf_list = "\n".join(pdf_lines)

    instructions = f"""CODING INSTRUCTIONS (for the researcher and for the independent second coder)

Nothing here is a test of you; disagreements between coders are information. Code from the definitions and the text only.
Do not open the data/ folder while coding, and do not discuss codes with the other coder until both are done.

Files (in recode/blank/):
  coverage_recode.csv            {len(sheet1)} controls. Code each 0, 1 or 2 from cms_text_to_code_against.txt.
  cms_text_to_code_against.txt   the CMS text to code against for sheets 1 and 3 (verbatim).
  framework_cell_recode.csv      {len(sheet2)} control/framework cells, searched in the framework PDFs in frameworks/raw/.
  requirement_coding.csv         {len(sheet3)} CMS requirement rows (sheet 3).
  requirement_reference_text.txt proposed-rule passage and the two MIPS verification regulations (for sheet 3).

Where to save (copy the blank file, keep the SAME file name, do not edit the blank/ copies):
  researcher:            recode/completed/
  independent coder:     recode/second_coder/
If you use Excel, save with File > Save As > CSV UTF-8 (Comma delimited), then close Excel.
Change only the coding columns. Do not edit recode_id or the other given columns.

Sheet 1 rule (the rule you confirmed on 2026-11-28):
  2 = every element of the control's definition is named in the CMS text. A requirement that policies must guide or
      incorporate the topic counts as naming it.
  1 = some elements, or only the general concept, are named.
  0 = nothing in the CMS text names it. (Absence means only 'not identified in this corpus'.)
  If two careful readers could differ, put 'yes' in ambiguous_yes_no and give the other defensible code.
  Use only the CMS text file. Do not use outside knowledge of the program.
  Code only text about IA_AHW_4 ("Clinician Use of Artificial Intelligence (AI) to Improve Patient Care"). The first
  final-rule passage in section B (FINAL-P0041) also describes five other new activities (IA_CC_20, IA_CC_21, IA_AHW_2,
  IA_AHW_3 and IA_AHW_5). Their wording about monitoring, root-cause analyses, corrective actions, training and
  regular reassessment does not apply to IA_AHW_4; use only the paragraph that begins "The fifth new activity, IA_AHW_4".
  The same caution applies to sheet 3.

Sheet 2 rule:
  1 = the source family (any listed document) recommends or requires the control for the organisation that deploys or uses
      AI in care (a strong recommendation; a passing mention, example or rationale-only mention is 0).
      Recommendations addressed only to AI developers are 0.
  0 = no such recommendation found in the listed documents.
  Give the quote and where you found it (PDF page number) for every 1. For a 0, write what you searched for.
  Search the framework PDFs in frameworks/raw/ (Ctrl+F; a phrase broken across a line or hyphen may not be found,
  so also try a shorter phrase). The documents_in_this_family column lists each document by name; ignore the
  .txt path shown there and open the PDF of the same document instead:
{pdf_list}

Sheet 3 rules (requirement_coding.csv). Each row is one CMS requirement; cms_text_verbatim is the sentence, and
this_row_is_about names the part of that sentence the row covers (several rows can share one sentence).
Code what the CMS text itself says. Do not add what a sensible organisation would do.
  Operational specificity: 1 if the text states the element for this row, otherwise 0.
    who_acts_1_0              who must do it (e.g. 'participating clinicians and organizations')
    action_1_0                what must be done (e.g. establish, maintain, guide, incorporate)
    object_1_0                what it is done to or about (e.g. policies and procedures, AI-enabled tools)
    criteria_or_method_1_0    how, or by what criteria (e.g. 'fairness ... as foundational criteria')
    timing_or_frequency_1_0   when or how often (e.g. annually, before deployment, continuous 90 days)
    threshold_or_measure_1_0  a level, number or measure that must be met
  evidence_level: the kind of evidence the text implies would show compliance with this row. One of:
    none     no evidence implied
    policy   a document exists (a policy or procedure)
    process  records that a process was carried out (e.g. evaluation or monitoring records)
    outcome  results or measures (e.g. performance results, error rates)
    trace    system logs or audit trails
  auditability_0_1_2_3: what an outside checker could verify from the text.
    0 not checkable          too vague to verify (e.g. 'responsible and transparent use')
    1 existence checkable    a policy, procedure or attestation exists, but the text does not say what it must contain
    2 content checkable      the text says what the policy or artifact must contain or address
    3 performance checkable  the text gives a measurable action, frequency, threshold, or documented result
  verification_mechanism_named: the mechanism THIS CMS text names for this row, one of none, attestation,
    documentation, audit, other. The general MIPS rules in requirement_reference_text.txt (attestation, certification,
    6-year retention, audit on request) apply to every activity; do not repeat them here unless this text names them.
  burden_type: what the row asks an organisation to produce or do, one of
    one-time    create something once (e.g. establish a policy)
    recurring   keep doing or updating something (e.g. maintain, monitor)
    none        the row is a criterion or quality of something else and asks for no separate artifact or process
  note: optional; give the words you relied on when the choice was hard.

When both coders are done run:  python src/score_recode.py
"""
    (BLANK / "INSTRUCTIONS.txt").write_text(instructions, encoding="utf-8", newline="\n")
    for d in ("completed", "second_coder"):
        (ROOT / "recode" / d).mkdir(parents=True, exist_ok=True)
    print(f"wrote {len(sheet1)} coverage rows, {len(sheet2)} framework-cell rows and {len(sheet3)} requirement rows to {BLANK}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
