"""Curated DRAFT atomic-requirement seeds.

PROVENANCE: hand-drafted with AI-assistant help after reading the extracted passages. The
pipeline does not generate these by machine. Every entry carries a verbatim `span` that
must occur in exactly one candidate passage of the stated stage (checked at run time);
the paraphrase is NOT regulatory text and every row is provisional / unreviewed.

Operational definition used: an atomic governance requirement is the smallest regulatory
statement establishing a distinct action, process, expectation, characteristic, or
documentation obligation related to AI governance.

Per-row fields added in the 2026-11-27 revision (agreed with the researcher; see outputs/decisions_log.md):
  * activity_id / activity_label_in_source: which improvement activity the row belongs to
    (IA_AHW_4 vs IA_PSPA_16). The proposed rule prints IA_AHW_XX.
  * row_type: requirement | alternative_pathway | example | context | explanatory_statement.
  * codable: yes | no | review. Only 'yes' rows are candidates for codebook mapping; 'review'
    rows need a researcher decision first.
  * anchor: the phrase inside `span` that this row relies on. Rows that share a span are told
    apart by the anchor (offsets are computed in atomic.py).
  * split_pending_codebook: a compound the researcher may split after the step 4 codebook exists
    (deliberately not decided now so draft rows cannot shape the codebook).
  * also_appears_at: other places in the passage where the same expectation is stated.

Segmentation conventions:
  * Evaluation / deployment / monitoring are split only where the source lists them as
    separate objects of a policy or oversight statement.
  * Qualifiers that do not carry independent governance meaning (e.g. "responsible and
    transparent", "establish and maintain") are NOT split now; they are flagged
    split_pending_codebook.
  * Illustrative examples ("Examples may include ...") are not requirements: row_type example, codable no.
  * Rows from IA_PSPA_16 (a different, existing improvement activity) are included because
    they contain AI-oversight language; they carry activity_id IA_PSPA_16 and are NOT IA_AHW_4.
  * Public-comment summaries are deliberately not segmented here (no stakeholder-comment
    coding at this stage).

Row ids are assigned in list order per stage. New rows from the 2026-11-27 revision are appended
at the END of SEEDS so existing ids (ATOM-PROP-0001..0010, ATOM-FINAL-0001..0016) are unchanged.
"""

_ACT_SPAN_1 = "implement and participate in organizational initiatives that improve patient care through the responsible and transparent use of artificial intelligence (AI) in clinical and operational workflows"
_EXAMPLE_SPAN = "assist with documentation (e.g., AI-generated notes with clinician review)"
_DEVREFINE_SPAN = "participate in developing and refining AI-enabled resources, such as predictive analytics, clinical decision support, and risk-stratification models"
_PSPA_OVERSIGHT = "strengthen oversight requirements, including monitoring, root cause analysis, and mitigation of AI-related risks"
_PSPA_RCA_MIT = "root cause analysis, and mitigation of AI-related risks"
_PSPA_SAFE = "implementing safeguards for safe use, ongoing monitoring, and evaluation of tool performance and patient safety"
_PSPA_USE = "use interoperable, AI-enabled clinical decision support tools to guide care-team workflows and support evidence-based, patient-centered care"

_PSPA_NOTE = "IA_PSPA_16 (existing activity, modified), NOT IA_AHW_4; included only because it contains AI-oversight wording."


