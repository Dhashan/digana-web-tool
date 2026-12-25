"""For every number in the Runs tab's Settings, Metrics and Notes, list the best-matching facts in the outputs.
Output is a review aid (candidates); the decisions are in runs_claims.py."""
import json
import re
import sys
from pathlib import Path

from facts import build, words
from sheet_lib import ROOT, load_tab, same_at_precision, tokens

RUN_NB = {2: "01", 3: "02", 4: "03", 5: "02", 6: "03", 7: "04", 8: "05", 9: "06", 10: "07", 11: "08", 12: "09",
          13: "10", 14: "11", 15: "12", 16: "13", 17: "14", 18: "15", 19: "16", 20: "17", 21: "18"}
COLS = {5: "Settings", 6: "Metrics", 7: "Notes"}
MASK = re.compile(r"RUN-\d+|\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,64}\b|\b\d{7}\b|\d{4}-\d{2}-\d{2}|v\d+\.\d+|"
                  r"FPP3|D-06|P1-\d+|[0-9a-f]{6,}…[0-9a-f]*|…[0-9a-f]+")


def home_files(nb):
    """Files a notebook names in its own source (tables and docs it writes or reads)."""
    path = next((ROOT / "notebooks").glob(f"{nb}_*.ipynb"))
    src = "".join("".join(c["source"]) for c in json.loads(path.read_text(encoding="utf-8"))["cells"])
    names = set(re.findall(r"[\w\-]+\.(?:csv|md)", src))
    return {path.name} | names


def masked(text):
    return MASK.sub(lambda m: "#" * len(m.group(0)), text)


def index(facts):
    """Facts by floor(value) and floor(100 × value), so a lookup only scans values within ±1."""
    import math
    by1, by100 = {}, {}
    for f in facts:
        x = float(f.value)
        by1.setdefault(math.floor(x), []).append(f)
        by100.setdefault(math.floor(x * 100), []).append(f)
    return by1, by100


def candidates(idx, text, tok, home, k=3, pick=None):
    import math
    start, end, written, val, dp, pct = tok
    ctx = words(text[max(0, start - 70):start]) | words(text[end:end + 25])
    by1, by100 = idx
    x = math.floor(float(val))
    pool = [f for d in (-1, 0, 1) for f in by1.get(x + d, [])]
    if pct:
        pool += [f for d in (-1, 0, 1) for f in by100.get(x + d, [])]
    if pick:
        pool = [f for f in pool if pick in f"{f.source} {f.loc} {f.text}"]
    out = []
    for f in pool:
        if not same_at_precision(f.value, val, dp) and not (pct and same_at_precision(f.value * 100, val, dp)):
            continue
        score = len(ctx & f.ctx) + (3 if any(h in f.source for h in home) else 0)
        exact = f.written.replace(",", "") == written.replace(",", "").rstrip("%").replace("−", "-")
        out.append((score + (0.5 if exact else 0), f))
    out.sort(key=lambda x: -x[0])
    return out[:k]


if __name__ == "__main__":
    nbtext = sys.argv[1]
    facts = index(build(nbtext))
    runs = load_tab("runs")
    lines = []
    for row, cells in sorted(runs.items()):
        if row == 1:
            continue
        home = home_files(RUN_NB[row])
        for c, name in COLS.items():
            text = cells[c]
            for i, tok in enumerate(tokens(masked(text))):
                s, e = tok[0], tok[1]
                cands = candidates(facts, text, tok, home)
                left = text[max(0, s - 45):s].replace("\n", " ")
                cand_txt = " || ".join(f"[{sc:.1f}] {f.source.split('/')[-1]} {f.loc[:60]} :: {f.text[:90]}" for sc, f in cands)
                lines.append(f"R{row} {name} #{i} «{tok[2]}» …{left}| {cand_txt or 'NO CANDIDATE'}")
    Path(sys.argv[2]).write_text("\n".join(lines), encoding="utf-8")
    print(len(lines), "tokens")
