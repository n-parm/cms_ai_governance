"""Turn seed blocks into candidate passages (regulatory-unit expansion) and label them.

All labels are RETRIEVAL heuristics (regex rules, listed in `classify`). They are not
analytic codes and never alter passage text.
"""
from __future__ import annotations

import re

from config import CLUSTER_MAX_GAP, MAX_BLOCKS_PER_PASSAGE, MAX_ROLE_UNIT_BLOCKS, SOURCES
from docparse import Block, SourceDoc

BULLET_START = re.compile(r"^\s*(?:<bullet>|\+\+|-\s|\([a-z0-9]{1,3}\)\s)")
TITLE_RE = re.compile(r"Clinician\s+Use\s+of\s+Artificial\s+Intelligence", re.I)
IA_ID_RE = re.compile(r"IA_AHW_(?:4|XX)\b", re.I)
EDM_RE = re.compile(r"evaluat\w*\s*,?\s*deploy\w*\s*,?\s*(?:and\s+)?monitor\w*", re.I)
AI_RE = re.compile(r"artificial\s+intelligence|\bAI\b(?!/AN)|\bAI\s*-{1,2}\s*enabled|machine\s+learning|large\s+language\s+model|\bgenerative\b|\bagentic\b", re.I)


def _no_heading_between(blocks: list[Block], lo: int, hi: int) -> bool:
    return not any(blocks[j].heading_level is not None for j in range(lo + 1, hi))


def _unit_bounds(blocks: list[Block], i: int) -> tuple[int, int]:
    """Role-unit (Comment / Response / After-consideration) containing block i, or (i,i)."""
    s = i
    while s >= 0 and blocks[s].role is None and blocks[s].heading_level is None and i - s < MAX_ROLE_UNIT_BLOCKS:
        s -= 1
    if s < 0 or blocks[s].role is None:
        return i, i  # not inside a role unit
    e = s
    while e + 1 < len(blocks) and blocks[e + 1].role is None and blocks[e + 1].heading_level is None and e + 1 - s < MAX_ROLE_UNIT_BLOCKS:
        if blocks[e + 1].kind == "graphic":
            break
        e += 1
    if i > e:
        return i, i
    return s, e


