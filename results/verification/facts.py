"""Index every number in the committed outputs as a 'fact' with its location and surrounding words.

Sources: notebook printed output (via dump_outputs.py text), docs/*.md, and results/tables/*.csv (one fact
per numeric cell, with the column name and the row's text fields as context). Large per-forecast tables are
left out: no sheet claim quotes a single forecast row."""
import csv
import io
import re
import subprocess
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sheet_lib import NUM_RE, ROOT, norm

SKIP_TABLES = {"forecasts_rolling.csv", "forecasts_rq4.csv", "forecasts_ablation.csv", "fit_log_rq1.csv",
               "fit_log_rq4.csv", "fit_log_ablation.csv", "band_decision_flags.csv", "model_ranks.csv"}
WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9]+")
STOP = {"the", "and", "for", "with", "not", "are", "all", "per", "from", "vs", "than", "but", "its", "this", "that", "only"}


def words(text):
    out = set()
    for w in WORD.findall(text.lower().replace("_", " ")):
        if len(w) >= 3 and w not in STOP:
            out.add(w[:5])         # crude stem: first 5 letters
    return out


def git_bytes(ref, rel):
    return subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=ROOT, capture_output=True).stdout


class Fact:
    __slots__ = ("source", "loc", "text", "value", "written", "ctx")

    def __init__(self, source, loc, text, value, written, ctx):
        self.source, self.loc, self.text, self.value, self.written, self.ctx = source, loc, text, value, written, ctx


def facts_from_text(source, text):
    """One fact per number in each line; context = words of the line and of the heading above it."""
    facts, cell, heading = [], "", ""
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("===== cell"):
            cell = line.split("id=")[1].split()[0] if "id=" in line else line
            continue
        if line.lstrip().startswith("#"):
            heading = line
        ctx = words(line) | words(heading)
        for m in NUM_RE.finditer(line):
            try:
                v = Decimal(norm("".join(g or "" for g in m.groups()[:3])))
            except InvalidOperation:
                continue
            loc = f"line {n}" + (f" (cell {cell})" if cell else "")
            snippet = line[max(0, m.start() - 80):m.end() + 40].strip()
            facts.append(Fact(source, loc, snippet, v, m.group(0), ctx))
    return facts


def facts_from_csv(name, raw):
    facts = []
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    if not rows:
        return facts
    head = rows[0]
    for i, r in enumerate(rows[1:], 2):
        text_fields = [f"{h}={v}" for h, v in zip(head, r) if v and not re.fullmatch(r"[−\-+]?[\d.eE+\-]+", v)]
        rowctx = words(" ".join(v for v in r if not re.fullmatch(r"[−\-+]?[\d.eE+\-]+", v or "x")))
        for h, v in zip(head, r):
            try:
                val = Decimal(v)
            except (InvalidOperation, ValueError):
                continue
            ident = "; ".join(text_fields[:4])
            facts.append(Fact(f"results/tables/{name}", f"row {i}, column {h}" + (f" [{ident}]" if ident else ""),
                              f"{h}={v}", val, v, words(h) | rowctx))
    return facts


def build(nbtext_dir, ref=None):
    """All facts. nbtext_dir holds dump_outputs.py text for the same ref (None = working tree)."""
    facts = []
    for p in sorted(Path(nbtext_dir).glob("*.txt")):
        facts += facts_from_text(f"notebooks/{p.stem}.ipynb (printed output)", p.read_text(encoding="utf-8"))
    for p in sorted((ROOT / "docs").glob("**/*.md")):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("docs/sheet_snapshot") or rel == "docs/verification_report.md":
            continue
        raw = git_bytes(ref, rel) if ref else p.read_bytes()
        if raw:
            facts += facts_from_text(rel, raw.decode("utf-8"))
    for p in sorted((ROOT / "results/tables").glob("*.csv")):
        if p.name in SKIP_TABLES:
            continue
        raw = git_bytes(ref, f"results/tables/{p.name}") if ref else p.read_bytes()
        if raw:
            facts += facts_from_csv(p.name, raw)
    return facts
