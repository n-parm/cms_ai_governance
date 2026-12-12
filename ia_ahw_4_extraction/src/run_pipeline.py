"""CMS-side extraction pipeline for the CY 2027 PFS proposed (CMS-1848-P) and final (CMS-1848-F) rules.

Usage:
    python src/run_pipeline.py [--input-dir DIR]

Writes data/*.csv and outputs/*.md (+ outputs/pipeline.log). Raw sources are opened read-only.
The atomic-requirement step also reads data/ia_ahw_4_official_description_fact_sheet.txt, so run
src/extract_fact_sheet.py first (src/run_all.py does this in order).
No network access, no LLM/API calls, no randomness.
"""
from __future__ import annotations

import argparse
import csv
import logging
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
from atomic import build_atomic
from docparse import identify_sources, parse_source, sha256_of
from matching import match_passages
from passages import TITLE_RE, IA_ID_RE, EDM_RE, build_passages, classify, triage
from reports import write_qc_report, write_review_report
from search import find_hits, select_seed_blocks

log = logging.getLogger("pipeline")
WARNINGS: list[str] = []


class _Collect(logging.Handler):
    def emit(self, record):
        if record.levelno >= logging.WARNING:
            WARNINGS.append(f"{record.name}: {record.getMessage()}")


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:  # BOM so Excel opens as UTF-8
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", type=Path, default=config.DEFAULT_INPUT_DIR)
    args = ap.parse_args()

    config.DATA_DIR.mkdir(exist_ok=True)
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(config.OUTPUT_DIR / "pipeline.log", mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout), _Collect()],
    )

    # ---------------- Step 1: identify + describe sources ----------------
    paths, dup_notes = identify_sources(args.input_dir)
    sha_before = {sid: sha256_of(p) for sid, p in paths.items()}
    docs = {sid: parse_source(sid, p) for sid, p in paths.items()}
    pdfs = sorted(q.name for q in args.input_dir.glob("*.pdf") if re.search(r"2026-14327|2026-22743|2026-2377", q.name))
    if pdfs:
        log.warning("PDF counterparts present but NOT used (stdlib-only pipeline; text layer not assessed): %s", ", ".join(pdfs))

    src_rows = []
    for sid, d in docs.items():
        m = d.meta
        notes = [x["note"] for x in dup_notes if x["source_id"] == sid]
        notes.append("Bibliographic fields were copied from the document's own header text; url left blank because no document URL appears in the file.")
        notes.append(f"Pages: declared range {m['fr_page_range']}; [[Page N]] markers found {d.stats['page_marker_count']} (first {d.stats['page_first']}, last {d.stats['page_last']}). PDF page count not determined.")
        notes.append("Paragraph/block count is a heuristic segmentation of hard-wrapped text.")
        src_rows.append(
            {
                "source_id": sid,
                "document_type": d.stage,
                "filename": d.path.name,
                "file_size_bytes": m["size_bytes"],
                "sha256": sha_before[sid],
                "detected_encoding": m["encoding"],
                "encoding_detection_method": m["encoding_method"],
                "line_ending": m["line_ending"],
                "total_lines": m["total_lines"],
                "total_text_blocks_paragraph_like": d.stats["text_blocks"],
                "page_markers_count": d.stats["page_marker_count"],
                "fr_page_range_declared": m["fr_page_range"],
                "graphic_placeholders": d.stats["graphic_placeholders"],
                "official_title": m["official_title"],
                "publication_date": m["publication_date"],
                "fr_volume": m["fr_volume"],
                "fr_number": m["fr_number"],
                "fr_doc_no": m["fr_doc_no"],
                "cms_file_code": m["cms_file_code"],
                "rin": m["rin"],
                "docket_id_in_text": m["docket_id_in_text"],
                "url": "",
                "notes": " ".join(notes),
            }
        )
    write_csv(config.DATA_DIR / "source_documents.csv", src_rows, list(src_rows[0].keys()))

    # ---------------- Steps 2-3: search + passages + labels ----------------
    all_pass: dict[str, list[dict]] = {}
    qc: dict = {"P": {}, "F": {}}
    hit_rows: list[dict] = []
    term_counts: dict[str, dict[str, int]] = {t.name: {"P": 0, "F": 0} for t in config.TERMS}
    term_counts[config.GENERIC_IA_NAME] = {"P": 0, "F": 0}
    for sid, d in docs.items():
        key = "P" if sid.endswith("_P") else "F"
        hits = find_hits(d)
        seeds, counters = select_seed_blocks(d, hits)
        for h in hits:
            term_counts[h.term][key] += 1
            hit_rows.append(
                {
                    "source_id": sid,
                    "term": h.term,
                    "term_role": h.role,
                    "raw_line": h.line,
                    "block_idx": h.block_idx,
                    "page": d.blocks[h.block_idx].page_start,
                    "in_heading": "yes" if h.in_heading else "no",
                    "matched_text": h.match_text,
                }
            )
        plist = build_passages(d, seeds)
        for p in plist:
            p["source_id"] = sid
            p["stage"] = d.stage
        # core flag shared across a comment/response/finalization thread
        for i, p in enumerate(plist):
            core = bool(IA_ID_RE.search(p["text"]) or TITLE_RE.search(p["text"]) or EDM_RE.search(p["text"]))
            p["_core_self"] = core
        # a "thread" = a Comment passage plus the contiguous Response / After-consideration passages that follow it
        gid = 0
        groups: list[int] = []
        for i, p in enumerate(plist):
            contiguous = i > 0 and plist[i - 1]["block_end"] + 1 == p["block_start"]
            if p["role"] in (None, "comment") or not contiguous:
                gid += 1
            groups.append(gid)
        core_groups = {g for g, p in zip(groups, plist) if p["_core_self"] and p["role"] is not None}
        for g, p in zip(groups, plist):
            p["thread_has_core"] = p["role"] is not None and g in core_groups
        covered = set()
        for p in plist:
            covered.update(range(p["block_start"], p["block_end"] + 1))
        uncovered = sorted(i for i in seeds if i not in covered)
        if uncovered:
            log.warning("%s: %d seed block(s) not covered by any passage: %s", sid, len(uncovered), uncovered[:20])
        else:
            log.info("%s: coverage check passed (every seed block lies inside a candidate passage)", sid)
        for p in plist:
            p["type"], p["type_rule"], p["type_other"] = classify(p, d.stage)
            p["triage"] = triage(p)
        all_pass[sid] = plist

        by_role = Counter(h.role for h in hits)
        qc[key] = {
            "kw_hits": by_role["anchor"] + by_role["context"],
            "anchor_hits": by_role["anchor"],
            "context_hits": by_role["context"],
            "anchor_blocks": counters["anchor_hit_blocks"],
            "proximity_blocks": counters["proximity_added_blocks"],
            "generic_ia_blocks": counters["generic_ia_blocks"],
            "seed_blocks": len(seeds),
            "passages": len(plist),
            "by_type": dict(Counter(p["type"] for p in plist)),
            "by_tier": dict(Counter(p["triage"] for p in plist)),
        }
        log.info("%s: %d hits, %d seed blocks, %d passages", sid, len(hits), len(seeds), len(plist))

    prop = all_pass["CMS_1848_P"]
    fin = all_pass["CMS_1848_F"]

    # ---------------- Step 4: candidate_policy_passages.csv ----------------
    fields = [
        "passage_id", "source_id", "stage", "passage_type_preliminary", "verbatim_text", "page_number", "page_number_end",
        "section_heading", "subsection_heading", "paragraph_number", "line_range", "search_term_trigger",
        "preceding_context", "following_context", "extraction_method", "manual_review_status", "notes",
        "triage_aid_tier", "type_rule_fired", "other_regex_type_matches",
    ]
    rows = []
    for p in prop + fin:
        pg = p["page_start"]
        rows.append(
            {
                "passage_id": p["passage_id"],
                "source_id": p["source_id"],
                "stage": p["stage"],
                "passage_type_preliminary": p["type"],
                "verbatim_text": p["text"],
                "page_number": "" if pg is None else pg,
                "page_number_end": "" if p["page_end"] is None else p["page_end"],
                "section_heading": p["section_heading"],
                "subsection_heading": p["subsection_heading"],
                "paragraph_number": f"blocks {p['block_start']}-{p['block_end']} (0-based heuristic block index)",
                "line_range": f"{p['line_start']}-{p['line_end']} (1-based raw HTML file lines)",
                "search_term_trigger": "; ".join(p["trigger"]),
                "preceding_context": p["preceding"],
                "following_context": p["following"],
                "extraction_method": "keyword/proximity seed -> regulatory-unit expansion (paragraph blocks; comment/response thread; list lead-in); heuristic type label",
                "manual_review_status": "unreviewed",
                "notes": " | ".join(p["notes"] + (["flags: " + ",".join(p["flags"])] if p["flags"] else [])),
                "triage_aid_tier": p["triage"],
                "type_rule_fired": p["type_rule"],
                "other_regex_type_matches": ", ".join(p["type_other"]),
            }
        )
    write_csv(config.DATA_DIR / "candidate_policy_passages.csv", rows, fields)
    write_csv(config.DATA_DIR / "search_hits.csv", hit_rows, ["source_id", "term", "term_role", "raw_line", "block_idx", "page", "in_heading", "matched_text"])

    # ---------------- Step 5: review report ----------------
    labels = {sid: f"{d.path.name}" for sid, d in docs.items()}
    write_review_report(config.OUTPUT_DIR / "ia_ahw_4_candidate_passages.md", prop, fin, labels)

    # ---------------- Step 6: proposed->final ----------------
    rel = match_passages(prop, fin)
    write_csv(config.DATA_DIR / "proposed_final_candidates.csv", rel, ["proposed_passage_id", "final_passage_id", "relationship_candidate", "similarity_score", "notes", "manual_review_required"])

    # ---------------- Step 7: atomic requirements (curated seeds) ----------------
    atomic, atomic_problems = build_atomic({"proposed": prop, "final": fin})
    for msg in atomic_problems:
        WARNINGS.append(msg)
    afields = [
        "requirement_id", "parent_passage_id", "source_id", "stage", "verbatim_parent_passage", "source_span_verbatim",
        "atomic_requirement_paraphrase", "paraphrase_is_verbatim_text", "page", "section", "segmentation_rationale",
        "manual_review_status", "ambiguous_flag", "drafted_by", "non_independence_note", "notes",
        "activity_id", "activity_label_in_source", "row_type", "codable", "split_pending_codebook", "also_appears_at",
        "span_start_char", "span_end_char", "anchor_text", "anchor_start_char", "anchor_end_char", "offsets_basis",
    ]
    write_csv(config.DATA_DIR / "atomic_requirements_draft.csv", atomic, afields)

    # ---------------- Step 8: QC ----------------
    qc["terms"] = [
        {"name": t.name, "role": t.role, "user_listed": t.user_listed, "P": term_counts[t.name]["P"], "F": term_counts[t.name]["F"]}
        for t in config.TERMS
    ] + [{"name": config.GENERIC_IA_NAME, "role": "generic_ia (block-level)", "user_listed": False, "P": term_counts[config.GENERIC_IA_NAME]["P"], "F": term_counts[config.GENERIC_IA_NAME]["F"]}]
    qc["rel_counts"] = dict(Counter(r["relationship_candidate"] for r in rel))
    qc["atomic_total"] = len(atomic)
    qc["atomic_by_stage"] = dict(Counter(a["stage"] for a in atomic))
    qc["atomic_parents"] = len({a["parent_passage_id"] for a in atomic})
    qc["boundary_flagged"] = [(p["passage_id"], "; ".join(n for n in p["notes"] if n.startswith("BOUNDARY"))) for p in prop + fin if any(n.startswith("BOUNDARY") for n in p["notes"])]
    qc["identifier_notes"] = identifier_notes(docs)
    qc["extraction_problems"] = extraction_problems(docs, prop, fin, pdfs, dup_notes)
    qc["warnings"] = WARNINGS

    # raw sources must be unchanged
    for sid, p in paths.items():
        if sha256_of(p) != sha_before[sid]:
            raise RuntimeError(f"raw source changed during run: {p}")
    write_qc_report(config.OUTPUT_DIR / "qc_report.md", qc)
    print_summary(qc, prop, fin, atomic)
    return 0


