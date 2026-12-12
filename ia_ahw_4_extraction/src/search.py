"""High-recall keyword search plus proximity gating over parsed blocks."""
from __future__ import annotations

import re
from dataclasses import dataclass

from config import (
    GENERIC_IA_ANY,
    GENERIC_IA_NAME,
    GENERIC_IA_REQUIRE,
    PROXIMITY_WINDOW,
    TERMS,
    Term,
)
from docparse import Block, SourceDoc

_COMPILED = [(t, re.compile(t.pattern, re.I)) for t in TERMS]
_GEN_REQ = re.compile(GENERIC_IA_REQUIRE, re.I)
_GEN_ANY = re.compile(GENERIC_IA_ANY, re.I)


@dataclass
class Hit:
    term: str
    role: str  # anchor | context | generic_ia
    block_idx: int
    line: int
    match_text: str
    in_heading: bool


def find_hits(doc: SourceDoc) -> list[Hit]:
    hits: list[Hit] = []
    for b in doc.blocks:
        if b.kind != "text":
            continue
        text = b.text
        for term, rx in _COMPILED:
            for m in rx.finditer(text):
                line = b.raw_lines[min(text.count("\n", 0, m.start()), len(b.raw_lines) - 1)]
                hits.append(Hit(term.name, term.role, b.idx, line, re.sub(r"\s+", " ", m.group(0)), b.heading_level is not None))
        if _GEN_REQ.search(text) and _GEN_ANY.search(text):
            hits.append(Hit(GENERIC_IA_NAME, "generic_ia", b.idx, b.line_start, "(block-level rule)", b.heading_level is not None))
    return hits


def select_seed_blocks(doc: SourceDoc, hits: list[Hit]) -> tuple[dict[int, set[str]], dict]:
    """Return {block_idx: {trigger names}} and counters.

    Seeds = anchor hits  +  context hits within PROXIMITY_WINDOW blocks of an anchor
    (not crossing a heading)  +  generic improvement-activity documentation rules.
    A hit inside a heading makes the first non-heading block that follows a seed.
    """
    blocks = doc.blocks
    seeds: dict[int, set[str]] = {}
    anchor_blocks: set[int] = set()
    counters = {"anchor_hit_blocks": 0, "proximity_added_blocks": 0, "generic_ia_blocks": 0, "heading_hits_redirected": 0}

    def add(i: int, name: str):
        seeds.setdefault(i, set()).add(name)

    for h in hits:
        if h.role != "anchor":
            continue
        tgt = h.block_idx
        if h.in_heading:
            j = tgt + 1
            while j < len(blocks) and blocks[j].heading_level is not None:
                j += 1
            if j < len(blocks):
                counters["heading_hits_redirected"] += 1
                add(j, h.term + " [in heading above]")
                anchor_blocks.add(j)
            continue
        add(tgt, h.term)
        anchor_blocks.add(tgt)
    counters["anchor_hit_blocks"] = len(anchor_blocks)

    # proximity window around anchor blocks, not crossing headings
    window: set[int] = set()
    for a in anchor_blocks:
        for step in (-1, 1):
            j = a
            for _ in range(PROXIMITY_WINDOW):
                j += step
                if j < 0 or j >= len(blocks) or blocks[j].heading_level is not None:
                    break
                window.add(j)
    for h in hits:
        if h.role == "context" and h.block_idx in window and h.block_idx not in anchor_blocks:
            if h.block_idx not in seeds:
                counters["proximity_added_blocks"] += 1
            add(h.block_idx, h.term + " [proximity]")
        elif h.role == "context" and h.block_idx in anchor_blocks:
            add(h.block_idx, h.term)
    for h in hits:
        if h.role == "generic_ia" and not h.in_heading:
            if h.block_idx not in seeds:
                counters["generic_ia_blocks"] += 1
            add(h.block_idx, h.term)
    return seeds, counters
