"""Check every number in the Runs tab (Settings, Metrics, Notes) against the outputs.

Automatic rule: take the best fact (same value at the sheet's precision) from the run's own notebook or the
files it writes, sharing at least one context word. Every token not settled that way has an explicit decision
in runs_decisions.py. Runs whose notebook changed after the run's commit are also checked against the
outputs as committed at that commit (marked 'at <commit>').
Usage: python check_runs.py NBTEXT_NOW NBTEXT_ROOT OUT.csv [--review]"""
import csv
import re
import subprocess
import sys
from pathlib import Path

from facts import build, words
from runs_candidates import COLS, RUN_NB, candidates, home_files, index
from runs_decisions import DECISIONS, RESULTS_IN_SETTINGS
from sheet_lib import ROOT, load_tab, status_for, tokens

# the run's own commit, for runs whose notebook was changed later (outputs then superseded)
RUN_REF = {3: "3eaea6a", 4: "3eaea6a", 8: "d778b35", 12: "a9886f0", 15: "7894fff", 2: "233d562"}

IDENT = re.compile(
    r"RUN-\d+|\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,64}\b|\b\d{7}\b|\d{4}-\d{2}-\d{2}|v\d+\.\d+|SHA-256|"
    r"FPP3|D-06|P1-\d+|[0-9a-f]{6,}…[0-9a-f]*|…[0-9a-f]+|notebooks? \d\d|nb ?\d\d|\b(?:19[6-7]\d|202[3-6])\b"
    r"|\d{1,2} Dec 2026|Demšar 2006|\(\d\d\)|\(\d, ?\d\)|\bh = \d+|\b[dD] = \d\b|lag-1\b|\b(?:FR|AT|RQ|RO|PQ|QQ|Q)-\d+|\bRQ\d|\bRO\d|\b\d+ ?(?:ml|L|g|kg)\b|\b25 lb\b|\(5%\)|\b5% steps"
    r"|\b(?:section|sections|§|rule|Eq\.|protocol|v1\.\d,? section) ?\d+(?:\.\d+)?(?:[–,/] ?\d+(?:\.\d+)?)*")


def ident_kind(s):
    if s.startswith("RUN-"):
        return "run ID"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}|\d{1,2} Dec 2026", s):
        return "date"
    if re.fullmatch(r"19[6-7]\d|202[3-6]", s):
        return "year"
    if re.fullmatch(r"\(\d, ?\d\)", s):
        return "order label (d, D)"
    if s.startswith(("h =", "d =", "D =", "lag-")):
        return "model label (horizon, differencing, lag)"
    if re.match(r"(FR|AT|RQ|RO|PQ|QQ|Q)-?\d", s):
        return "requirement / question name"
    if re.match(r"(section|sections|§|rule|Eq\.|protocol|v1)", s):
        return "section reference"
    if s in ("25 lb", "(5%)", "5% steps"):
        return "rounding scheme name (V2a nearest 25 lb, V2b 5% steps)"
    if re.fullmatch(r"\d+ ?(ml|L|g|kg)", s):
        return "pack size (part of a product name)"
    if s.startswith(("notebook", "nb", "(")):
        return "notebook number"
    if s in ("SHA-256", "FPP3", "D-06", "Demšar 2006") or s.startswith(("v", "P1-")):
        return "name or reference"
    return "commit or file hash"


def mask(text):
    return IDENT.sub(lambda m: "#" * len(m.group(0)), text)


def short(f):
    return f.source, f.loc