def _activity_rows(stage: str, establish_span: str) -> list[dict]:
    """IA_AHW_4 description rows. Proposed and final wording differ only by modal verb in this sentence."""
    label = "IA_AHW_XX" if stage == "proposed" else "IA_AHW_4"
    rows = [
        {
            "stage": stage,
            "span": _ACT_SPAN_1,
            "anchor": "implement and participate",
            "row_type": "requirement",
            "codable": "yes",
            "split_pending_codebook": True,
            "paraphrase": "MIPS-eligible clinicians implement and participate in organizational initiatives that improve patient care through responsible and transparent use of AI in clinical and operational workflows.",
            "rationale": "Single expectation: participation in organizational AI initiatives. 'Responsible and transparent' are undefined qualifiers of the use and were not split from the initiative.",
            "ambiguous": True,
            "notes": "'responsible' and 'transparent' could be coded as separate characteristics (e.g. transparency, accountability) if the final codebook has matching controls; neither is defined in the passage. Decide after step 4.",
        },
        {
            "stage": stage,
            "span": establish_span,
            "anchor": "evaluating",
            "row_type": "requirement",
            "codable": "yes",
            "paraphrase": "Clinicians establish policies for evaluating AI tools (one pathway in an either/or).",
            "rationale": "Evaluation and monitoring are separate objects of the policy-establishment statement; each is a conceptually distinct governance expectation, so drafted as two rows sharing one span.",
            "ambiguous": True,
            "notes": "Linked by 'or' to the develop-and-refine pathway: the source presents policy establishment as ALTERNATIVE to participation in developing/refining AI-enabled resources, so it may not be mandatory on its own. Decide how optional pathways are treated before coverage coding.",
        },
        {
            "stage": stage,
            "span": establish_span,
            "anchor": "monitoring",
            "row_type": "requirement",
            "codable": "yes",
            "paraphrase": "Clinicians establish policies for monitoring AI tools (one pathway in an either/or).",
            "rationale": "See previous row: monitoring is a distinct governance expectation from evaluation.",
            "ambiguous": True,
            "notes": "Same either/or structure as the evaluation row; not independent of it.",
        },
        {
            "stage": stage,
            "span": _DEVREFINE_SPAN,
            "anchor": "participate in developing and refining",
            "row_type": "alternative_pathway",
            "codable": "no",
            "paraphrase": "Alternatively to establishing policies, clinicians participate in developing and refining AI-enabled resources (examples named: predictive analytics, clinical decision support, risk-stratification models).",
            "rationale": "Distinct action (development/refinement participation) offered as the alternative branch of the 'or'. Example list is not split.",
            "ambiguous": True,
            "notes": "No governance content (validation, oversight) is specified for this branch in the passage; kept for provenance, not codable.",
        },
        {
            "stage": stage,
            "span": _EXAMPLE_SPAN,
            "anchor": "AI-generated notes with clinician review",
            "row_type": "example",
            "codable": "no",
            "also_appears_at": "same sentence: 'generate draft responses to patient questions for clinician review' (second example, no separate row)",
            "paraphrase": "Illustrative example: AI-generated notes with clinician review; (same sentence also gives 'generate draft responses to patient questions for clinician review').",
            "rationale": "Examples introduced by 'may include' are not requirements; one non-codable context row records both examples.",
            "ambiguous": True,
            "notes": "NOT a requirement. The sentence has two examples that mention clinician review; both are recorded in this one row.",
        },
    ]
    for r in rows:
        r["activity_id"] = "IA_AHW_4"
        r["activity_label_in_source"] = label
    return rows


def _pspa_rows(stage: str) -> list[dict]:
    rows = [
        {
            "stage": stage,
            "span": _PSPA_USE,
            "anchor": "use interoperable, AI-enabled clinical decision support tools",
            "row_type": "context",
            "codable": "no",
            "paraphrase": "MIPS-eligible clinicians use interoperable, AI-enabled clinical decision support tools to guide care-team workflows and support evidence-based, patient-centered care.",
            "rationale": "Scope/activity-definition statement for the modified activity; the activity's purpose, not a governance control.",
            "ambiguous": True,
            "notes": _PSPA_NOTE,
        },
        {
            # Revised: now root cause analysis only; mitigation is a separate row appended at the end.
            "stage": stage,
            "span": _PSPA_RCA_MIT,
            "anchor": "root cause analysis",
            "row_type": "requirement",
            "codable": "yes",
            "paraphrase": "Oversight includes root cause analysis of AI-related risks.",
            "rationale": "Root-cause analysis (analysing what went wrong) is a distinct process from mitigation, so the two are separate rows sharing one span.",
            "ambiguous": True,
            "notes": _PSPA_NOTE + " Mitigation is the next row on the same span (appended at the end of the list).",
        },
        {
            "stage": stage,
            "span": _PSPA_SAFE,
            "anchor": "implementing safeguards for safe use",
            "row_type": "requirement",
            "codable": "yes",
            "paraphrase": "Clinicians implement safeguards for safe use of the AI-enabled tool.",
            "rationale": "Distinct expectation (safeguards). Span widened to the full clause so the three rows from this clause share one span and are separated by anchor.",
            "ambiguous": True,
            "notes": _PSPA_NOTE + " 'Safeguards' not defined.",
        },
        {
            "stage": stage,
            "span": _PSPA_SAFE,
            "anchor": "ongoing monitoring",
            "row_type": "requirement",
            "codable": "yes",
            "also_appears_at": "same activity, earlier sentence: 'strengthen oversight requirements, including monitoring, ...'",
            "paraphrase": "Ongoing monitoring (of tool performance and patient safety) accompanies use of the tool.",
            "rationale": "Distinct expectation (monitoring), separate from evaluation.",
            "ambiguous": True,
            "notes": _PSPA_NOTE + " The phrase 'ongoing monitoring' also appears in a different modified activity (IA_BMH_4) in the same passage; the anchor used here is in the IA_PSPA_16 sentence. 'Monitoring' is also named in the 'oversight requirements' list of the same activity (recorded in also_appears_at, not as a second row).",
        },
        {
            "stage": stage,
            "span": _PSPA_SAFE,
            "anchor": "evaluation of tool performance and patient safety",
            "row_type": "requirement",
            "codable": "yes",
            "paraphrase": "Evaluation of the tool's performance and of patient safety.",
            "rationale": "Distinct expectation (evaluation). 'Performance' and 'patient safety' are two evaluation objects but were not split.",
            "ambiguous": True,
            "notes": _PSPA_NOTE,
        },
    ]
    for r in rows:
        r["activity_id"] = "IA_PSPA_16"
        r["activity_label_in_source"] = "IA_PSPA_16"
    return rows


