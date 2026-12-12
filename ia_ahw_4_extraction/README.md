# IA_AHW_4 governance-coverage study: extraction and benchmark pipeline

Reproducible, Python-only preparation for coding how the CY 2027 MIPS improvement activity "Clinician Use of Artificial
Intelligence (AI) to Improve Patient Care" (IA_AHW_4) addresses AI governance. Two sides are built separately:

- **CMS side:** every passage in the proposed rule (CMS-1848-P) and final rule (CMS-1848-F) that may bear on the activity,
  plus the official activity description from the CMS QPP fact sheet, broken into atomic requirement rows.
- **Benchmark side:** governance controls derived only from eligible external AI governance frameworks, with a
  control-by-framework matrix. CMS text was not used to choose or name the controls, and the matrix has no CMS column.

Nothing here judges policy adequacy. All CMS coding is the researcher's manual coding; no AI-drafted codes are used. No LLM or API is called at run
time. Raw source files are never modified.

## Environment

Python 3.14 (tested; should work on 3.10+). Standard library only, except `pypdf` for the two PDF extraction steps
(`pip install -r requirements.txt`).

## Run

From the project folder `ia_ahw_4_extraction`:

```
python src/run_all.py                  # everything, in order
python src/run_all.py --skip-download  # same, without the framework download/hash check
```

Steps (each can also be run on its own, in this order):

| Order | Command | What it does | Script or hand-curated |
|---|---|---|---|
| 1 | `src/download_frameworks.py` | Checks/downloads framework files in `frameworks/raw` against pinned SHA-256 hashes | Script. `F07` (Duke JAMIA PDF) is a manual file; the script only checks its hash |
| 1b | `src/download_regulations.py` | Downloads 42 CFR 414.1390 (data validation and auditing) and 414.1360 (improvement-activity attestation) as in force on 2026-11-09 from eCFR, checks pinned hashes, writes `regulations/text/` (`--no-network` under `run_all.py --skip-download`) | Script |
| 2 | `src/extract_fact_sheet.py` | Extracts the IA_AHW_4 row (Appendix F, page 52) from the CMS QPP fact sheet PDF | Script |
| 3 | `src/extract_framework_text.py` | Converts the framework files to text in `frameworks/text` | Script |
| 4 | `src/build_screening_log.py` | Writes `data/framework_screening_log.csv` from `src/framework_screening_seed.py` | Seed hand-written; CSV is script output |
| 5 | `src/run_pipeline.py` | CMS-side passages, matching, atomic rows (steps 1-8 below) | Script, plus hand-curated `src/atomic_seed.py` |
| 6 | `src/framework_matrix.py` | Verifies every curated quote exists in the framework text; writes the extraction table and control matrix | Script, plus hand-curated `src/framework_seed.py` |
| 9 | `src/leave_one_out.py`, `src/extract_cms_burden.py`, `src/requirement_analysis.py` | Sensitivity analysis; CMS-stated burden (verbatim); requirement-level results and proposed-vs-final comparison. `requirement_analysis.py` also creates `recode/completed/change_coding.csv` for the researcher once, if it does not exist, and never overwrites it | Script |
| 10 | `src/make_evidence_set.py`, `src/build_manuscript.py` | Evidence set table and the manuscript draft; prints the placeholders still to fill | Script; evidence-set items and manuscript prose are AI-drafted for the author to revise |
| 8 | `src/make_results_table.py` | Joins the matrix and the coverage coding into the results table (no new judgment) | Script |
| 7 | `src/code_coverage.py` | Step 6 of the study: reads the researcher's manual coverage codes (`recode/completed/coverage_recode.csv`), checks them, writes `data/cms_coverage_coding.csv` and `outputs/coverage_summary.md` | Script; the codes are the researcher's manual coding |

Output is deterministic: rerunning on the same inputs gives byte-identical files (checked 2026-11-28, including from a
copy with `data`, `outputs` and `frameworks/text` deleted).