def main(now_dir, root_dir, out_path, review=False):
    facts_now = index(build(now_dir))
    facts_ref = {}
    for ref in set(RUN_REF.values()):
        d = Path(root_dir) / f"nbtext_{ref}"
        if not d.exists():
            subprocess.run([sys.executable, str(ROOT / "results/verification/dump_outputs.py"), str(d), ref], check=True)
        facts_ref[ref] = index(build(d, ref))
    runs = load_tab("runs")
    rows, idents = [], []
    for row, cells in sorted(runs.items()):
        if row == 1:
            continue
        run_id, home = cells[0], home_files(RUN_NB[row])
        for c, colname in COLS.items():
            text = cells[c]
            for m in IDENT.finditer(text):
                idents.append((run_id, row, colname, m.group(0), ident_kind(m.group(0))))
            seen = {}
            for tok in tokens(mask(text)):
                start, end, written, val, dp, pct = tok
                seen[written] = seen.get(written, 0) + 1
                key = f"R{row} {colname} {written}#{seen[written]}"
                claim = text[max(0, start - 60):min(len(text), end + 25)].replace("\n", " ")
                d = DECISIONS.get(key)
                rec = dict(tab="Runs", sheet_row=row, column=colname, run=run_id, token=key, claim=claim, number=written)
                chosen, ref_used = None, None
                if d is None or d[0] == "FACT":
                    pick = d[1] if d else None
                    order = [(None, facts_now)]
                    if row in RUN_REF:
                        order.insert(0, (RUN_REF[row], facts_ref[RUN_REF[row]]))
                    for ref, idx in order:
                        cands = candidates(idx, text, tok, home, k=25, pick=pick)
                        if not pick and cands and cands[0][0] < 4:
                            cands = []
                        if cands:
                            chosen, ref_used = cands[0][1], ref
                            break
                    if chosen is None:
                        rec.update(status="REVIEW", source="", location="", output_value="", note="no automatic match")
                    else:
                        v = chosen.value * 100 if (pct and not _same(chosen.value, val, dp)) else chosen.value
                        b = bound_of(text, start)
                        if b and bound_of(chosen.text, chosen.text.find(chosen.written)) == b:
                            b = None          # the output states the same bound
                        st = status_b(v, val, dp, b)
                        rec.update(status=st, source=chosen.source + (f" @ {ref_used}" if ref_used else ""),
                                   location=chosen.loc, output_value=chosen.written,
                                   note=(d[2] if d and len(d) > 2 else "") + (f"; output as committed at {ref_used} (notebook changed later)" if ref_used else ""))
                        rec["evidence"] = chosen.text
                elif d[0] == "CALC":
                    value, source, location = d[1]()
                    rec.update(status=status_b(value, val, dp, bound_of(text, start)), source=source, location=location, output_value=str(value),
                               note=(d[2] if len(d) > 2 else "derived from the table, not printed"))
                elif d[0] in ("CONTEXT", "NOT FOUND", "MISMATCH", "MATCH", "ROUNDING"):
                    _, source, location, value, note = (list(d) + [""] * 5)[:5]
                    rec.update(status=d[0], source=source, location=location, output_value=value, note=note)
                else:
                    raise ValueError(key)
                if colname == "Settings" and (d is None or d[0] == "FACT") and key not in RESULTS_IN_SETTINGS:
                    found = rec["status"] in ("MATCH", "ROUNDING")
                    rec["note"] = ("design setting, confirmed in the output at this location" if found else
                                   "design setting, not confirmed in the printed output")
                    if not found:
                        rec.update(source="", location="", output_value="", evidence="")
                    rec["status"] = "CONTEXT"
                rows.append(rec)
    fields = ["tab", "sheet_row", "column", "run", "token", "claim", "number", "source", "location", "output_value", "status", "note", "evidence"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    with open(Path(out_path).with_name("runs_identifiers.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "sheet_row", "column", "identifier", "kind"])
        w.writerows(idents)
    from collections import Counter
    print(Counter(r["status"] for r in rows), len(idents), "identifiers")
    if review:
        for r in rows:
            print(f"{r['token']} «{r['number']}» {r['status']} …{r['claim'][:70]} | ={r['output_value']} {r['source'].split('/')[-1][:22]} {r['location'][:28]} :: {r.get('evidence', r['note'])[:100]}")


def bound_of(text, start):
    """'<', '≤', '>' or '≥' written just before the number (e.g. 'p < 0.001'), else None."""
    left = text[max(0, start - 3):start].strip()
    return left[-1] if left and left[-1] in "<≤>≥" else None


def status_b(value, sheet_value, dp, bound):
    from decimal import Decimal
    if bound and value is not None:
        v, b = Decimal(str(value)), Decimal(str(sheet_value))
        ok = {"<": v < b, "≤": v <= b, ">": v > b, "≥": v >= b}[bound]
        return "MATCH" if ok else "MISMATCH"
    return status_for(value, sheet_value, dp)


def _n(s):
    return s.replace(",", "").replace("−", "-").lstrip("+").rstrip("%")


def _same(a, b, dp):
    from sheet_lib import same_at_precision
    return same_at_precision(a, b, dp)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], "--review" in sys.argv)