def identifier_notes(docs) -> list[str]:
    pats = {
        "IA_AHW_4 (exact)": r"IA_AHW_4\b",
        "IA AHW 4": r"\bIA\s+AHW\s+4\b",
        "IA_AHW_XX placeholder": r"IA_AHW_XX",
        "full activity title": r"Clinician\s+Use\s+of\s+Artificial\s+Intelligence(?:\s*\(AI\))?\s+to\s+Improve\s+Patient\s+Care",
        "phrase 'evaluation, deployment, and monitoring'": r"evaluation\s*,\s*deployment\s*,\s*and\s*monitoring",
        "quoted wording 'Establish and maintain organizational policies'": r"Establish\s+and\s+maintain\s+organizational\s+policies",
    }
    out = []
    for sid, d in docs.items():
        text = "\n".join(b.text for b in d.blocks)
        parts = []
        for name, rx in pats.items():
            n = len(re.findall(rx, text, re.I))
            parts.append(f"{name}: {n}")
        out.append(f"{sid} ({d.path.name}): " + "; ".join(parts))
    out.append(
        "Interpretation aid: if the exact identifier count is 0 in the proposed rule but the title count is >0, the activity is described under a placeholder identifier (IA_AHW_XX) there; "
        "the identifier IA_AHW_4 is not assigned until the final rule. The activity description table referenced as Table F-B1 (Appendix 2) is not present as text in either file (see section 8)."
    )
    return out


