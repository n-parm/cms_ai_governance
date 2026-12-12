"""Draft atomic requirements.

The pipeline does NOT generate atomic requirements by machine. It reads a curated list
(`atomic_seed.SEEDS`), hand-drafted with AI assistance and clearly labelled as such, and
for each entry:
  * locates the parent passage whose verbatim text contains the entry's verbatim span
    (whitespace-insensitive comparison; the span must occur in exactly one passage of the
    stated stage, otherwise the entry is skipped and logged);
  * copies parent text, page, and section from the parent passage (never from the seed).
The paraphrase is NOT regulatory text and is labelled as such in the output.
"""
from __future__ import annotations

import logging
import re

import config
from atomic_seed import SEEDS

log = logging.getLogger("atomic")


def _n(s: str) -> str:
    """Whitespace-insensitive comparison key. Line-wrap breaks after '-' or '/' are rejoined
    (the source wraps hyphenated words and slashes mid-token); comparison only, text is never altered."""
    s = re.sub(r"(?<=\S)([-/])[ \t]*\n[ \t]*(?=\S)", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


FACT_SHEET_FILE = "ia_ahw_4_official_description_fact_sheet.txt"


def _load_fact_sheet() -> dict | None:
    """Parent 'passage' for seeds with stage 'fact_sheet': the CMS QPP fact sheet, Appendix F, page 52.

    Text comes from data/ia_ahw_4_official_description_fact_sheet.txt (written by src/extract_fact_sheet.py,
    which needs pypdf; the main pipeline itself does not). Returns None if the file is missing."""
    path = config.DATA_DIR / FACT_SHEET_FILE
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8")
    head, _, rest = raw.partition("----- BEGIN EXTRACTED TEXT -----")
    body = rest.rpartition("----- END -----")[0]
    m = re.search(r"SHA256:\s*([0-9a-f]{64})", head)
    return {
        "passage_id": "QPP-FS-APPF-IA_AHW_4",
        "source_id": "CMS_QPP_FACT_SHEET_2027",
        "text": body.strip("\n"),
        "page_start": 52,
        "page_end": 52,
        "section_heading": "CY 2027 PFS Final Rule QPP Fact Sheet > Appendix F: New Improvement Activities Finalized for the 2027 Performance Period and Future Years",
        "subsection_heading": "Clinician Use of Artificial Intelligence (AI) to Improve Patient Care (no activity code printed)",
        "sha256": m.group(1) if m else "",
    }


def build_atomic(passages_by_stage: dict[str, list[dict]]) -> tuple[list[dict], list[str]]:
    rows: list[dict] = []
    problems: list[str] = []
    counters = {"proposed": 0, "final": 0, "fact_sheet": 0}
    fact_sheet = _load_fact_sheet()
    for seed in SEEDS:
        stage = seed["stage"]
        if stage == "fact_sheet":
            cands = [fact_sheet] if fact_sheet and _n(seed["span"]) in _n(fact_sheet["text"]) else []
        else:
            cands = [p for p in passages_by_stage[stage] if _n(seed["span"]) in _n(p["text"])]
        if len(cands) != 1:
            msg = f"atomic seed skipped (span matched {len(cands)} passages in stage {stage}): {seed['span'][:80]!r}"
            log.warning(msg)
            problems.append(msg)
            continue
        p = cands[0]
        # Character offsets are positions in the whitespace-normalised parent text (see _n),
        # so rows that share one span can still be told apart by their anchor phrase.
        np_ = _n(p["text"])
        ns = _n(seed["span"])
        s0 = np_.find(ns)
        anchor = _n(seed["anchor"])
        a0 = ns.find(anchor)
        if a0 < 0:
            msg = f"atomic seed skipped (anchor not inside span in stage {stage}): {seed['anchor']!r}"
            log.warning(msg)
            problems.append(msg)
            continue
        counters[stage] += 1
        tag = {"proposed": "PROP", "final": "FINAL", "fact_sheet": "FS"}[stage]
        rows.append(
            {
                "requirement_id": f"ATOM-{tag}-{counters[stage]:04d}",
                "activity_id": seed.get("activity_id", "IA_AHW_4"),
                "activity_label_in_source": seed.get("activity_label_in_source", ""),
                "row_type": seed["row_type"],
                "codable": seed["codable"],
                "split_pending_codebook": "yes" if seed.get("split_pending_codebook") else "no",
                "also_appears_at": seed.get("also_appears_at", ""),
                "span_start_char": s0,
                "span_end_char": s0 + len(ns),
                "anchor_text": seed["anchor"],
                "anchor_start_char": s0 + a0,
                "anchor_end_char": s0 + a0 + len(anchor),
                "offsets_basis": "whitespace-normalised parent text",
                "parent_passage_id": p["passage_id"],
                "source_id": p["source_id"],
                "stage": stage,
                "verbatim_parent_passage": p["text"],
                "source_span_verbatim": seed["span"],
                "atomic_requirement_paraphrase": seed["paraphrase"],
                "paraphrase_is_verbatim_text": "NO - drafted paraphrase, not regulatory text",
                "page": p["page_start"] if p["page_start"] == p["page_end"] else f"{p['page_start']}-{p['page_end']}",
                "section": " | ".join(x for x in [p["section_heading"], p["subsection_heading"]] if x),
                "segmentation_rationale": seed["rationale"],
                "manual_review_status": "unreviewed",
                "ambiguous_flag": "yes" if seed.get("ambiguous") else "no",
                "drafted_by": "AI-assisted manual draft (curated in src/atomic_seed.py; not generated by pipeline logic)",
                "non_independence_note": "rows sharing parent_passage_id come from the same passage and are NOT independent observations",
                "notes": seed.get("notes", "") + (f" [source file sha256 {p['sha256']}]" if p.get("sha256") else ""),
            }
        )
    return rows, problems
