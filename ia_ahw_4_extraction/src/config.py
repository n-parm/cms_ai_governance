"""Central configuration: paths, search terms, thresholds.

Everything that influences retrieval lives here so the search strategy is auditable
in one place. Nothing in this module performs any analysis.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_DIR = PROJECT_ROOT.parent  # the workspace folder that holds the raw rule files
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

# Stable source IDs and their stage labels / passage-ID prefixes.
SOURCES = {
    "CMS_1848_P": {"stage": "proposed", "prefix": "PROP", "file_code": "CMS-1848-P"},
    "CMS_1848_F": {"stage": "final", "prefix": "FINAL", "file_code": "CMS-1848-F"},
}

# ---------------------------------------------------------------------------
# Search terms
# role:
#   anchor   - a hit makes the containing block a candidate seed on its own.
#   context  - generic words (evaluation, monitoring ...). A hit is recorded, but the
#              block only becomes a candidate if it lies within PROXIMITY_WINDOW blocks
#              of an anchor hit (same heading section).
# user_listed: term was named in the study protocol (zero-hit reporting is highlighted).
# All patterns are applied case-insensitively; \s matches the hard line wraps in the
# Federal Register plain-text format, so phrases split across lines are found.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Term:
    name: str
    pattern: str
    role: str
    user_listed: bool


TERMS: list[Term] = [
    # --- identifier / title ---
    Term("IA_AHW_4", r"IA_AHW_4\b", "anchor", True),
    Term("IA AHW 4", r"\bIA\s+AHW\s+4\b", "anchor", True),
    Term("IA-AHW-4 (hyphen variant)", r"\bIA-AHW-4\b", "anchor", False),
    Term("IA_AHW_XX (proposed-rule placeholder)", r"IA_AHW_XX", "anchor", False),
    Term(
        "Clinician Use of Artificial Intelligence to Improve Patient Care",
        r"Clinician\s+Use\s+of\s+Artificial\s+Intelligence(?:\s*\(AI\))?\s+to\s+Improve\s+Patient\s+Care",
        "anchor",
        True,
    ),
    Term("Clinician Use of Artificial (loose title)", r"Clinician\s+Use\s+of\s+Artificial", "anchor", False),
    # --- AI vocabulary ---
    Term("artificial intelligence", r"artificial\s+intelligence", "anchor", True),
    # "AI/AN" (American Indian/Alaska Native) is excluded: different meaning of the acronym.
    Term("AI (acronym, excluding AI/AN)", r"\bAI\b(?!/AN)", "anchor", False),
    Term("AI-enabled", r"\bAI\s*-{1,2}\s*enabled", "anchor", True),
    Term("AI enabled", r"\bAI\s+enabled", "anchor", True),
    Term("machine learning", r"machine\s+learning", "anchor", False),
    Term("large language model", r"large\s+language\s+model", "anchor", False),
    Term("generative", r"\bgenerative\b", "anchor", False),
    Term("agentic", r"\bagentic\b", "anchor", False),
    Term("predictive analytics / predictive decision-support", r"predictive\s+(?:analytics|decision)", "anchor", False),
    Term(
        "evaluation, deployment, and monitoring (phrase)",
        r"evaluat\w*\s*,?\s*deploy\w*\s*,?\s*(?:and\s+)?monitor\w*",
        "anchor",
        True,
    ),
    # --- generic / context terms (proximity-gated) ---
    Term("improvement activity", r"improvement\s+activity\b", "context", True),
    Term("improvement activities", r"improvement\s+activities\b", "context", True),
    Term("evaluation", r"\bevaluat(?:ion|ions|e|es|ed|ing)\b", "context", True),
    Term("deployment", r"\bdeploy(?:ment|ments|ed|ing|s)?\b", "context", True),
    Term("monitoring", r"\bmonitor(?:ing|ed|s)?\b", "context", True),
    Term("attest*", r"\battest\w*", "context", False),
    Term("documentation / documented", r"\bdocument(?:ation|ed|ing)\b", "context", False),
    Term("retain / retention", r"\bretain\w*|\bretention\b", "context", False),
    Term("audit", r"\baudit\w*", "context", False),
    Term("data validation", r"data\s+validation", "context", False),
    Term("validat* / verif*", r"\bvalidat\w+|\bverif\w+", "context", False),
    Term("safeguard*", r"\bsafeguard\w*", "context", False),
    Term("policies and procedures", r"polic(?:y|ies)\s+and\s+procedures?", "context", False),
    Term("responsible / transparent", r"\bresponsible\b|\btransparen\w+", "context", False),
]

# Secondary seed set (tier "generic IA rule"): blocks that discuss improvement activities
# together with documentation / attestation / audit / burden vocabulary. They may govern
# IA_AHW_4 indirectly (e.g. general IA attestation and data-validation rules).
GENERIC_IA_NAME = "GENERIC_IA_DOC_RULE (improvement activit* + attest/document/retain/audit/validat/verif/substantiat/burden)"
GENERIC_IA_REQUIRE = r"improvement\s+activit"
GENERIC_IA_ANY = r"attest|documentation|\bretain|retention|\baudit|validat|verif|substantiat|\bburden\b"

PROXIMITY_WINDOW = 3  # blocks either side of an anchor hit
CLUSTER_MAX_GAP = 2  # seeds closer than this many blocks are merged into one passage
MAX_BLOCKS_PER_PASSAGE = 12
MAX_ROLE_UNIT_BLOCKS = 40

# Proposed<->final candidate matching thresholds (word-level difflib ratio)
SIM_SAME = 0.98
SIM_MODIFIED = 0.70
SIM_POSSIBLE = 0.40
SIM_AMBIGUITY_MARGIN = 0.02
