"""DRAFT AI Governance Evidence Set (hand-written with AI assistance, for the researcher to revise).

Design rules from the proposal:
  * Each item must trace to (a) controls recommended by 2 or 3 of the independent framework families and (b) a CMS gap,
    meaning the researcher coded the control 0 (absent) or 1 (partial). src/make_evidence_set.py enforces both.
  * Minimal and risk-proportionate: few items; frequency and depth scale with how close a tool is to clinical decisions.
  * Burden-aware: evidence is kept locally and produced on audit request under the existing MIPS audit rule
    (42 CFR 414.1390: 6-year retention, documents within 45 days), not routinely reported. Attestation stays the reporting step.
Each item says what artifact would show compliance, so the requirement becomes performance checkable (auditability 3:
a documented result that an auditor can inspect).
"""

# Verbatim framework text supporting risk-proportionate frequency (checked by the script).
RISK_PROPORTION_QUOTE = ("F04_jc_chai_ruaih.txt", "p.6",
                         "Tools that inform or drive clinical decisions should be checked more often; tools that simply help with "
                         "administrative or documentation tasks can be checked periodically.")

COMMON = {
    "where_kept": "Retained locally by the organization for 6 years; produced on audit request (42 CFR 414.1390). Not routinely reported.",
    "reporting_step": "Unchanged: yes/no attestation to the activity.",
}

ITEMS = [
    {
        "id": "E1", "name": "AI tool inventory with intended use and accountable owner",
        "controls": ["C03", "C01", "C05"],
        "artifact": "A list of every AI-enabled tool in clinical or operational use, giving each tool's intended use and setting and a named accountable owner.",
        "frequency": "recurring", "frequency_detail": "Updated when a tool is added, changed or retired.",
    },
    {
        "id": "E2", "name": "Pre-deployment local evaluation record",
        "controls": ["C35", "C08", "C09", "C10", "C07", "C06", "C32"],
        "artifact": "For each tool before use, a dated record of the need and expected benefit compared with current practice, the risks identified, "
                    "performance on local data including the patient subgroups the organization selects, and the acceptance criteria and go or no-go decision.",
        "frequency": "one-time per tool", "frequency_detail": "Repeated when a tool or its use changes materially; depth scaled to risk.",
    },
    {
        "id": "E3", "name": "Monitoring and change log",
        "controls": ["C24", "C25", "C20", "C26"],  # C19 monitoring is coded explicit after resolution; the dated results make it checkable
        "artifact": "Dated monitoring results at a frequency set by the tool's risk, a log of model or vendor updates with any re-evaluation, "
                    "and the criteria for suspending or retiring a tool.",
        "frequency": "recurring", "frequency_detail": "Frequency set by risk: more often for tools that inform clinical decisions.",
    },
    {
        "id": "E4", "name": "AI incident and escalation log",
        "controls": ["C21", "C22", "C23"],
        "artifact": "A log of AI-related errors, near misses and adverse events, recording who was notified (leadership, vendor) and the corrective action taken. "
                    "May be kept within the existing patient safety reporting system.",
        "frequency": "recurring", "frequency_detail": "Entries as events occur; reviewed with monitoring results.",
    },
    {
        "id": "E5", "name": "User documentation, human oversight and training record",
        "controls": ["C12", "C11", "C14"],
        "artifact": "For each tool, documentation for users of its intended use, known limits and the human review required before acting on outputs, "
                    "and records that users received tool-specific training.",
        "frequency": "one-time per tool", "frequency_detail": "Updated with the tool; training recorded for new users.",
    },
    {
        "id": "E6", "name": "Data, privacy, security, vendor and legal review",
        "controls": ["C15", "C16", "C17", "C28", "C18"],
        "artifact": "A documented review for each tool of data-use terms, privacy and security safeguards, vendor obligations and applicable legal requirements, "
                    "cross-referencing existing privacy and security processes rather than duplicating them.",
        "frequency": "one-time per tool", "frequency_detail": "Updated when the tool, its data or its vendor terms change.",
    },
    {
        "id": "E7", "name": "Governance body, stakeholder input and leadership reporting",
        "controls": ["C02", "C27", "C04"],
        "artifact": "A charter naming the body that approves AI tools and its members, including clinical users, with dated records of its decisions, "
                    "the input sought from users or patients, and its reports to leadership.",
        "frequency": "recurring", "frequency_detail": "Decision records as tools are reviewed; reports to leadership at a set interval.",
    },
]

# Supported-tier gaps deliberately left out to keep the set minimal (reported in the paper).
NOT_INCLUDED = {
    "C29": "Usability and workflow fit is assessed within the local evaluation (E2) in practice; not made a separate item.",
    "C31": "Ethical and societal impact assessment overlaps with risk identification (E2) and governance review (E7).",
    "C33": "Resourcing is an internal management decision with no clear audit artifact.",
    "C34": "Independent review would add a new structure; the governance body (E7) is the minimal version.",
}