def build_passages(doc: SourceDoc, seeds: dict[int, set[str]]) -> list[dict]:
    blocks = doc.blocks
    prefix = SOURCES[doc.source_id]["prefix"]

    # 1) cluster seeds
    clusters: list[list[int]] = []
    for i in sorted(seeds):
        if clusters and i - clusters[-1][1] <= CLUSTER_MAX_GAP and _no_heading_between(blocks, clusters[-1][1], i):
            clusters[-1][1] = i
        else:
            clusters.append([i, i])

    # 2) expand each cluster to complete regulatory units
    spans: list[tuple[int, int, set[str]]] = []
    for a, b in clusters:
        flags: set[str] = set()
        # snap to role units; pull in the comment<->response<->finalization thread
        ua, _ = _unit_bounds(blocks, a)
        if ua != a or blocks[a].role:
            a = ua
        _, ub = _unit_bounds(blocks, b)
        b = max(b, ub)
        # thread: backwards from response/after to comment
        steps = 0
        while blocks[a].role in ("response", "after") and steps < 3:
            p = a - 1
            if p < 0 or blocks[p].heading_level is not None:
                break
            pa, _ = _unit_bounds(blocks, p)
            if blocks[pa].role in ("comment", "response"):
                a = pa
                flags.add("thread_extended_back")
                steps += 1
            else:
                break
        # thread: forwards from comment/response to response/after
        steps = 0
        while steps < 3:
            _, cur_end = _unit_bounds(blocks, b)
            last_role = blocks[_unit_bounds(blocks, b)[0]].role
            nxt = b + 1
            if last_role in ("comment", "response") and nxt < len(blocks) and blocks[nxt].role in ("response", "after"):
                _, ne = _unit_bounds(blocks, nxt)
                b = ne
                flags.add("thread_extended_forward")
                steps += 1
            else:
                break
        # list lead-in: "...:" followed by bullets / items
        extra = 0
        while blocks[b].kind == "text" and blocks[b].lines[-1].rstrip().endswith(":") and b + 1 < len(blocks) and blocks[b + 1].heading_level is None and extra < 8:
            b += 1
            extra += 1
            flags.add("list_leadin_extended_forward")
            while b + 1 < len(blocks) and BULLET_START.match(blocks[b + 1].lines[0]) and blocks[b + 1].heading_level is None and extra < 8:
                b += 1
                extra += 1
        # leading continuation fragment (starts mid-sentence / is a list item)
        back = 0
        while a > 0 and back < 3 and blocks[a - 1].heading_level is None and blocks[a].kind == "text" and blocks[a].role is None:
            first = blocks[a].lines[0].lstrip()
            if first[:1].islower() or BULLET_START.match(blocks[a].lines[0]):
                a -= 1
                back += 1
                flags.add("continuation_extended_back")
            else:
                break
        spans.append((a, b, flags))

    # 3) merge overlapping/adjacent spans (dedup)
    spans.sort()
    merged: list[tuple[int, int, set[str]]] = []
    for a, b, f in spans:
        if merged and a <= merged[-1][1] + 1 and _no_heading_between(blocks, merged[-1][1], a + 1):
            ma, mb, mf = merged[-1]
            merged[-1] = (ma, max(mb, b), mf | f | {"spans_merged"})
        else:
            merged.append((a, b, f))

    # 4) split into units (role boundaries, headings never inside, max length)
    passages: list[dict] = []
    for a, b, flags in merged:
        units: list[tuple[int, int, set[str]]] = []
        s = a
        for j in range(a + 1, b + 1):
            if blocks[j].role is not None or blocks[j].heading_level is not None:
                units.append((s, j - 1, set()))
                s = j
        units.append((s, b, set()))
        for (ua, ub, _) in units:
            while ub - ua + 1 > MAX_BLOCKS_PER_PASSAGE and blocks[ua].role is None:
                cut = ua + MAX_BLOCKS_PER_PASSAGE - 1
                passages.append(_mk(doc, ua, cut, seeds, flags | {"split_by_max_length"}))
                ua = cut + 1
            passages.append(_mk(doc, ua, ub, seeds, flags))
    # IDs in document order
    passages.sort(key=lambda p: p["block_start"])
    for n, p in enumerate(passages, 1):
        p["passage_id"] = f"{prefix}-P{n:04d}"
    return passages


def _mk(doc: SourceDoc, a: int, b: int, seeds: dict[int, set[str]], flags: set[str]) -> dict:
    blocks = doc.blocks
    sub = blocks[a : b + 1]
    text = "\n".join(bl.text for bl in sub)
    trig: list[str] = []
    for i in range(a, b + 1):
        for t in sorted(seeds.get(i, ())):
            if t not in trig:
                trig.append(t)
    pages = [x for bl in sub for x in (bl.page_start, bl.page_end) if x is not None]
    lines = [x for bl in sub for x in bl.raw_lines]
    first_text = next((bl for bl in sub if bl.kind == "text"), sub[0])
    flags = set(flags)
    if any(bl.marker_inside for bl in sub):
        flags.add("page_marker_removed_inside_passage")
    notes: list[str] = []
    # boundary-uncertainty heuristics
    f0 = sub[0].lines[0].lstrip()
    if sub[0].kind == "text" and f0 and f0[0].islower():
        notes.append("BOUNDARY: begins mid-sentence/lowercase")
    last = sub[-1].lines[-1].rstrip()
    if sub[-1].kind == "text" and not last.endswith((".", ":", ")", "'", '"', ";", "?", "``", "''")):
        notes.append("BOUNDARY: does not end with terminal punctuation")
    if "split_by_max_length" in flags:
        notes.append("BOUNDARY: passage split because it exceeded max blocks; continues in adjacent passage")
    near_graphic = [j for j in range(max(0, a - 2), min(len(blocks), b + 3)) if blocks[j].kind == "graphic"]
    if near_graphic:
        notes.append(f"TEXT_LOSS_RISK: [GRAPHIC] placeholder within 2 blocks (line {blocks[near_graphic[0]].line_start})")
    if any(bl.kind == "graphic" for bl in sub):
        notes.append("TEXT_LOSS_RISK: passage contains a [GRAPHIC] placeholder")
    for f in sorted(flags):
        if f in {"thread_extended_back", "thread_extended_forward", "list_leadin_extended_forward", "continuation_extended_back", "spans_merged"}:
            notes.append(f"context_rule: {f}")
    if "page_marker_removed_inside_passage" in flags:
        notes.append("page marker line(s) [[Page N]] inside passage were removed from verbatim_text (pages recorded separately)")
    if not trig:
        trig = ["context_expansion (no keyword in this passage; included to complete the regulatory unit)"]
    return {
        "block_start": a,
        "block_end": b,
        "text": text,
        "trigger": trig,
        "page_start": min(pages) if pages else None,
        "page_end": max(pages) if pages else None,
        "line_start": min(lines),
        "line_end": max(lines),
        "section_heading": first_text.section_heading,
        "subsection_heading": first_text.subsection_heading,
        "preceding": blocks[a - 1].text if a > 0 else "",
        "following": blocks[b + 1].text if b + 1 < len(blocks) else "",
        "role": sub[0].role,
        "flags": sorted(flags),
        "notes": notes,
    }