def _pspa_extra_rows(stage: str) -> list[dict]:
    """Rows added in the 2026-11-27 revision (appended so earlier ids do not change)."""
    rows = [
        {
            "stage": stage,
            "span": _PSPA_RCA_MIT,
            "anchor": "mitigation of AI-related risks",
            "row_type": "requirement",
            "codable": "yes",
            "paraphrase": "Oversight includes mitigation of AI-related risks.",
            "rationale": "Mitigation (acting on identified risk) is a distinct process from root-cause analysis; split from the earlier combined row.",
            "ambiguous": True,
            "notes": _PSPA_NOTE,
        },
        {
            "stage": stage,
            "span": _PSPA_OVERSIGHT,
            "anchor": "strengthen oversight requirements",
            "row_type": "context",
            "codable": "no",
            "paraphrase": "CMS describes the modification as strengthening oversight requirements for AI-enabled decision support.",
            "rationale": "Umbrella statement whose listed items (monitoring, root cause analysis, mitigation) are the codable rows; kept as context so 'oversight' itself is recorded.",
            "ambiguous": True,
            "notes": _PSPA_NOTE + " 'Oversight' is undefined; the sentence lists monitoring, root cause analysis, and mitigation of AI-related risks.",
        },
    ]
    for r in rows:
        r["activity_id"] = "IA_PSPA_16"
        r["activity_label_in_source"] = "IA_PSPA_16"
    return rows


SEEDS: list[dict] = []
SEEDS += _activity_rows("proposed", "Clinicians would establish policies for evaluating and monitoring AI tools")
SEEDS += _pspa_rows("proposed")
SEEDS += _activity_rows("final", "Clinicians will establish policies for evaluating and monitoring AI tools")
SEEDS += _pspa_rows("final")

