"""Candidate proposed->final passage relationships (lexical similarity only).

Similarity is computed on a NORMALIZED COPY of each passage (lower-cased, whitespace
collapsed, pseudo-tags removed, IA_AHW_XX/IA_AHW_<n> mapped to one token). Original
text is never modified. Labels are lexical candidates; they say nothing about policy
concordance or about what caused a change.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from config import SIM_AMBIGUITY_MARGIN, SIM_MODIFIED, SIM_POSSIBLE, SIM_SAME


def _norm_tokens(text: str) -> list[str]:
    t = text.lower()
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"ia_ahw_(?:xx|\d+)", "ia_ahw_n", t)
    t = re.sub(r"[`']{1,2}", '"', t)
    t = re.sub(r"\s+", " ", t).strip()
    return t.split(" ")


def match_passages(prop: list[dict], final: list[dict]) -> list[dict]:
    pt = {p["passage_id"]: _norm_tokens(p["text"]) for p in prop}
    ft = {p["passage_id"]: _norm_tokens(p["text"]) for p in final}
    fset = {k: set(v) for k, v in ft.items()}
    scores: dict[tuple[str, str], float] = {}
    for pid, ptoks in pt.items():
        ps = set(ptoks)
        for fid, ftoks in ft.items():
            inter = len(ps & fset[fid])
            union = len(ps | fset[fid]) or 1
            if inter / union < 0.15:  # cheap prefilter; avoids O(n*m) SequenceMatcher
                continue
            sm = SequenceMatcher(None, ptoks, ftoks, autojunk=False)
            if sm.real_quick_ratio() < SIM_POSSIBLE or sm.quick_ratio() < SIM_POSSIBLE:
                continue
            scores[(pid, fid)] = sm.ratio()

    # greedy one-to-one assignment on descending score (ties broken by IDs => deterministic)
    pairs = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    used_p: set[str] = set()
    used_f: set[str] = set()
    assigned: dict[str, tuple[str, float]] = {}
    for (pid, fid), s in pairs:
        if s < SIM_POSSIBLE:
            break
        if pid in used_p or fid in used_f:
            continue
        used_p.add(pid)
        used_f.add(fid)
        assigned[pid] = (fid, s)

    by_p: dict[str, list[tuple[str, float]]] = {}
    for (pid, fid), s in scores.items():
        by_p.setdefault(pid, []).append((fid, s))
    for v in by_p.values():
        v.sort(key=lambda x: (-x[1], x[0]))

    rows: list[dict] = []
    ptype = {p["passage_id"]: p["type"] for p in prop}
    ftype = {p["passage_id"]: p["type"] for p in final}
    for p in prop:
        pid = p["passage_id"]
        if pid in assigned:
            fid, s = assigned[pid]
            alts = [(f, sc) for f, sc in by_p.get(pid, []) if f != fid and sc >= SIM_POSSIBLE and s - sc <= SIM_AMBIGUITY_MARGIN]
            sm = SequenceMatcher(None, pt[pid], ft[fid], autojunk=False)
            added = sum(j2 - j1 for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag in ("replace", "insert"))
            removed = sum(i2 - i1 for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag in ("replace", "delete"))
            if alts:
                label = "unclear"
                note = f"two or more final passages score within {SIM_AMBIGUITY_MARGIN} of the best; alternatives: " + ", ".join(f"{f} ({sc:.3f})" for f, sc in alts)
            elif s >= SIM_SAME:
                label, note = "substantially_same", "near-identical after whitespace/case/quote normalization"
            elif s >= SIM_MODIFIED:
                label, note = "modified", "same general text with lexical differences; substantive meaning NOT assessed"
            else:
                label, note = "possible_match", "partial lexical overlap only"
            note += f"; word tokens added in final={added}, removed from proposed={removed}; types: proposed={ptype[pid]}, final={ftype[fid]}"
            rows.append({"proposed_passage_id": pid, "final_passage_id": fid, "relationship_candidate": label, "similarity_score": f"{s:.4f}", "notes": note, "manual_review_required": "yes"})
        else:
            best = by_p.get(pid, [])
            hint = f"; best sub-threshold lexical overlap with {best[0][0]} ({best[0][1]:.3f})" if best else ""
            rows.append(
                {
                    "proposed_passage_id": pid,
                    "final_passage_id": "",
                    "relationship_candidate": "omitted",
                    "similarity_score": f"{best[0][1]:.4f}" if best else "",
                    "notes": "no extracted FINAL candidate passage reached the similarity threshold; this does NOT establish that the content is absent from the final rule (it may sit in text outside the candidate set, in an image-only table, or be reworded)" + hint,
                    "manual_review_required": "yes",
                }
            )
    matched_f = {v[0] for v in assigned.values()}
    for f in final:
        fid = f["passage_id"]
        if fid in matched_f:
            continue
        expected = f["type"] in {"public_comment_summary", "CMS_response_to_comment"} or f["role"] in {"comment", "response", "after"}
        extra = "; passage is a comment/response/finalization statement, which has no proposed-rule counterpart by construction" if expected else ""
        best = sorted(((p, s) for (p, ff), s in scores.items() if ff == fid), key=lambda x: (-x[1], x[0]))
        hint = f"; best sub-threshold lexical overlap with {best[0][0]} ({best[0][1]:.3f})" if best else ""
        rows.append(
            {
                "proposed_passage_id": "",
                "final_passage_id": fid,
                "relationship_candidate": "new_in_final",
                "similarity_score": f"{best[0][1]:.4f}" if best else "",
                "notes": "no extracted PROPOSED candidate passage reached the similarity threshold" + extra + hint,
                "manual_review_required": "yes",
            }
        )
    return rows
