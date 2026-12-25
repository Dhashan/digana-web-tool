"""Compare hashes_before.csv and hashes_after.csv; classify every new, missing or changed file.

expected : notebook 06's outputs; the two docs lines a rerun rewrites by design (the "Made:" date in
           docs/data_dictionary.md, the "Run on top of commit" line in docs/rq4_design.md)
cosmetic : bytes differ but the content is the same: PNG with identical pixel arrays, CSV identical after
           reading with pandas
REAL     : any other content change (before/after values listed)
The 'before' content is read from git HEAD (the tree was clean when hashes_before.csv was taken)."""
import csv
import difflib
import io
import subprocess
import sys

import numpy as np
import pandas as pd
from PIL import Image

from sheet_lib import ROOT

NB06_OUTPUTS = {"results/tables/interview_vs_data.csv"}   # notebook 06 saves no figures
EXPECTED_DOC_LINES = {"docs/data_dictionary.md": "- **Made:**", "docs/rq4_design.md": "| Run on top of commit |"}


def read(path):
    with open(ROOT / "results/verification" / path, encoding="utf-8") as f:
        return {r["path"]: r for r in csv.DictReader(f)}


def head_bytes(path):
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True).stdout


def classify(path):
    old, new = head_bytes(path), (ROOT / path).read_bytes()
    if path in NB06_OUTPUTS:
        return "expected", "notebook 06 output"
    if path.endswith(".png"):
        a, b = np.asarray(Image.open(io.BytesIO(old))), np.asarray(Image.open(io.BytesIO(new)))
        if a.shape == b.shape and np.array_equal(a, b):
            return "cosmetic", f"pixel arrays identical {a.shape}; only metadata bytes differ"
        return "REAL", f"pixels differ: shape {a.shape} vs {b.shape}, {int((a != b).sum()) if a.shape == b.shape else 'n/a'} values"
    if path.endswith(".csv"):
        a, b = pd.read_csv(io.BytesIO(old)), pd.read_csv(io.BytesIO(new))
        if a.equals(b):
            return "cosmetic", f"identical after pandas.read_csv ({a.shape[0]} rows × {a.shape[1]} columns)"
        return "REAL", "CSV content differs: " + csv_diff(a, b)
    if path.endswith(".md"):
        ol, nl = old.decode("utf-8").splitlines(), new.decode("utf-8").splitlines()
        changes = [l for l in difflib.unified_diff(ol, nl, lineterm="", n=0) if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        if path in EXPECTED_DOC_LINES and all(l[1:].startswith(EXPECTED_DOC_LINES[path]) for l in changes):
            return "expected", " / ".join(changes)
        if not changes:
            return "cosmetic", "identical text apart from line endings"
        return "REAL", " / ".join(changes[:10])
    return "REAL", "binary content differs"


def csv_diff(a, b):
    if a.shape != b.shape or list(a.columns) != list(b.columns):
        return f"shape {a.shape} → {b.shape}"
    out = []
    for c in a.columns:
        ne = ~((a[c] == b[c]) | (a[c].isna() & b[c].isna()))
        for i in a.index[ne][:5]:
            out.append(f"row {i + 2}, {c}: {a.at[i, c]} → {b.at[i, c]}")
    return "; ".join(out[:20])


def main():
    before, after = read("hashes_before.csv"), read("hashes_after.csv")
    rows = []
    for p in sorted(set(before) | set(after)):
        if p not in after:
            rows.append(dict(path=p, change="missing", sha_before=before[p]["sha256"], sha_after="", **{"class": "REAL"}, detail="file gone after rerun"))
        elif p not in before:
            rows.append(dict(path=p, change="new", sha_before="", sha_after=after[p]["sha256"], **{"class": "REAL"}, detail="file created by rerun"))
        elif before[p]["sha256"] != after[p]["sha256"]:
            cls, detail = classify(p)
            rows.append(dict(path=p, change="changed", sha_before=before[p]["sha256"], sha_after=after[p]["sha256"], **{"class": cls}, detail=detail))
    # notebooks are not in the hash set; record their changes here as well
    for nb in sorted((ROOT / "notebooks").glob("[0-9][0-9]_*.ipynb")):
        rel = f"notebooks/{nb.name}"
        rows.append(dict(path=rel, change="changed" if head_bytes(rel) != nb.read_bytes() else "unchanged",
                         sha_before="", sha_after="", **{"class": "see notebook check"}, detail=""))
    with open(ROOT / "results/verification/hash_diff.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["path", "change", "class", "sha_before", "sha_after", "detail"])
        w.writeheader()
        w.writerows([r for r in rows if not r["path"].startswith("notebooks/")])
    for r in rows:
        if not r["path"].startswith("notebooks/"):
            print(r["change"], r["class"], r["path"], "|", r["detail"][:200])
    print(len(before), "before,", len(after), "after")


if __name__ == "__main__":
    sys.exit(main())
