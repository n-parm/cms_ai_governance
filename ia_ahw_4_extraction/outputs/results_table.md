# Results: external AI-governance consensus and CMS coverage of IA_AHW_4

One row per governance control. Source: `data/results_table.csv` (built from `data/control_matrix.csv` and `data/cms_coverage_coding.csv`).

## How to read this

- **External columns:** 1 = the source family recommends the control to the organisation that deploys AI (strong recommendation); 0 = not found. † = 0, but the family mentions it only weakly or only for AI developers.
- **Consensus tier:** strong = all 3 independent source families recommend it; supported = 2 of 3; single-source = 1 of 3. NIST (RMF + Playbook), JC-CHAI+Duke and FUTURE-AI are the 3 families.
- **CMS coverage:** 0 = not identified in the CMS text coded; 1 = partly named; 2 = every element named. The text coded is the final-rule IA_AHW_4 materials: the CMS QPP fact sheet activity description and the final-rule discussion.
- **Alt.:** the other defensible code the researcher recorded where the CMS wording is ambiguous.
- CMS codes were assigned manually by the researcher.

## Summary

- 35 controls. CMS coverage (primary codes): 25 absent, 9 partial, 1 explicit. If every ambiguous control took its alternative code: 23 absent, 11 partial, 1 explicit.

| External consensus tier | Controls | CMS absent (0) | CMS partial (1) | CMS explicit (2) |
|---|---|---|---|---|
| strong consensus (3 of 3) | 17 | 10 | 6 | 1 |
| supported (2 of 3) | 16 | 13 | 3 | 0 |
| single-source (1 of 3) | 2 | 2 | 0 | 0 |

## Concordance and CMS coverage by control

### Strong consensus (3 of 3)

| ID | Control | NIST | JC-CHAI+Duke | FUTURE-AI | CMS | Alt. |
|---|---|---|---|---|---|---|
| C19 | Post-deployment performance monitoring | 1 | 1 | 1 | 2 (Explicit) | 1 |
| C02 | Governance structure and policies | 1 | 1 | 1 | 1 (Partial) | - |
| C09 | Fairness and subgroup performance | 1 | 1 | 1 | 1 (Partial) | - |
| C10 | Clinical safety and effectiveness evaluation | 1 | 1 | 1 | 1 (Partial) | 0 |
| C11 | Human oversight and human-AI roles | 1 | 1 | 1 | 1 (Partial) | 0 |
| C12 | Transparency and documentation for users | 1 | 1 | 1 | 1 (Partial) | 0 |
| C21 | Incident detection and reporting | 1 | 1 | 1 | 1 (Partial) | 0 |
| C03 | Named accountability and roles | 1 | 1 | 1 | 0 (Absent) | - |
| C08 | Local clinical validation | 1 | 1 | 1 | 0 (Absent) | 1 |
| C15 | Data governance and quality control | 1 | 1 | 1 | 0 (Absent) | - |
| C16 | Privacy protection | 1 | 1 | 1 | 0 (Absent) | - |
| C17 | Security and resilience | 1 | 1 | 1 | 0 (Absent) | 1 |
| C24 | Periodic reassessment and review | 1 | 1 | 1 | 0 (Absent) | 1 |
| C25 | Change and update management | 1 | 1 | 1 | 0 (Absent) | - |
| C27 | Stakeholder engagement and feedback | 1 | 1 | 1 | 0 (Absent) | 1 |
| C28 | Legal and regulatory compliance | 1 | 1 | 1 | 0 (Absent) | - |
| C35 | Use-case justification (need and benefit vs alternatives) | 1 | 1 | 1 | 0 (Absent) | 1 |

### Supported (2 of 3)

| ID | Control | NIST | JC-CHAI+Duke | FUTURE-AI | CMS | Alt. |
|---|---|---|---|---|---|---|
| C07 | Pre-deployment evaluation | 1 | 1 | 0† | 1 (Partial) | - |
| C22 | Incident escalation and communication | 1 | 1 | 0† | 1 (Partial) | - |
| C23 | Corrective action and risk mitigation | 1 | 0† | 1 | 1 (Partial) | 2 |
| C01 | AI system inventory / registry | 1 | 1 | 0 | 0 (Absent) | - |
| C04 | Leadership / board reporting | 1 | 1 | 0 | 0 (Absent) | - |
| C05 | Intended use and context defined | 1 | 1 | 0† | 0 (Absent) | - |
| C06 | Risk identification and assessment | 1 | 1 | 0† | 0 (Absent) | 1 |
| C14 | User education and training | 1 | 1 | 0† | 0 (Absent) | - |
| C18 | Third-party / vendor management | 1 | 1 | 0 | 0 (Absent) | - |
| C20 | Data / model drift detection | 1 | 0† | 1 | 0 (Absent) | - |
| C26 | Suspension, override and decommissioning | 1 | 1 | 0† | 0 (Absent) | - |
| C29 | Usability and workflow evaluation | 0† | 1 | 1 | 0 (Absent) | - |
| C31 | Ethical and societal impact assessment | 1 | 0† | 1 | 0 (Absent) | - |
| C32 | Risk tolerance and go/no-go criteria | 1 | 1 | 0 | 0 (Absent) | - |
| C33 | Resourcing and sustainability | 1 | 1 | 0 | 0 (Absent) | - |
| C34 | Independent or staged review | 1 | 1 | 0 | 0 (Absent) | - |

### Single-source (1 of 3)

| ID | Control | NIST | JC-CHAI+Duke | FUTURE-AI | CMS | Alt. |
|---|---|---|---|---|---|---|
| C13 | Patient notification and communication | 0† | 1 | 0† | 0 (Absent) | - |
| C30 | Usage logging and traceability | 0 | 0 | 1 | 0 (Absent) | - |

## Limitations to state with these results

- Absence means only that a control was not identified in the CMS text coded. It does not show that organisations do not perform it, and it is not by itself a policy deficiency.
- IA_AHW_4 is a voluntary improvement activity: CMS states that creating it does not compel any clinician to participate.
- The official activity description comes from a CMS-authored fact sheet, because the Federal Register Appendix 2 table is image-only. It was not compared word for word with that table.
- CMS codes were assigned by one researcher; inter-rater agreement with an independent second coder is pending. The controls, framework evidence mapping, and strength and actor labels were drafted with AI assistance and reviewed by the researcher.
- Only three independent source families were eligible, so the consensus tiers rest on small numbers. The NIST Playbook was used in part and NIST AI 600-1 was not extracted.
- Consensus tier describes external agreement only. It was fixed before CMS coding and is not a weighting of importance.
