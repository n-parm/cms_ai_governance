"""Download the MIPS verification regulations as in force on the study cutoff date, then extract their text.

    python src/download_regulations.py              # download missing files, verify hashes, write text
    python src/download_regulations.py --no-network # only verify existing files and write text

Sources: eCFR point-in-time renderer for 2026-11-09 (the study cutoff date), 42 CFR Part 414 Subpart O:
  * 414.1390 Data validation and auditing (selective audit, 45-day data sharing, primary-source documents,
    certification, 6-year record retention)
  * 414.1360 Data submission criteria for the improvement activities performance category (attestation)
Raw HTML fragments go to regulations/raw/ and are pinned to the SHA-256 recorded on 2026-12-02 (two downloads gave
identical bytes). Plain text goes to regulations/text/. Standard library only. A raw file whose hash differs from the
pin is reported and never overwritten. Exit code 1 on any missing file or mismatch.
"""
from __future__ import annotations

import hashlib
import html
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "regulations" / "raw"
TEXT = ROOT / "regulations" / "text"
DATE = "2026-11-09"
URL = "https://www.ecfr.gov/api/renderer/v1/content/enhanced/{date}/title-42?part=414&section={sec}"

# section, filename stem, sha256 of the raw HTML fragment pinned 2026-12-02
FILES = [
    ("414.1390", "42cfr414.1390_2026-11-09", "c35c7e0e800e397460c03aa2fd50d468be5d5048ec5919ae5491424131a8acd6"),
    ("414.1360", "42cfr414.1360_2026-11-09", "cc1cf352bb4600e436f49364a9b92bf4669d9aafc868417efc8ea9f5e6fc43ea"),
]


def to_text(fragment: str, sec: str) -> str:
    body = fragment.split('{"origins"', 1)[0]  # drop the trailing JSON metadata block
    t = html.unescape(re.sub(r"<[^>]+>", " ", body))
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" ?\n ?", "\n", t)
    t = re.sub(r"\n{2,}", "\n", t).strip()
    t = re.sub(r"\( (\w+) \)", r"(\1)", t)  # '( a )' -> '(a)'
    t = t.replace("\u00a7", "Sec.")
    head = f"SOURCE: 42 CFR {sec}, eCFR point-in-time version as of {DATE}\nURL: {URL.format(date=DATE, sec=sec)}\n----- BEGIN TEXT -----\n"
    return head + t + "\n----- END -----\n"


def main(argv: list[str]) -> int:
    offline = "--no-network" in argv
    RAW.mkdir(parents=True, exist_ok=True)
    TEXT.mkdir(parents=True, exist_ok=True)
    bad = 0
    for sec, stem, pinned in FILES:
        raw = RAW / f"{stem}.html"
        if not raw.exists():
            if offline:
                print(f"{sec}: MISSING {raw.name} (run without --no-network)")
                bad += 1
                continue
            data = urllib.request.urlopen(urllib.request.Request(URL.format(date=DATE, sec=sec), headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"}), timeout=120).read()
            if hashlib.sha256(data).hexdigest() != pinned:
                raw.with_name(raw.name + ".new").write_bytes(data)
                print(f"{sec}: downloaded content differs from the pin; saved as {raw.name}.new, not used")
                bad += 1
                continue
            raw.write_bytes(data)
        actual = hashlib.sha256(raw.read_bytes()).hexdigest()
        if actual != pinned:
            print(f"{sec}: HASH MISMATCH (local {actual[:12]} vs pin {pinned[:12]})")
            bad += 1
            continue
        (TEXT / f"{stem}.txt").write_text(to_text(raw.read_text(encoding="utf-8"), sec), encoding="utf-8", newline="\n")
        print(f"{sec}: hash matches pin; text written")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