## Human coding and inter-rater agreement

Not part of `run_all.py` on purpose (a rebuild must never overwrite coders' work).

| Command | What it does |
|---|---|
| `python src/make_recode_sheets.py` | Writes blank sheets, reference texts and `INSTRUCTIONS.txt` to `recode/blank/` (deterministic; an unchanged existing file is left alone) |
| `python src/score_recode.py` | Compares the researcher (`recode/completed/`) with the independent second coder (`recode/second_coder/`); writes `recode/agreement_report.md` |

Sheets: (1) `coverage_recode.csv`, all 35 controls coded 0/1/2; (2) `framework_cell_recode.csv`, a stratified sample of 24
matrix cells; (3) `requirement_coding.csv`, 25 codable IA_AHW_4 requirement rows (fact sheet, final rule, proposed rule)
coded for operational specificity (6 elements), evidence level, auditability (0-3), verification mechanism and burden type.
Agreement is reported before resolution: `recode/pre_resolution/` holds frozen copies of the researcher's sheets as they were when the second coder's sheets arrived, with their `agreement_report.md` (the manuscript reads this file). Disagreements were then resolved in `recode/completed/` (logged in `outputs/decisions_log.md`). The researcher's codes are the primary coding. `code_coverage.py` (in `run_all.py`) reads the researcher's coverage sheet, so `recode/completed/coverage_recode.csv` is a required input. `recode/` is human input and output;
do not delete it when clearing `data` and `outputs`.

## Inputs

Place these in the folder that contains `ia_ahw_4_extraction` (default; `run_pipeline.py --input-dir DIR` overrides it):

| File | Used for |
|---|---|
| `Federal Register, Volume 91 Issue 135 (Thursday, July 16, 2026) proposed.html` (CMS_1848_P, 91 FR 43842-44557) | CMS passages |
| `Federal Register, Volume 91 Issue 215 (Monday, November 9, 2026) final.html` (CMS_1848_F, 91 FR 70992-72020) | CMS passages |
| `2027-qpp-final-rule-fact-sheet.pdf` (CMS QPP fact sheet, Appendix F) | Official IA_AHW_4 description |

The rule files are found by the `[CMS-1848-P]` / `[CMS-1848-F]` code in the document header, not by name, and their
SHA-256 is re-checked at the end of each run. Framework documents live in `frameworks/raw` (hash-pinned in
`src/download_frameworks.py`).

## Outputs

| Path | Content |
|---|---|
| `data/source_documents.csv` | Source files: type, size, SHA-256, encoding, lines, blocks, header metadata |
| `data/candidate_policy_passages.csv` | One row per candidate passage with verbatim text, provenance, context, heuristic type |
| `data/search_hits.csv` | Every keyword match (term, line, block, page); audit trail for the passage table |
| `data/proposed_final_candidates.csv` | Lexical proposed-to-final relationship candidates |
| `data/ia_ahw_4_official_description_fact_sheet.txt` | Unedited text of the fact-sheet page, with file hash |
| `data/atomic_requirements_draft.csv` | 50 atomic requirement rows (31 from the Federal Register passages, 19 from the fact sheet) |
| `data/framework_screening_log.csv` | Eligibility screening of 15 candidate frameworks |
| `data/framework_control_extraction.csv` | Evidence rows linking verbatim framework quotes to controls |
| `data/control_matrix.csv` | 35 controls by 3 independent source families (NIST, JC-CHAI+Duke, FUTURE-AI) |
| `data/cms_coverage_coding.csv` | The researcher's 0/1/2 coverage code for each of the 35 controls, with alternative code, ambiguity flag and note |
| `outputs/coverage_summary.md` | Counts of coverage codes overall and by consensus tier; ambiguous cases |
| `data/evidence_set.csv` / `outputs/evidence_set.md` | DRAFT AI Governance Evidence Set (from `src/evidence_set_seed.py`), checked by script to trace to consensus controls the CMS text left absent or partial |
| `manuscript/manuscript_draft.docx` | AMIA-format manuscript draft built from the data by `src/build_manuscript.py` (python-docx); rebuilt on every run, so copy it before editing. Export to PDF from Word |
| `data/cms_burden_statements.csv` / `outputs/cms_burden.md` | CMS-stated burden for the improvement activities category, quoted verbatim from the final rule with page numbers |
| `data/requirement_results.csv` / `outputs/requirement_results.md` | Requirement-level results from the researcher's sheet 3: specificity, evidence level, auditability, mechanism, burden, by source document |
| `data/proposed_final_comparison.csv` | Provision-by-provision comparison of the proposed preamble, final preamble, final rule response and fact sheet, with the researcher's codes |
| `data/leave_one_framework_out.csv` / `outputs/leave_one_framework_out.md` | Leave-one-framework-out sensitivity analysis of the coverage codes |
| `data/results_table.csv` / `outputs/results_table.md` | Report-ready table: external concordance (3 source families) beside the CMS code for each control, with limitations |
| `outputs/ia_ahw_4_candidate_passages.md` | Review report: full verbatim passages plus adjacent context |
| `outputs/qc_report.md` | Counts, zero-hit terms, extraction problems, uncertain boundaries |
| `outputs/pipeline.log` | Warnings and failures |
| `outputs/decisions_log.md` | **Hand-written** record of researcher decisions (not regenerated) |

CSV files are UTF-8 with BOM (so Excel opens them correctly); multi-line text cells keep their original line breaks.
Close any CSV open in Excel before rerunning; Excel locks the file and the write fails.

## What is and is not script output

Script output: passage identification, search hits, matching, quote verification, offsets, the matrix, all text
extraction. Hand-curated with AI help and then reviewed by the researcher (not derived by a script): the atomic row
paraphrases, row types and splits (`src/atomic_seed.py`);  the 35 controls and the quote-to-control mapping with strength
and actor labels (`src/framework_seed.py`); the framework screening judgments (`src/framework_screening_seed.py`);
`outputs/decisions_log.md`. Web-search evidence cited in the screening log cannot be re-run deterministically.
No second coder has reviewed any of this.

## CMS-side method (run_pipeline.py)

1. **Parse.** The Federal Register HTML is one hard-wrapped `<pre>` text. Paragraph blocks start at indented lines (and at
   enumerated headings); `[[Page N]]` lines give the Federal Register page; `[GRAPHIC] [TIFF OMITTED]` lines are image
   placeholders. Headings are detected by enumerators (I., A., 1., a., (1), (i)).
2. **Search.** Case-insensitive regex per block, terms defined in `src/config.py` (`TERMS`); `\s` also matches hard line wraps.
   - *Anchor terms* (a hit makes the block a candidate): `IA_AHW_4`, `IA AHW 4`, `IA-AHW-4`, `IA_AHW_XX` (the proposed
     rule's placeholder), the activity title, `artificial intelligence`, `AI` (excluding `AI/AN`), `AI-enabled` (also
     `AI--enabled`, the source's spelling), `AI enabled`, `machine learning`, `large language model`, `generative`, `agentic`,
     `predictive analytics/decision`, and the phrase `evaluation, deployment, and monitoring`.
   - *Context terms* (counted; the block becomes a candidate only within 3 blocks of an anchor block, never across a heading):
     `improvement activity/activities`, `evaluation`, `deployment`, `monitoring`, `attest*`, `documentation`,
     `retain/retention`, `audit`, `data validation`, `validat*/verif*`, `safeguard*`, `policies and procedures`,
     `responsible/transparent`.
   - *Generic improvement-activity rule:* any block mentioning `improvement activit*` together with
     attest/documentation/retain/retention/audit/validat*/verif*/substantiat*/burden. Deliberately broad (general attestation,
     documentation and burden language may govern IA_AHW_4 indirectly); it also pulls in Ambulatory Specialty Model and MSSP
     text (tier D).
3. **Cluster and expand.** Seed blocks closer than 3 blocks merge (never across a heading). Spans extend to complete comment /
   response / "After consideration of public comments" units, list lead-ins with their bullets, and fragments that begin
   mid-sentence. Overlaps are merged. Comment, response and finalization statements become separate passages. Non-role runs
   longer than 12 blocks are split (flagged).
4. **Label.** `passage_type_preliminary` comes from ordered regexes (`src/passages.py`, `classify`); the rule that fired is
   saved in `type_rule_fired`. Labels are retrieval heuristics, not analytic codes. `triage_aid_tier` (A to D) only orders review.
5. **Verbatim text.** Source text with only these changes: `<a>`/`<span>` tags removed, HTML entities decoded, `[[Page N]]`
   markers and blank lines omitted (pages kept as metadata). Raw-file line numbers are given for every passage.
6. **Proposed-to-final candidates.** Word-level `difflib` similarity on a normalized copy. Thresholds in `config.py`:
   >=0.98 substantially_same, >=0.70 modified, >=0.40 possible_match, else `omitted` (proposed) or `new_in_final` (final);
   near-equal best matches give `unclear`. One-to-one greedy assignment. Labels are lexical only.
7. **Atomic rows.** Entries in `src/atomic_seed.py` carry a verbatim span; the pipeline checks the span occurs in exactly one
   parent passage (Federal Register stage) or in the fact-sheet extract, copies parent text, page and section from the
   parent, and computes character offsets (in whitespace-normalized text) for the span and the anchor phrase that
   separates rows sharing one span. Paraphrases are labelled as non-regulatory text. Rows sharing a `parent_passage_id`
   are not independent observations. Row fields include `activity_id`, `row_type`, `codable` (yes / no / review) and
   `split_pending_codebook`.
8. **QC.** `outputs/qc_report.md`: counts, zero-hit terms, boundary flags, raw-file hash recheck.

## Benchmark method (framework_matrix.py)

- Eligibility: each framework is screened against five criteria (governance or lifecycle scope, healthcare or general
  applicability, operational recommendations, documented consensus/governmental/standards/peer-reviewed process, public
  access by the cutoff date 2026-11-09). See `data/framework_screening_log.csv` and `outputs/decisions_log.md`.
- Independent source families: NIST (RMF 1.0 + Playbook), JC-CHAI+Duke (merged by researcher decision), FUTURE-AI.
- Each evidence row has `strength` (strong / weak) and `actor` (deployer / shared / developer). The matrix value is 1 only
  for a strong row with actor deployer or shared; weak-only and developer-only cells are noted separately.
- Consensus tiers (set before CMS coding): strong consensus = all 3 families; supported = exactly 2 of 3; single-source = 1.

## Known limitations

- The Federal Register Appendix 2 activity table is image-only (`[GRAPHIC]`) in both rules, so the official description comes
  from the CMS QPP fact sheet. That is a CMS-authored summary, not the Federal Register table, and it was not compared
  word for word with it.
- The proposed rule never prints `IA_AHW_4` (it uses `IA_AHW_XX`). In the final rule the quoted policy wording also appears
  inside CMS's response to comments.
- Block, heading and boundary detection are heuristics on hard-wrapped text; unnumbered headings are not detected. Large
  comment/response units are kept whole.
- Keyword absence is not evidence of policy absence. Page numbers are Federal Register pages from `[[Page N]]` markers
  (the fact sheet uses its printed page, 52).
- NIST AI 600-1 and the 2021 WHO guidance are not extracted; the NIST Playbook is only partly used. Frameworks
  excluded or out of scope are listed in the screening log.
- Single-coder extraction (AI-assisted draft plus researcher review). Mitigation planned: a blind recode of a sample.
- The researcher's own draft domain list shares wording with the CMS description; the controls were nevertheless derived
  only from the frameworks, and every control has verified source quotes.
