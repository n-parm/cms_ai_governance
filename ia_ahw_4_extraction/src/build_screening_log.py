"""Write data/framework_screening_log.csv from src/framework_screening_seed.py (standard library only)."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from framework_screening_seed import FIELDS, ROWS  # noqa: E402

out = Path(__file__).resolve().parent.parent / "data" / "framework_screening_log.csv"
out.parent.mkdir(exist_ok=True)
with out.open("w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="raise", lineterminator="\n")
    w.writeheader()
    w.writerows(ROWS)
print(f"wrote {len(ROWS)} rows to {out}")
