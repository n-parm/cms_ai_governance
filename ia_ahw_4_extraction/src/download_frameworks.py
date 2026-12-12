"""Download the external governance-framework documents.

Each file is pinned to the SHA-256 recorded on 2026-11-27 (the day the study's framework text was extracted).
Standard library only. Run from the project folder:
    python src/download_frameworks.py            # download missing files, verify hashes of all
    python src/download_frameworks.py --refresh  # re-download everything (use only to look for upstream changes)

Behaviour
  * A file that already exists with the pinned hash is left alone.
  * A file that exists with a DIFFERENT hash is reported and left alone (never silently overwritten) unless --refresh.
  * After --refresh a hash mismatch means the publisher changed the document or page. The new file is kept as
    <name>.new and the original is NOT replaced; decide manually whether the study text changed.
  * Web pages (the Duke article on PubMed Central) can change cosmetically; a mismatch there is expected over time.
    PubMed Central also returns a reCAPTCHA page after repeated automated requests; the script detects that,
    reports BLOCKED and keeps the existing file.
MANUAL file: F07 (Duke ABCDS, Economou-Zavlanos et al., JAMIA 2024, doi 10.1093/jamia/ocad221) cannot be fetched by script
(the publisher returns 403 and PubMed Central serves a bot check). Save the article PDF by hand from
https://pmc.ncbi.nlm.nih.gov/articles/PMC10873841/ as frameworks/raw/F07_duke_jamia_pmc.pdf; the script then checks its hash.
Exit code 1 if any file is missing, unreachable or mismatched.
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "frameworks" / "raw"

# framework_id, filename, url, sha256 pinned on 2026-11-27
FILES = [
    ("F01", "F01_nist_ai_rmf_1_0.pdf", "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf", "7576edb531d9848825814ee88e28b1795d3a84b435b4b797d3670eafdc4a89f1"),
    ("F02", "F02_nist_playbook.pdf", "https://airc.nist.gov/docs/AI_RMF_Playbook.pdf", "65d6101d806502875aadb0fd19a75c3a9cc9a5e9461129e9398a39192d8202d2"),
    ("F03", "F03_nist_ai_600_1.pdf", "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf", "6e73620ab6b64e90ef2c04bf0e0d6246185a2f4b1b13cab0df494496cff89b6a"),
    ("F04", "F04_jc_chai_ruaih.pdf", "https://assets.ctfassets.net/7s4afyr9pmov/5RX4XUbRg0l1JG0gwXGkTM/bea3c1949d6d8cdd8ec2ae2f82f737ad/JC-CHAI_RUAIH_Guidance.pdf", "e825d0c11c07421bc910465a4af095931663c86bd76bbcaaf1920a808a5b4457"),
    ("F05", "F05_future_ai_bmj.pdf", "https://media.tghn.org/medialibrary/2025/03/FUTURE-AI-_international_consensus_guideline_for_trustworthy_and_deployable_artificial_intelligence_in_healthcare.pdf", "1b5fcd2092ce7d495ea5da6dcb444cb7a19674ea80c769e28974372509bcb45a"),
    ("F07", "F07_duke_jamia_pmc.pdf", None, "06937040a6930267dabf1ceb527578258d6d4a352b49f777f45abde4027f6af3"),  # MANUAL: article PDF saved by the researcher; see MANUAL below
    ("F08", "F08_chai_blueprint_v1.pdf", "https://www.chai.org/api/pdf?url=//assets.ctfassets.net/7s4afyr9pmov/4AXIWGIlcrjWDaW2ueTaRS/f98e5cb2528187635895cce6ba5ec309/Blueprint_for_Trustworthy_AI.pdf", "fca0ef8e4faaf6f947859a2e99d37367123d2abc5c47d18b3de0d119a25606c7"),
    ("F09", "F09_chai_responsible_ai_guide.pdf", "https://assets.ctfassets.net/7s4afyr9pmov/6e7PrdrsNTQ5FjZ4uyRjTW/c4070131c523d4e1db26105aa51f087d/CHAI_Responsible-AI-Guide.pdf", "ef6a384b312704b11e942a1f8dfa1b1e1c0da30ed9e761e566a56f183e0305ae"),
    ("F12", "F12_who_lmm_2024.pdf", "https://iris.who.int/server/api/core/bitstreams/e9e62c65-6045-481e-bd04-20e206bc5039/content", "b85c025219cc483f1e05427290660f7c6cffc7830bf2e9f5af46e4045e011d41"),
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main(argv: list[str]) -> int:
    refresh = "--refresh" in argv
    RAW.mkdir(parents=True, exist_ok=True)
    bad = 0
    for fid, name, url, pinned in FILES:
        path = RAW / name
        if url is None:
            if not path.exists():
                print(f"{fid} {name}: MISSING, manual download required (see docstring)")
                bad += 1
            else:
                actual = sha256(path.read_bytes())
                print(f"{fid} {name}: manual file, " + ("hash matches pin" if actual == pinned else f"HASH MISMATCH (local {actual[:12]} vs pin {pinned[:12]})"))
                bad += actual != pinned
            continue
        if path.exists() and not refresh:
            actual = sha256(path.read_bytes())
            status = "OK (hash matches pin)" if actual == pinned else f"MISMATCH (local {actual[:12]} vs pin {pinned[:12]}); left unchanged"
            bad += actual != pinned
            print(f"{fid} {name}: {status}")
            continue
        try:
            data = fetch(url)
        except Exception as e:  # noqa: BLE001 - report and continue
            print(f"{fid} {name}: DOWNLOAD FAILED: {e}")
            bad += 1
            continue
        if b"recaptcha" in data[:4000].lower():
            print(f"{fid} {name}: BLOCKED by a bot check (reCAPTCHA page returned, not the document). Existing file kept; retry later or download manually.")
            bad += 1
            continue
        actual = sha256(data)
        if actual == pinned:
            if not path.exists():
                path.write_bytes(data)
            print(f"{fid} {name}: downloaded, hash matches pin")
        else:
            target = path.with_name(name + (".new" if path.exists() else ""))
            target.write_bytes(data)
            print(f"{fid} {name}: HASH CHANGED (got {actual[:12]}, pin {pinned[:12]}); saved as {target.name}")
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
