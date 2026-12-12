# Quality-control report

Deterministic output of `src/run_pipeline.py`.

## 1. Hit and passage counts

| Measure | Proposed (CMS_1848_P) | Final (CMS_1848_F) |
|---|---|---|
| Keyword matches, all terms (raw regex matches; one block can match many) | 1254 | 2577 |
| Anchor-term matches (AI / identifier / title / phrase) | 93 | 138 |
| Context-term matches (generic words; counted, candidacy gated by proximity) | 1161 | 2439 |
| Blocks containing >=1 anchor match | 41 | 64 |
| Additional blocks added by proximity (context term within window of anchor) | 10 | 22 |
| Additional blocks added by generic improvement-activity documentation rule | 17 | 28 |
| Total seed blocks | 68 | 114 |
| Unique candidate passages after clustering/merging/dedup | 26 | 85 |

## 2. Passages by preliminary type

| Type | Proposed | Final |
|---|---|---|
| CMS_response_to_comment | 0 | 26 |
| activity_language | 1 | 1 |
| burden_or_resources | 8 | 9 |
| evidence_or_documentation | 10 | 8 |
| final_requirement | 0 | 9 |
| implementation | 2 | 2 |
| other_potentially_relevant | 4 | 4 |
| proposed_requirement | 1 | 0 |
| public_comment_summary | 0 | 26 |

## 3. Passages by triage aid tier

| Tier | Proposed | Final |
|---|---|---|
| A_core_identifier_or_title | 1 | 4 |
| B_AI_with_improvement_activity | 1 | 1 |
| C_AI_other_context | 10 | 18 |
| D_generic_IA_or_context_only | 14 | 62 |

## 4. Draft atomic requirements: **50** (proposed 12, final 19), from 6 parent passages.

Atomic rows sharing a parent passage are not independent observations. All are provisional.

## 5. Proposed-to-final candidate relationships

| Label | Count |
|---|---|
| modified | 15 |
| new_in_final | 61 |
| omitted | 2 |
| possible_match | 2 |
| substantially_same | 7 |

## 6. Search terms and raw match counts

| Term | Role | In protocol list | Proposed matches | Final matches |
|---|---|---|---|---|
| IA_AHW_4 | anchor | yes | 0 | 4 |
| IA AHW 4 | anchor | yes | 0 | 0 |
| IA-AHW-4 (hyphen variant) | anchor | no | 0 | 0 |
| IA_AHW_XX (proposed-rule placeholder) | anchor | no | 8 | 0 |
| Clinician Use of Artificial Intelligence to Improve Patient Care | anchor | yes | 2 | 4 |
| Clinician Use of Artificial (loose title) | anchor | no | 2 | 4 |
| artificial intelligence | anchor | yes | 10 | 13 |
| AI (acronym, excluding AI/AN) | anchor | no | 54 | 89 |
| AI-enabled | anchor | yes | 9 | 12 |
| AI enabled | anchor | yes | 0 | 0 |
| machine learning | anchor | no | 0 | 0 |
| large language model | anchor | no | 3 | 3 |
| generative | anchor | no | 2 | 4 |
| agentic | anchor | no | 1 | 2 |
| predictive analytics / predictive decision-support | anchor | no | 2 | 2 |
| evaluation, deployment, and monitoring (phrase) | anchor | yes | 0 | 1 |
| improvement activity | context | yes | 26 | 29 |
| improvement activities | context | yes | 146 | 171 |
| evaluation | context | yes | 207 | 371 |
| deployment | context | yes | 6 | 17 |
| monitoring | context | yes | 118 | 323 |
| attest* | context | no | 288 | 545 |
| documentation / documented | context | no | 139 | 339 |
| retain / retention | context | no | 39 | 124 |
| audit | context | no | 39 | 90 |
| data validation | context | no | 9 | 20 |
| validat* / verif* | context | no | 62 | 175 |
| safeguard* | context | no | 23 | 81 |
| policies and procedures | context | no | 1 | 2 |
| responsible / transparent | context | no | 58 | 152 |
| GENERIC_IA_DOC_RULE (improvement activit* + attest/document/retain/audit/validat/verif/substantiat/burden) | generic_ia (block-level) | no | 17 | 30 |

### Terms with zero results

- `IA_AHW_4`: no matches in proposed
- `IA AHW 4`: no matches in proposed and final
- `IA-AHW-4 (hyphen variant)`: no matches in proposed and final
- `IA_AHW_XX (proposed-rule placeholder)`: no matches in final
- `AI enabled`: no matches in proposed and final
- `machine learning`: no matches in proposed and final
- `evaluation, deployment, and monitoring (phrase)`: no matches in proposed

Absence of a keyword is not evidence that a governance concept is absent from the policy.

## 7. Identifier / title occurrence

- CMS_1848_P (Federal Register, Volume 91 Issue 135 (Thursday, July 16, 2026) proposed.html): IA_AHW_4 (exact): 0; IA AHW 4: 0; IA_AHW_XX placeholder: 8; full activity title: 2; phrase 'evaluation, deployment, and monitoring': 0; quoted wording 'Establish and maintain organizational policies': 0
- CMS_1848_F (Federal Register, Volume 91 Issue 215 (Monday, November 9, 2026) final.html): IA_AHW_4 (exact): 4; IA AHW 4: 0; IA_AHW_XX placeholder: 0; full activity title: 4; phrase 'evaluation, deployment, and monitoring': 1; quoted wording 'Establish and maintain organizational policies': 1
- Interpretation aid: if the exact identifier count is 0 in the proposed rule but the title count is >0, the activity is described under a placeholder identifier (IA_AHW_XX) there; the identifier IA_AHW_4 is not assigned until the final rule. The activity description table referenced as Table F-B1 (Appendix 2) is not present as text in either file (see section 8).

