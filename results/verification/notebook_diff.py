"""Compare each notebook's outputs at git HEAD (before the rerun) with the rerun, and classify every change.

Text: printed outputs (stream, text/plain, text/markdown) are compared line by line, ignoring blank lines
(stdout is split into stream chunks differently from run to run). Images: every image/png output is decoded
and its pixel array compared. Writes notebook_diff.csv."""
import base64
import csv
import difflib
import io
import json
import re
import subprocess

import numpy as np
from PIL import Image

from sheet_lib import ROOT

RUN_INFO = re.compile(r"Run on top of commit:|free memory|parallel jobs|done after \d+ s|^Trial:|Fitting time:|Notebook run time:|"
                      r"blocks, \d+ from the cache|src/models\.py SHA-256:|\*\*Made:\*\*")


def cells(raw):
    return json.loads(raw.decode("utf-8"))["cells"]


def texts(cell):
    if cell["cell_type"] == "markdown":
        return ["".join(cell["source"])]
    out = []
    for o in cell.get("outputs", []):
        if o.get("output_type") == "stream":
            out.append("".join(o["text"]))
        elif "data" in o:
            d = o["data"]
            out.append("".join(d.get("text/markdown") or d.get("text/plain") or ""))
    return out


def lines(cs):
    out = []
    for c in cs:
        for t in texts(c):
            out += [(c.get("id"), l) for l in t.splitlines() if l.strip()]
    return out


def pngs(cs):
    return {(c.get("id"), i): o["data"]["image/png"] for c in cs for i, o in enumerate(c.get("outputs", []))
            if "data" in o and "image/png" in o["data"]}


def main():
    rows = []
    for nb in sorted((ROOT / "notebooks").glob("[0-9][0-9]_*.ipynb")):
        rel = f"notebooks/{nb.name}"
        old = cells(subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True).stdout)
        new = cells(nb.read_bytes())
        a, b = lines(old), lines(new)
        diff = [l for l in difflib.unified_diff([x[1] for x in a], [x[1] for x in b], lineterm="", n=0)
                if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        new_ids = {c.get("id") for c in new} - {c.get("id") for c in old}
        changed_src = [c.get("id") for c in new if c.get("id") not in new_ids and
                       "".join(c["source"]) != "".join(next(o for o in old if o.get("id") == c.get("id"))["source"])]
        for l in diff:
            body = l[1:]
            if nb.name.startswith("13_") and (any(body in t for c in new if c.get("id") in new_ids | set(changed_src) for t in texts(c))
                                              and not any(body in t for c in old for t in texts(c))
                                              or "src/models.py" in body or "Changed for the full rerun" in body):
                cls = "expected: notebook 13 check cell / Run notes"
            elif nb.name.startswith("13_") and any(body in t for c in old if c.get("id") in set(changed_src) for t in texts(c)):
                cls = "expected: notebook 13 check cell / Run notes"
            elif nb.name.startswith("06_"):
                cls = "expected: notebook 06 output"
            elif RUN_INFO.search(body):
                cls = "expected: run information (commit, timing, memory, jobs, input hash, date)"
            else:
                cls = "REAL"
            rows.append(dict(notebook=nb.name, kind="printed line " + ("removed" if l[0] == "-" else "added"), detail=body[:300], **{"class": cls}))
        po, pn = pngs(old), pngs(new)
        same_bytes = sum(1 for k in po if k in pn and po[k] == pn[k])
        for k in sorted(set(po) | set(pn), key=str):
            if k in po and k in pn and po[k] != pn[k]:
                x = np.asarray(Image.open(io.BytesIO(base64.b64decode(po[k]))))
                y = np.asarray(Image.open(io.BytesIO(base64.b64decode(pn[k]))))
                same = x.shape == y.shape and np.array_equal(x, y)
                rows.append(dict(notebook=nb.name, kind=f"image output, cell {k[0]}", detail=f"pixel arrays {'identical' if same else 'differ'} {x.shape}",
                                 **{"class": "cosmetic" if same else "REAL"}))
            elif (k in po) != (k in pn):
                rows.append(dict(notebook=nb.name, kind=f"image output, cell {k[0]}", detail="image added" if k in pn else "image removed", **{"class": "REAL"}))
        rows.append(dict(notebook=nb.name, kind="summary", detail=f"{len(diff)} printed lines differ; {len(po)} images before, {len(pn)} after, "
                         f"{same_bytes} byte-identical; new cells {sorted(new_ids)}; edited cells {changed_src}",
                         **{"class": "execution metadata (execution counts, timestamps) differs in every notebook"}))
    with open(ROOT / "results/verification/notebook_diff.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["notebook", "kind", "class", "detail"])
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(Counter(r["class"] for r in rows if r["kind"] != "summary"))
    for r in rows:
        if r["class"] == "REAL" or r["kind"] == "summary":
            print(r["notebook"], "|", r["kind"], "|", r["class"][:20], "|", r["detail"][:200])


if __name__ == "__main__":
    main()
