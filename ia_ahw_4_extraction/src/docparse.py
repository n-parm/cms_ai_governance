"""Source identification, hashing, and parsing of Federal Register plain-text HTML.

The GPO "Federal Register" HTML files are a single <pre> element of hard-wrapped
plain text. Paragraphs begin with an indented line; page boundaries are marked with
"[[Page N]]" lines; images/tables that were not converted to text appear as
"[GRAPHIC] [TIFF OMITTED] ..." placeholders.

Transformations applied to the raw lines (and ONLY these):
  1. <a ...>/</a> and <span ...>/</span> tags are removed (anchor text is kept).
  2. HTML character entities are decoded (html.unescape).
  3. "[[Page N]]" marker lines and blank lines are not copied into passage text
     (page numbers are recorded as metadata instead).
All other characters, line breaks, indentation, pseudo-tags such as <bullet>, and
typographic conventions (``quotes'', "--") are preserved exactly.
"""
from __future__ import annotations

import hashlib
import html
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from config import SOURCES

log = logging.getLogger("docparse")

PAGE_RE = re.compile(r"^\[\[Page (\d+)\]\]$")
GRAPHIC_RE = re.compile(r"^\s*\[GRAPHIC\]")
RULE_RE = re.compile(r"^-{20,}\s*$")
TAG_RE = re.compile(r"</?(?:a|span)\b[^>]*>", re.I)
ROLE_RES = [
    ("comment", re.compile(r"^\s*Comments?\s*:")),
    ("response", re.compile(r"^\s*Responses?\s*:")),
    ("after", re.compile(r"^\s*After consideration of (?:the )?public comments")),
]
HEADING_PATTERNS = [
    (1, re.compile(r"^[IVX]+\.\s+\S")),
    (2, re.compile(r"^[A-Z]\.\s+\S")),
    (3, re.compile(r"^\d+\.\s+\S")),
    (4, re.compile(r"^[a-z]\.\s+\S")),
    (5, re.compile(r"^\(\d+\)\s+\S")),
    (6, re.compile(r"^\([a-z]{1,4}\)\s+\S")),
]
APPENDIX_RE = re.compile(r"^Appendix\s+\d+\s*(?:--|:)")
TERMINATORS = (".", ":", ";", "?", ")", "'", '"', "!")


# ---------------------------------------------------------------------------
@dataclass
class Block:
    idx: int
    kind: str  # "text" | "graphic"
    lines: list[str]
    raw_lines: list[int]  # 1-based line numbers in the raw file, parallel to lines
    page_start: int | None
    page_end: int | None
    marker_inside: bool = False
    heading_level: int | None = None
    role: str | None = None
    section_heading: str = ""
    subsection_heading: str = ""

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    @property
    def line_start(self) -> int:
        return self.raw_lines[0]

    @property
    def line_end(self) -> int:
        return self.raw_lines[-1]


@dataclass
class SourceDoc:
    source_id: str
    stage: str
    path: Path
    meta: dict
    blocks: list[Block] = field(default_factory=list)
    page_markers: list[tuple[int, int]] = field(default_factory=list)  # (raw line, page)
    stats: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_encoding(raw: bytes) -> tuple[str, str]:
    """Return (encoding_label, method). No third-party detector is used (stdlib only)."""
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig", "BOM present"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16", "BOM present"
    try:
        raw.decode("ascii")
        return "ascii", "strict ascii decode succeeded (also valid utf-8); no meta charset in file"
    except UnicodeDecodeError:
        pass
    try:
        raw.decode("utf-8")
        return "utf-8", "strict utf-8 decode succeeded"
    except UnicodeDecodeError:
        return "cp1252 (assumed)", "utf-8 strict decode FAILED; fell back to cp1252 with errors='replace'"


def decode_bytes(raw: bytes, enc: str) -> str:
    if enc.startswith("cp1252"):
        return raw.decode("cp1252", errors="replace")
    return raw.decode(enc)


