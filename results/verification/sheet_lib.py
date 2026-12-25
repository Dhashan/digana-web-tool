"""Helpers for checking the Experiment Log snapshot (docs/sheet_snapshot/) against committed outputs."""
import csv
import hashlib
import re
import subprocess
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAP = ROOT / "docs/sheet_snapshot"

TABS = {  # file stem -> tab name as in the sheet
    "runs": "Runs", "product_selection": "Product selection", "data_dictionary": "Data dictionary",
    "interview_vs_data": "Interview vs data", "rq4_results": "RQ4 results", "band_sensitivity": "Band sensitivity",
}


def load_tab(stem):
    """{sheet_row: [cell, ...]} with column letters A.. for the cells (first CSV column is the row number)."""
    rows = list(csv.reader(open(SNAP / f"{stem}.csv", encoding="utf-8")))
    return {int(r[0]): r[1:] for r in rows[1:] if r and r[0].strip().isdigit()}


def col_letter(j):
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[j]


# ---- numbers -------------------------------------------------------------
NUM_RE = re.compile(r"(?<![\w.])([−\-+]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(%?)(?![\w])")


def norm(s):
    return s.replace("−", "-").replace("–", "-").replace(",", "")


def tokens(text):
    """Every number written in a cell: (start, end, text, value, decimals, is_pct)."""
    out = []
    for m in NUM_RE.finditer(text):
        sign, whole, frac, pct = m.groups()
        val = Decimal(norm(sign + whole + (frac or "")))
        out.append((m.start(), m.end(), m.group(0), val, len(frac) - 1 if frac else 0, pct == "%"))
    return out


def same_at_precision(out_value, sheet_value, dp):
    q = Decimal(1).scaleb(-dp)
    try:
        return Decimal(str(out_value)).quantize(q, rounding=ROUND_HALF_UP) == Decimal(str(sheet_value)).quantize(q, rounding=ROUND_HALF_UP)
    except Exception:
        return False


def status_for(out_value, sheet_value, dp):
    """MATCH if the output, written at the sheet's precision, is identical and has no more digits; ROUNDING if
    it has more digits but rounds to the sheet value; else MISMATCH."""
    if out_value is None:
        return "NOT FOUND"
    ov, sv = Decimal(str(out_value)), Decimal(str(sheet_value))
    if ov == sv:
        return "MATCH"
    return "ROUNDING" if same_at_precision(ov, sv, dp) else "MISMATCH"


# ---- files ---------------------------------------------------------------
def sha256(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def commit_exists(h):
    return subprocess.run(["git", "cat-file", "-e", f"{h}^{{commit}}"], cwd=ROOT, capture_output=True).returncode == 0