# --- Final-rule CMS response that quotes the activity requirement and states CMS's expectations ---
_F = "final"
_EVAL_DEPLOY_MON = "that guide the evaluation, deployment, and monitoring of AI--enabled tools"  # '--' is in the source text
_ATTEST_SPAN = "allowing clinicians to attest to policies that include appropriate safeguards"
SEEDS += [
    {
        "stage": _F,
        "activity_id": "IA_AHW_4",
        "activity_label_in_source": "IA_AHW_4",
        "span": "Establish and maintain organizational policies and procedures for AI use in healthcare settings",
        "anchor": "Establish and maintain",
        "row_type": "requirement",
        "codable": "yes",
        "split_pending_codebook": True,
        "paraphrase": "Establish and maintain organizational policies and procedures for AI use in healthcare settings (the span does not name who does this).",
        "rationale": "Documentation/process obligation (policies and procedures). 'Establish and maintain' is a doublet; 'maintain' may be a distinct control (e.g. change management, periodic reassessment) and the split is deferred until the codebook exists.",
        "ambiguous": False,
        "notes": "CMS quotes this as the activity's requirement in its response; the Appendix 2 table that would carry the full activity description is not in the text (see QC report). Content of the policies is not specified. The earlier draft said 'participating clinicians and organizations', which is not in the span and was removed.",
    },
    {
        "stage": _F,
        "activity_id": "IA_AHW_4",
        "activity_label_in_source": "IA_AHW_4",
        "span": _EVAL_DEPLOY_MON,
        "anchor": "evaluation",
        "row_type": "requirement",
        "codable": "yes",
        "paraphrase": "The policies and procedures guide the evaluation of AI-enabled tools.",
        "rationale": "Evaluation, deployment, and monitoring are listed as separate objects of the policy; drafted as three rows sharing one span, separated by anchor.",
        "ambiguous": False,
        "notes": "What 'evaluation' entails (e.g., validation, bias testing) is not defined in the passage. Source text has a double hyphen ('AI--enabled'), kept verbatim.",
    },
    {
        "stage": _F,
        "activity_id": "IA_AHW_4",
        "activity_label_in_source": "IA_AHW_4",
        "span": _EVAL_DEPLOY_MON,
        "anchor": "deployment",
        "row_type": "requirement",
        "codable": "yes",
        "paraphrase": "The policies and procedures guide the deployment of AI-enabled tools.",
        "rationale": "See previous row; deployment is a conceptually distinct governance expectation.",
        "ambiguous": False,
        "notes": "Meaning of 'deployment' not defined.",
    },
    {
        "stage": _F,
        "activity_id": "IA_AHW_4",
        "activity_label_in_source": "IA_AHW_4",
        "span": _EVAL_DEPLOY_MON,
        "anchor": "monitoring",
        "row_type": "requirement",
        "codable": "yes",
        "paraphrase": "The policies and procedures guide the monitoring of AI-enabled tools.",
        "rationale": "See previous row; monitoring is a distinct governance expectation.",
        "ambiguous": False,
        "notes": "Meaning/frequency of 'monitoring' not defined.",
    },
    {
        "stage": _F,
        "activity_id": "IA_AHW_4",
        "activity_label_in_source": "IA_AHW_4",
        "span": _ATTEST_SPAN,
        "anchor": "attest to policies",
        "row_type": "explanatory_statement",
        "codable": "review",
        "paraphrase": "Clinicians attest to having policies (attestation obligation).",
        "rationale": "Documentation obligation (attestation). Split from the 'appropriate safeguards' qualifier, which is a separate row appended at the end.",
        "ambiguous": True,
        "notes": "Wording is CMS's explanation ('this activity will enable us to encourage its responsible use, while allowing clinicians to attest ...'), not the quoted activity text; whether attestation is a formal activity requirement is for the reviewer.",
    },
    {
        "stage": _F,
        "activity_id": "IA_AHW_4",
        "activity_label_in_source": "IA_AHW_4",
        "span": "the creation of a new improvement activity does not compel MIPS-eligible clinicians to participate in any particular improvement activity",
        "anchor": "does not compel",
        "row_type": "context",
        "codable": "no",
        "paraphrase": "Participation in this (or any particular) improvement activity is not compulsory for MIPS-eligible clinicians.",
        "rationale": "Program-scope statement, not a governance requirement; kept for provenance because it conditions whether the other expectations apply.",
        "ambiguous": True,
        "notes": "Not codable. Relevant when interpreting coverage (the activity is voluntary).",
    },
]

# --- Rows added in the 2026-11-27 revision (appended so existing ids are stable) ---
SEEDS += _pspa_extra_rows("proposed")
SEEDS += _pspa_extra_rows("final")
SEEDS += [
    {
        "stage": _F,
        "activity_id": "IA_AHW_4",
        "activity_label_in_source": "IA_AHW_4",
        "span": _ATTEST_SPAN,
        "anchor": "appropriate safeguards",
        "row_type": "explanatory_statement",
        "codable": "review",
        "paraphrase": "The attested policies include appropriate safeguards.",
        "rationale": "'Appropriate safeguards' is a possible distinct control from the attestation itself; split from the attestation row.",
        "ambiguous": True,
        "notes": "'Appropriate' and 'safeguards' are undefined. Same explanatory-statement caveat as the attestation row.",
    },
]