def identify_sources(input_dir: Path) -> tuple[dict[str, Path], list[dict]]:
    """Find the proposed/final rule files by CONTENT signature, not just by filename."""
    candidates: dict[str, list[tuple[int, Path]]] = {sid: [] for sid in SOURCES}
    notes: list[dict] = []
    for p in sorted(input_dir.iterdir(), key=lambda x: x.name.lower()):
        if not p.is_file() or p.suffix.lower() not in {".html", ".htm"}:
            continue
        head = p.read_bytes()[:30000].decode("utf-8", errors="replace")
        m = re.search(r"\[(CMS-\d+-[PF])\]", head)
        if not m or "[FR Doc No" not in head:
            continue
        code = m.group(1)
        for sid, cfg in SOURCES.items():
            if cfg["file_code"] == code:
                # preference: filename names the stage (proposed/final), then a Federal Register <title>
                stage_word = SOURCES[sid]["stage"]
                score = (2 if re.search(rf"\b{stage_word}\b", p.name, re.I) else 0) + (1 if re.search(r"<title>\s*Federal Register,", head) else 0)
                candidates[sid].append((score, p))
    chosen: dict[str, Path] = {}
    for sid, lst in candidates.items():
        if not lst:
            raise FileNotFoundError(f"No file with file code {SOURCES[sid]['file_code']} found in {input_dir}")
        lst.sort(key=lambda t: (-t[0], t[1].name.lower()))
        chosen[sid] = lst[0][1]
        for _, other in lst[1:]:
            msg = (
                f"{sid}: additional file with the same file code present: {other.name} "
                f"(sha256 {sha256_of(other)[:12]}...). Not used; chosen file is {lst[0][1].name}."
            )
            log.warning(msg)
            notes.append({"source_id": sid, "note": msg})
    return chosen, notes


# ---------------------------------------------------------------------------
def clean_line(raw: str) -> str:
    return html.unescape(TAG_RE.sub("", raw))


def _heading_level(first: str, joined: str, stack: dict[int, str]) -> int | None:
    if first.startswith(" "):
        return None
    if APPENDIX_RE.match(first):
        return 1
    if len(joined) > 250 or joined.rstrip().endswith("."):
        return None
    for lvl, rx in HEADING_PATTERNS:
        if rx.match(first):
            if lvl == 1 and re.match(r"^[IVX]\.", first):
                # single-letter roman numerals collide with lettered subsections (H./I., U./V., W./X.)
                if stack.get(2, "")[:2] in {"H.", "U.", "W."}:
                    return 2
            return lvl
    return None


def _heading_starts_new_block(c: str) -> bool:
    if c.startswith(" "):
        return False
    return any(rx.match(c) for _, rx in HEADING_PATTERNS) or bool(APPENDIX_RE.match(c))