## 8. Text-extraction problems and text-loss evidence

- CMS_1848_P: 440 '[GRAPHIC] [TIFF OMITTED]' placeholders = image-only content (tables/figures) absent from text.
- CMS_1848_P: 'Appendix 1: MIPS Quality Measures' (p. 44304, line 45319) is followed by 172 graphic placeholder(s) and 2 text block(s) before the next appendix/end.
- CMS_1848_P: 'Appendix 2--Improvement Activities' (p. 44458, line 46304) is followed by 100 graphic placeholder(s) and 2 text block(s) before the next appendix/end.
- CMS_1848_P: run of 19 consecutive [GRAPHIC] placeholders, pp. 43913-43929, raw lines 7497-7597; preceding text: 'We are therefore seeking comment on whether we should effectuate  payment for these re'. Content of these pages (tables/figures/appendices; exact nature not determinable from the text) is NOT in the extracted text.
- CMS_1848_P: run of 172 consecutive [GRAPHIC] placeholders, pp. 44305-44458, raw lines 45348-46302; preceding text: 'Note:  In section IV.A.4.d.(1)(c)(i) of this proposed rule, we  are proposing to imple'. Content of these pages (tables/figures/appendices; exact nature not determinable from the text) is NOT in the extracted text.
- CMS_1848_P: run of 100 consecutive [GRAPHIC] placeholders, pp. 44459-44557, raw lines 46316-46906; preceding text: 'In this proposed rule, for the CY 2027 performance period/2029 MIPS  payment year and'. Content of these pages (tables/figures/appendices; exact nature not determinable from the text) is NOT in the extracted text.
- CMS_1848_P: text references Table F-B1, Table F-B2, Table F-B3 (Appendix 2 activity tables); table bodies are not present as text.
- CMS_1848_P: no non-ASCII characters; typographic characters were transliterated by the publisher (e.g. ``quotes'', '--' for dashes, '\71\' footnote markers). Phrases like 'AI--enabled' therefore contain a double hyphen in the source.
- CMS_1848_P: page markers are contiguous (43841-44557); no pages missing from the text.
- CMS_1848_P: Cloudflare e-mail obfuscation anchors were stripped (no effect on candidate passages). Pseudo-tags such as <bullet> and <SUP> were retained in text.
- CMS_1848_P: 0 candidate passage(s) lie within 2 blocks of a [GRAPHIC] placeholder: 
- CMS_1848_F: 499 '[GRAPHIC] [TIFF OMITTED]' placeholders = image-only content (tables/figures) absent from text.
- CMS_1848_F: no 'Appendix N--' heading found in the text; appendices (incl. Appendix 2 improvement-activity tables) appear not to be part of this text version.
- CMS_1848_F: run of 30 consecutive [GRAPHIC] placeholders, pp. 71133-71158, raw lines 15134-15292; preceding text: 'Response: We thank commenters for their input on this potential  HCPCS G-code for phys'. Content of these pages (tables/figures/appendices; exact nature not determinable from the text) is NOT in the extracted text.
- CMS_1848_F: run of 322 consecutive [GRAPHIC] placeholders, pp. 71714-72020, raw lines 74282-76148; preceding text: '(3) Any remuneration exchanged under a collaborative care  arrangement must be solely'. Content of these pages (tables/figures/appendices; exact nature not determinable from the text) is NOT in the extracted text.
- CMS_1848_F: text references Table F-B1, Table F-B2 (Appendix 2 activity tables); table bodies are not present as text.
- CMS_1848_F: no non-ASCII characters; typographic characters were transliterated by the publisher (e.g. ``quotes'', '--' for dashes, '\71\' footnote markers). Phrases like 'AI--enabled' therefore contain a double hyphen in the source.
- CMS_1848_F: page markers are contiguous (70991-72020); no pages missing from the text.
- CMS_1848_F: Cloudflare e-mail obfuscation anchors were stripped (no effect on candidate passages). Pseudo-tags such as <bullet> and <SUP> were retained in text.
- CMS_1848_F: 0 candidate passage(s) lie within 2 blocks of a [GRAPHIC] placeholder: 
- Heading detection (section_heading/subsection_heading) is regex-based on enumerators (I., A., 1., a., (1), (i)); unnumbered headings are not detected, so heading fields may be stale or blank. Verify against the page.
- Passage boundaries are derived from indentation-based paragraph detection; a paragraph whose first line is not indented, or a heading that follows a line not ending in punctuation, may be merged with its neighbor.

## 9. Passages with uncertain boundaries

Total flagged: 8

- PROP-P0002: BOUNDARY: does not end with terminal punctuation
- PROP-P0003: BOUNDARY: does not end with terminal punctuation
- PROP-P0006: BOUNDARY: passage split because it exceeded max blocks; continues in adjacent passage
- PROP-P0008: BOUNDARY: does not end with terminal punctuation
- FINAL-P0007: BOUNDARY: does not end with terminal punctuation
- FINAL-P0008: BOUNDARY: does not end with terminal punctuation
- FINAL-P0011: BOUNDARY: passage split because it exceeded max blocks; continues in adjacent passage
- FINAL-P0015: BOUNDARY: does not end with terminal punctuation

## 10. Pipeline warnings

- none