# --- CMS QPP fact sheet (final rule), Appendix F, IA_AHW_4 row (added 2026-11-27) ---
# stage 'fact_sheet' => parent text is data/ia_ahw_4_official_description_fact_sheet.txt (see atomic.py).
# Spans avoid bullet glyphs and non-breaking hyphens. Line-wrap hyphen breaks ('AI-' newline 'enabled')
# are rejoined for matching only.
_FS = "fact_sheet"
_FS_ACT = "MIPS-eligible clinicians implement and participate in structured organizational initiatives that improve patient care through the responsible and transparent use of artificial intelligence (AI) in clinical and operational workflows"
_FS_PURPOSE = "This activity supports the safe adoption of AI-enabled technologies while encouraging the development, evaluation, and refinement of AI resources designed to improve patient outcomes, care-team efficiency, and population health management"
_FS_POL = "Establish and maintain organizational policies and procedures for AI use in healthcare settings that guide the evaluation, deployment, and monitoring of AI-enabled tools"
_FS_CHAR = "These policies incorporate key AI model characteristics including fairness, appropriateness, validity, and effectiveness as foundational criteria for assessing model performance, identifying event patterns, and determining appropriate risk mitigation and escalation actions"
_FS_INNOV = "Engage in or support innovative initiatives that encourage the creation, piloting, and/or enhancement of"
_FS_EX = "using AI tools to summarize medical literature for clinical decision making, support documentation (e.g., generate notes with AI for clinician review), and/or support population health management by identifying care gaps, determining patient eligibility for clinical trials, or generating draft responses to patient questions for clinician review"
_FS_RAT0 = "deliberate, responsible, and transparent implementation practices that ensure AI tools are safe, fair, reliable, and aligned with evidence-based care"
_FS_RAT1 = "This improvement activity encourages MIPS-eligible clinicians to adopt AI in a structured, governance driven manner that promotes innovation while safeguarding patient wellbeing"
_FS_RAT2 = "Establishing organizational policies and procedures for AI use provides an essential foundation for ensuring that deployed tools are evaluated using key model characteristics (fairness, appropriateness, validity, and effectiveness)"
_FS_BASE = {"stage": _FS, "activity_id": "IA_AHW_4", "activity_label_in_source": "Clinician Use of Artificial Intelligence (AI) to Improve Patient Care"}
_CHAR_NOTE = "CMS names this as a 'key AI model characteristic' that the policies incorporate as a foundational criterion for assessing model performance; no definition is given. Not independent of the sibling characteristic rows."


def _fs(span, anchor, row_type, codable, paraphrase, rationale, notes, ambiguous=True, **extra):
    d = dict(_FS_BASE, span=span, anchor=anchor, row_type=row_type, codable=codable, paraphrase=paraphrase,
             rationale=rationale, notes=notes, ambiguous=ambiguous)
    d.update(extra)
    return d


