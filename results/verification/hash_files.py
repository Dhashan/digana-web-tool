"""SHA-256 of every file under data/processed, results/tables, results/figures and docs
(excluding docs/sheet_snapshot and results/verification). Usage: python hash_files.py OUT.csv"""
import csv, hashlib, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIRS = ["data/processed", "results/tables", "results/figures", "docs"]
EXCLUDE = ["docs/sheet_snapshot/", "results/verification/", "docs/verification_report.md"]

rows = []
for d in DIRS:
    for p in sorted((ROOT / d).rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if p.is_file() and not any(rel.startswith(e) for e in EXCLUDE):
            rows.append((rel, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()))
with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["path", "bytes", "sha256"]); w.writerows(rows)
print(f"{len(rows)} files hashed -> {sys.argv[1]}")
