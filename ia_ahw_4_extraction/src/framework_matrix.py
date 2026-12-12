"""Build the framework-to-control extraction table and the control-by-framework matrix.

Reads the curated rows in framework_seed.py, checks that every quote occurs in the downloaded framework
text (frameworks/text/*.txt; comparison ignores case, whitespace, hyphens and apostrophe style),
and writes:
  data/framework_control_extraction.csv   one row per (framework, control) evidence item
  data/control_matrix.csv                 control x family matrix (no CMS column)
Run:  python src/framework_matrix.py
Standard library only. Raw framework downloads in frameworks/raw are never modified.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from framework_seed import CONTROLS, FRAMEWORKS, ROWS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "frameworks" / "text"
DATA = ROOT / "data"


def key(s: str) -> str:
    s = s.lower()
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u2013", "-").replace("\u2014", "-")
    s = s.replace("\u00a0", " ")
    return re.sub(r"[\s\-']+", "", s)


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    DATA.mkdir(exist_ok=True)
    fw = {f[0]: f for f in FRAMEWORKS}
    ctl = {c[0]: c for c in CONTROLS}
    texts = {}
    for fid, _fam, _short, _ver, stem in FRAMEWORKS:
        texts[fid] = key((TEXT / f"{stem}.txt").read_text(encoding="utf-8", errors="ignore"))

    problems = []
    ext = []
    for i, (fid, loc, quote, cid, actor, strength) in enumerate(ROWS, 1):
        if fid not in fw or cid not in ctl or actor not in {"deployer", "shared", "developer"} or strength not in {"strong", "weak"}:
            problems.append(f"bad row {i}: {fid} {cid} {actor} {strength}")
            continue
        found = key(quote) in texts[fid]
        if not found:
            problems.append(f"quote NOT FOUND row {i} {fid} {loc} {cid}: {quote[:90]!r}")
        ext.append({
            "extraction_id": f"EXT-{i:03d}", "framework_id": fid, "family": fw[fid][1], "framework": fw[fid][2],
            "source_location": loc, "source_quote_verbatim": quote, "quote_verified_in_text": "yes" if found else "NO",
            "control_id": cid, "control_name": ctl[cid][1], "actor": actor, "strength": strength,
            "manual_review_status": "unreviewed",
        })
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  ", p)
        return 1

    write_csv(DATA / "framework_control_extraction.csv", ext, [
        "extraction_id", "framework_id", "family", "framework", "source_location", "source_quote_verbatim",
        "quote_verified_in_text", "control_id", "control_name", "actor", "strength", "manual_review_status"])

    families = []
    for f in FRAMEWORKS:
        if f[1] not in families:
            families.append(f[1])
    cell = defaultdict(lambda: {"primary": False, "weak": False, "dev": False})
    for r in ext:
        c = cell[(r["control_id"], r["family"])]
        if r["strength"] == "strong" and r["actor"] in ("deployer", "shared"):
            c["primary"] = True
        elif r["strength"] == "strong":
            c["dev"] = True
        else:
            c["weak"] = True

    out = []
    for cid, name, definition, domain in CONTROLS:
        row = {"control_id": cid, "control": name, "definition": definition, "nearest_protocol_domain": domain}
        prim = lenient = 0
        for fam in families:
            c = cell[(cid, fam)]
            row[fam] = 1 if c["primary"] else 0
            prim += row[fam]
            if c["primary"] or c["weak"] or c["dev"]:
                lenient += 1
            note = []
            if not c["primary"] and c["dev"]:
                note.append("developer-only")
            if not c["primary"] and c["weak"]:
                note.append("weak-only")
            row[fam + "_note"] = "; ".join(note)
        row["families_primary"] = prim
        row["families_incl_weak_or_developer"] = lenient
        out.append(row)
    fields = ["control_id", "control", "definition", "nearest_protocol_domain"]
    for fam in families:
        fields += [fam, fam + "_note"]
    fields += ["families_primary", "families_incl_weak_or_developer"]
    write_csv(DATA / "control_matrix.csv", out, fields)

    print(f"extraction rows: {len(ext)} (all quotes verified)")
    print(f"{'ctl':4} {'control':46} " + " ".join(f"{f[:9]:>9}" for f in families) + "  prim lenient")
    for r in out:
        print(f"{r['control_id']:4} {r['control'][:46]:46} " + " ".join(f"{r[f]!s:>9}" for f in families) + f"  {r['families_primary']:>4} {r['families_incl_weak_or_developer']:>7}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