SEEDS += [
    _fs(_FS_ACT, "implement and participate", "requirement", "yes",
        "MIPS-eligible clinicians implement and participate in structured organizational initiatives that improve patient care through responsible and transparent use of AI in clinical and operational workflows.",
        "Activity-level expectation. Compound (implement and participate; responsible and transparent); split deferred until the codebook exists.",
        "Compared with the proposed-rule preamble, the fact-sheet text adds 'structured' before 'organizational initiatives'.", split_pending_codebook=True),
    _fs(_FS_PURPOSE, "safe adoption", "context", "no",
        "The activity supports safe adoption of AI-enabled technologies and encourages development, evaluation and refinement of AI resources.",
        "Purpose statement, not a stated control.", "Not codable. Mentions 'evaluation' of AI resources in the sense of developing them, not a governance requirement."),
    _fs(_FS_POL, "Establish and maintain", "requirement", "yes",
        "Participating clinicians and organizations must establish and maintain organizational policies and procedures for AI use in healthcare settings.",
        "Documentation/process obligation. 'Establish and maintain' is a doublet; the split is deferred until the codebook exists.",
        "Introduced by 'As part of this activity, participating clinicians and organizations must'. In the fact sheet this item and the initiatives item below are joined by 'and'. The final-rule preamble (FINAL-P0041) still describes policy establishment as an alternative ('or participate in developing and refining AI-enabled resources'), as the proposed rule did, and FINAL-P0047 finalizes the activity 'as proposed'. The CMS documents therefore differ on whether establishing policies is mandatory on its own.",
        ambiguous=False, split_pending_codebook=True),
    _fs(_FS_POL, "evaluation", "requirement", "yes", "The policies and procedures guide the evaluation of AI-enabled tools.",
        "Evaluation, deployment and monitoring are listed as separate objects of the policy.", "What 'evaluation' entails is not defined here (see the characteristics rows below).", ambiguous=False),
    _fs(_FS_POL, "deployment", "requirement", "yes", "The policies and procedures guide the deployment of AI-enabled tools.",
        "See previous row.", "Meaning of 'deployment' not defined.", ambiguous=False),
    _fs(_FS_POL, "monitoring", "requirement", "yes", "The policies and procedures guide the monitoring of AI-enabled tools.",
        "See previous row.", "Meaning and frequency of 'monitoring' not defined.", ambiguous=False),
    _fs(_FS_CHAR, "fairness", "requirement", "yes", "The policies incorporate fairness as a foundational criterion for assessing model performance.",
        "Each named characteristic is a distinct assessment criterion.", _CHAR_NOTE),
    _fs(_FS_CHAR, "appropriateness", "requirement", "yes", "The policies incorporate appropriateness as a foundational criterion for assessing model performance.",
        "Each named characteristic is a distinct assessment criterion.", _CHAR_NOTE + " 'Appropriateness' has several possible meanings."),
    _fs(_FS_CHAR, "validity", "requirement", "yes", "The policies incorporate validity as a foundational criterion for assessing model performance.",
        "Each named characteristic is a distinct assessment criterion.", _CHAR_NOTE + " Stage of validity (pre-deployment, local, ongoing) is not stated."),
    _fs(_FS_CHAR, "effectiveness", "requirement", "yes", "The policies incorporate effectiveness as a foundational criterion for assessing model performance.",
        "Each named characteristic is a distinct assessment criterion.", _CHAR_NOTE),
    _fs(_FS_CHAR, "assessing model performance", "requirement", "yes", "The policies provide criteria for assessing model performance.",
        "Performance assessment is the stated purpose of the characteristics; recorded as its own expectation.", "Whether this means pre-deployment, local, or ongoing assessment is not stated."),
    _fs(_FS_CHAR, "identifying event patterns", "requirement", "yes", "The policies provide for identifying event patterns.",
        "Distinct process (pattern identification across events).", "'Event' is undefined (adverse events? incidents? model events?)."),
    _fs(_FS_CHAR, "risk mitigation", "requirement", "yes", "The policies provide for determining appropriate risk mitigation actions.",
        "Mitigation and escalation are distinct responses and were split.", "'Appropriate' is undefined."),
    _fs(_FS_CHAR, "escalation", "requirement", "yes", "The policies provide for determining appropriate escalation actions.",
        "See previous row.", "Escalation path and recipients are not stated."),
    _fs(_FS_INNOV, "Engage in or support", "innovation_requirement", "no",
        "Participating clinicians and organizations engage in or support initiatives that create, pilot and/or enhance AI-enabled tools, workflows and/or resources.",
        "A required action in the final text but not a governance control; kept for provenance.", "Not codable. Joined to the policies item by 'and' in the fact sheet; the final-rule preamble (FINAL-P0041) keeps the 'or' wording of the proposed rule (see the note on the policies row)."),
    _fs(_FS_EX, "summarize medical literature", "example", "no",
        "Examples of AI uses: literature summaries, documentation support, care-gap identification, trial eligibility, draft replies to patient questions for clinician review.",
        "Examples are not requirements.", "Not codable. An earlier example sentence (risk-stratification models, AI-supported CDS, predictive analytics) uses non-breaking hyphens and was not given its own span."),
    _fs(_FS_RAT0, "responsible, and transparent implementation", "context", "no",
        "Rationale: deliberate, responsible and transparent implementation so AI tools are safe, fair, reliable and aligned with evidence-based care.",
        "Rationale column, not the activity description.", "Not codable. Names safe, fair, reliable as aims."),
    _fs(_FS_RAT1, "governance driven manner", "context", "no",
        "Rationale: CMS encourages adopting AI in a structured, governance driven manner that safeguards patient wellbeing.",
        "Rationale column, not the activity description.", "Not codable."),
    _fs(_FS_RAT2, "essential foundation", "context", "no",
        "Rationale: policies and procedures are an essential foundation for evaluating deployed tools using fairness, appropriateness, validity and effectiveness.",
        "Rationale column; repeats the characteristics in the description.", "Not codable (duplicates the characteristics rows)."),
]