def parse_source(source_id: str, path: Path) -> SourceDoc:
    raw = path.read_bytes()
    enc, enc_method = detect_encoding(raw)
    text = decode_bytes(raw, enc)
    crlf = text.count("\r\n")
    lines = text.split("\n")
    total_lines = len(lines)

    start = next((i for i, l in enumerate(lines) if "<pre>" in l), None)
    end = next((i for i, l in enumerate(lines) if "</pre>" in l), None)
    if start is None or end is None:
        raise ValueError(f"{path.name}: <pre> block not found; unsupported format")

    blocks: list[Block] = []
    page_markers: list[tuple[int, int]] = []
    cur: Block | None = None
    page: int | None = None
    prev_text_line = ""
    blank_count = 0
    n_graphic = 0

    def close():
        nonlocal cur
        if cur is not None:
            blocks.append(cur)
            cur = None

    for i in range(start, end + 1):
        rawline = lines[i].rstrip("\r")
        if i == start:
            rawline = rawline.split("<pre>", 1)[1]
        if i == end:
            rawline = rawline.split("</pre>", 1)[0]
        c = clean_line(rawline)
        lineno = i + 1
        m = PAGE_RE.match(c.strip())
        if m:
            page = int(m.group(1))
            page_markers.append((lineno, page))
            if cur is not None:
                cur.marker_inside = True
            continue
        if c.strip() == "":
            blank_count += 1
            continue
        if RULE_RE.match(c.strip()):
            # horizontal rule lines are source text: keep them as their own block so passages stay exact
            close()
            blocks.append(Block(len(blocks), "text", [c], [lineno], page, page))
            prev_text_line = ""
            continue
        if GRAPHIC_RE.match(c):
            close()
            blocks.append(Block(len(blocks), "graphic", [c], [lineno], page, page))
            n_graphic += 1
            prev_text_line = ""
            continue
        # a heading-like line starts a new block when the previous line ended a sentence OR
        # when the open block is itself a (wrapped) heading, so stacked headings stay separate
        cur_is_heading_like = (
            cur is not None
            and not cur.lines[0].startswith(" ")
            and _heading_starts_new_block(cur.lines[0])
            and not " ".join(cur.lines).rstrip().endswith(".")
            and len(" ".join(cur.lines)) <= 250
        )
        new_block = (
            cur is None
            or c.startswith("  ")
            or (_heading_starts_new_block(c) and (prev_text_line.rstrip().endswith(TERMINATORS) or cur_is_heading_like))
        )
        if new_block:
            close()
            cur = Block(len(blocks), "text", [c], [lineno], page, page)
        else:
            cur.lines.append(c)
            cur.raw_lines.append(lineno)
            cur.page_end = page
        prev_text_line = c
    close()

    # re-index (graphic blocks were appended directly)
    for k, b in enumerate(blocks):
        b.idx = k

    # roles + headings + heading path
    stack: dict[int, str] = {}
    for b in blocks:
        if b.kind == "text":
            for role, rx in ROLE_RES:
                if rx.match(b.lines[0]):
                    b.role = role
                    break
            joined = " ".join(l.strip() for l in b.lines)
            lvl = _heading_level(b.lines[0], joined, stack) if b.role is None else None
            if lvl is not None:
                b.heading_level = lvl
                for k in [k for k in stack if k >= lvl]:
                    del stack[k]
                stack[lvl] = joined
        b.section_heading = " > ".join(stack[k] for k in sorted(stack) if k <= 2)
        b.subsection_heading = " > ".join(stack[k] for k in sorted(stack) if k >= 3)

    meta = extract_metadata(lines[start : start + 140])
    meta.update(
        {
            "encoding": enc,
            "encoding_method": enc_method,
            "line_ending": "CRLF" if crlf > total_lines / 2 else "LF",
            "total_lines": total_lines,
            "size_bytes": len(raw),
        }
    )
    pages = [p for _, p in page_markers]
    gaps = [(a, b) for a, b in zip(pages, pages[1:]) if b != a + 1]
    stats = {
        "blank_lines_skipped": blank_count,
        "graphic_placeholders": n_graphic,
        "page_marker_count": len(page_markers),
        "page_first": pages[0] if pages else None,
        "page_last": pages[-1] if pages else None,
        "page_marker_gaps": gaps,
        "non_ascii_chars": sum(1 for ch in text if ord(ch) > 127),
        "text_blocks": sum(1 for b in blocks if b.kind == "text"),
        "heading_blocks": sum(1 for b in blocks if b.heading_level),
    }
    if gaps:
        log.warning("%s: page-marker sequence has gaps: %s", source_id, gaps[:10])
    return SourceDoc(source_id, SOURCES[source_id]["stage"], path, meta, blocks, page_markers, stats)


def extract_metadata(head_lines: list[str]) -> dict:
    """Bibliographic metadata taken ONLY from text in the document header; blank if absent."""
    txt = "\n".join(clean_line(l.rstrip("\r")) for l in head_lines)
    meta = {k: "" for k in ["fr_volume", "fr_number", "publication_date", "fr_doc_no", "fr_page_range", "cms_file_code", "rin", "official_title", "docket_id_in_text", "action_line"]}
    m = re.search(r"\[Federal Register Volume (\d+), Number (\d+) \((\w+), (\w+ \d+, \d{4})\)\]", txt)
    if m:
        meta["fr_volume"], meta["fr_number"] = m.group(1), m.group(2)
        try:
            meta["publication_date"] = datetime.strptime(m.group(4), "%B %d, %Y").date().isoformat()
        except ValueError:
            meta["publication_date"] = ""
    m = re.search(r"\[FR Doc No: ([\d-]+)\]", txt)
    if m:
        meta["fr_doc_no"] = m.group(1)
    m = re.search(r"\[Pages ([\d-]+)\]", txt)
    if m:
        meta["fr_page_range"] = m.group(1)
    m = re.search(r"\[(CMS-\d+-[PF])\]", txt)
    if m:
        meta["cms_file_code"] = m.group(1)
    m = re.search(r"RIN (\d{4}-[A-Z0-9]+)", txt)
    if m:
        meta["rin"] = m.group(1)
    m = re.search(r"RIN [^\n]*\n(.*?)\nAGENCY:", txt, re.S)
    if m:
        meta["official_title"] = re.sub(r"\s+", " ", m.group(1)).strip()
    m = re.search(r"ACTION:\s*([^\n]+)", txt)
    if m:
        meta["action_line"] = m.group(1).strip()
    m = re.search(r"regulations\.gov/docket/(CMS-\d{4}-\d+)", txt)
    if m:
        meta["docket_id_in_text"] = m.group(1)
    return meta