def extraction_problems(docs, prop, fin, pdfs, dup_notes) -> list[str]:
    out: list[str] = []
    for sid, d in docs.items():
        s = d.stats
        out.append(f"{sid}: {s['graphic_placeholders']} '[GRAPHIC] [TIFF OMITTED]' placeholders = image-only content (tables/figures) absent from text.")
        # appendix regions
        blocks = d.blocks
        starts = [b for b in blocks if b.kind == "text" and re.match(r"^Appendix\s+\d+\s*(?:--|:)", b.lines[0])]
        if not starts:
            out.append(f"{sid}: no 'Appendix N--' heading found in the text; appendices (incl. Appendix 2 improvement-activity tables) appear not to be part of this text version.")
        for b in starts:
            nxt = next((x for x in blocks[b.idx + 1 :] if x.kind == "text" and re.match(r"^Appendix\s+\d+\s*(?:--|:)", x.lines[0])), None)
            end = nxt.idx if nxt else len(blocks)
            reg = blocks[b.idx + 1 : end]
            g = sum(1 for x in reg if x.kind == "graphic")
            t = sum(1 for x in reg if x.kind == "text")
            out.append(f"{sid}: '{b.lines[0].strip()}' (p. {b.page_start}, line {b.line_start}) is followed by {g} graphic placeholder(s) and {t} text block(s) before the next appendix/end.")
        # long runs of consecutive image-only placeholders (tables/appendices converted to images)
        run: list = []
        runs: list[list] = []
        for b in blocks:
            if b.kind == "graphic":
                run.append(b)
            else:
                if len(run) >= 10:
                    runs.append(run)
                run = []
        if len(run) >= 10:
            runs.append(run)
        for r in runs:
            prev = blocks[r[0].idx - 1]
            out.append(
                f"{sid}: run of {len(r)} consecutive [GRAPHIC] placeholders, pp. {r[0].page_start}-{r[-1].page_end}, raw lines {r[0].line_start}-{r[-1].line_start}; "
                f"preceding text: {' '.join(prev.lines)[:90].strip()!r}. Content of these pages (tables/figures/appendices; exact nature not determinable from the text) is NOT in the extracted text."
            )
        refs = sorted({m for b in blocks if b.kind == "text" for m in re.findall(r"Table F-B\d", b.text)})
        if refs:
            out.append(f"{sid}: text references {', '.join(refs)} (Appendix 2 activity tables); table bodies are not present as text.")
        if s["non_ascii_chars"] == 0:
            out.append(f"{sid}: no non-ASCII characters; typographic characters were transliterated by the publisher (e.g. ``quotes'', '--' for dashes, '\\71\\' footnote markers). Phrases like 'AI--enabled' therefore contain a double hyphen in the source.")
        if s["page_marker_gaps"]:
            out.append(f"{sid}: page-marker sequence gaps: {s['page_marker_gaps'][:10]}")
        else:
            out.append(f"{sid}: page markers are contiguous ({s['page_first']}-{s['page_last']}); no pages missing from the text.")
        out.append(f"{sid}: Cloudflare e-mail obfuscation anchors were stripped (no effect on candidate passages). Pseudo-tags such as <bullet> and <SUP> were retained in text.")
        near = [p["passage_id"] for p in (prop if sid.endswith("_P") else fin) if any(n.startswith("TEXT_LOSS_RISK") for n in p["notes"])]
        out.append(f"{sid}: {len(near)} candidate passage(s) lie within 2 blocks of a [GRAPHIC] placeholder: {', '.join(near[:30])}{' ...' if len(near) > 30 else ''}")
    out.append("Heading detection (section_heading/subsection_heading) is regex-based on enumerators (I., A., 1., a., (1), (i)); unnumbered headings are not detected, so heading fields may be stale or blank. Verify against the page.")
    out.append("Passage boundaries are derived from indentation-based paragraph detection; a paragraph whose first line is not indented, or a heading that follows a line not ending in punctuation, may be merged with its neighbor.")
    for n in dup_notes:
        out.append("Duplicate/alternate file: " + n["note"])
    if pdfs:
        out.append("PDF counterparts present in workspace and not used: " + ", ".join(pdfs) + ". Whether their text layer contains the Appendix 2 tables was not assessed by this pipeline.")
    return out


def print_summary(qc, prop, fin, atomic) -> None:
    print("\n=== SUMMARY ===")
    for k, lab in (("P", "proposed"), ("F", "final")):
        q = qc[k]
        print(f"{lab}: keyword matches={q['kw_hits']} (anchor {q['anchor_hits']}, context {q['context_hits']}); seed blocks={q['seed_blocks']}; passages={q['passages']}")
        print("   by type:", q["by_type"])
        print("   by tier:", q["by_tier"])
    print("unique candidate passages:", len(prop) + len(fin))
    print("draft atomic requirements:", len(atomic))
    print("relationships:", qc["rel_counts"])
    print("zero-hit terms:", [t["name"] for t in qc["terms"] if t["P"] == 0 or t["F"] == 0])


if __name__ == "__main__":
    raise SystemExit(main())
