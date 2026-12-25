"""Run every sheet check against the rerun outputs and write results/verification/sheet_check.csv
(plus runs_identifiers.csv: identifiers in the Runs text that are names, not quantities).
Usage: python build_sheet_check.py NBTEXT_DIR   (NBTEXT_DIR = dump_outputs.py text of the rerun notebooks;
old-commit dumps for superseded runs are created next to it as nbtext_<commit>)"""
import csv
import sys
from collections import Counter
from pathlib import Path

import check_runs
import check_tabs
from check_commits import check as check_commits
from sheet_lib import ROOT

OUT = ROOT / "results/verification"
FIELDS = ["tab", "sheet_row", "column", "claim", "number", "source", "location", "output_value", "status", "note", "evidence"]
ORDER = ["Runs", "Product selection", "Data dictionary", "Interview vs data", "RQ4 results", "Band sensitivity"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(nbtext):
    nbtext = Path(nbtext)
    tmp = OUT / "_runs_tmp.csv"
    check_runs.main(str(nbtext), str(nbtext.parent), str(tmp))   # also writes runs_identifiers.csv here
    runs = read(tmp)
    tmp.unlink()
    tabs_tmp = OUT / "_tabs_tmp.csv"
    check_tabs.main(str(nbtext), str(tabs_tmp))
    tabs = read(tabs_tmp)
    tabs_tmp.unlink()
    rows = runs + check_commits() + tabs
    for r in rows:
        r["claim"] = " ".join(str(r.get("claim", "")).split())
        r["evidence"] = " ".join(str(r.get("evidence", "") or "").split())
    rows.sort(key=lambda r: (ORDER.index(r["tab"]), int(r["sheet_row"])))
    with open(OUT / "sheet_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows;", Counter(r["status"] for r in rows))


if __name__ == "__main__":
    main(sys.argv[1])