# ---------------------------------------------------------------------------
# Heuristic retrieval labels
# ---------------------------------------------------------------------------
_R = lambda p: re.compile(p, re.I)
RULES = [
    ("verification_or_audit", _R(r"\baudit\w*|data\s+validation|\bverif\w+|\bvalidat\w+")),
    ("burden_or_resources", _R(r"\bburden\b|collection\s+of\s+information|\bhours?\b|\bresources\b|paperwork|administrative\s+(?:effort|burden)")),
    ("evidence_or_documentation", _R(r"\battest\w*|\bdocument(?:ation|ed)\b|\bretain\w*|\bretention\b|substantiat\w+")),
    ("requirement", _R(r"\bmust\b|\brequire[sd]?\b|\bshall\b|would\s+require|\bwe\s+are\s+finalizing\b|\bwe\s+propose\b")),
    ("CMS_rationale", _R(r"\bwe\s+believe\b|\bbecause\b|\bour\s+goal\b|in\s+order\s+to|\bintended\b|to\s+ensure|\brationale\b|\bwe\s+note\b|\bresponsible\b|\bsafeguard\w*")),
    ("implementation", _R(r"beginning\s+with\s+the\s+cy\s+2027|\beffective\b|performance\s+period|\binventory\b|\bimplement\w*")),
]


def classify(p: dict, stage: str) -> tuple[str, str, list[str]]:
    """Return (preliminary_type, rule_fired, other_matching_types)."""
    text = p["text"]
    role = p["role"]
    if role == "comment":
        return "public_comment_summary", "role:Comment marker at start of unit", []
    if role == "response":
        return "CMS_response_to_comment", "role:Response marker at start of unit", []
    if role == "after":
        t = "final_requirement" if stage == "final" else "other_potentially_relevant"
        return t, "role:'After consideration of public comments' finalization statement", []
    matches: list[str] = []
    if re.search(r"titled\s+``", text) or (TITLE_RE.search(text) and IA_ID_RE.search(text)) or EDM_RE.search(text) and IA_ID_RE.search(text):
        return "activity_language", "rule:'titled ``' / IA_AHW id + title", [n for n, rx in RULES if rx.search(text)]
    for name, rx in RULES:
        if rx.search(text):
            matches.append(name)
    if not matches:
        return "other_potentially_relevant", "rule:none matched", []
    first = matches[0]
    if first == "requirement":
        first = "final_requirement" if stage == "final" else "proposed_requirement"
        matches = [first] + [m for m in matches[1:] if m != "requirement"]
    else:
        matches = [m if m != "requirement" else ("final_requirement" if stage == "final" else "proposed_requirement") for m in matches]
    return first, f"rule:first regex in priority list = {first}", [m for m in matches if m != first]


def triage(p: dict) -> str:
    """Coarse ordering aid for manual review (NOT a relevance judgement)."""
    t = p["text"]
    if IA_ID_RE.search(t) or TITLE_RE.search(t) or EDM_RE.search(t) or p.get("thread_has_core"):
        return "A_core_identifier_or_title"
    if AI_RE.search(t) and re.search(r"improvement\s+activit", t, re.I):
        return "B_AI_with_improvement_activity"
    if AI_RE.search(t):
        return "C_AI_other_context"
    return "D_generic_IA_or_context_only"
