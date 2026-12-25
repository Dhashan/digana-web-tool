"""Check every number in the Product selection, Data dictionary, Interview vs data, RQ4 results and Band
sensitivity tabs against the committed outputs.

Table blocks are compared cell by cell with the output table they were copied from (parsed structurally, so
'1.06 (0.95–1.22), 9 of 11' gives four checks). Free-text cells (titles, notes, readings) use the same fact
search as check_runs.py, with explicit decisions in tabs_decisions.py where the automatic rule can't decide.
Usage: python check_tabs.py NBTEXT_NOW OUT.csv [--review]"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

from check_runs import IDENT, bound_of, mask, status_b
from facts import build
from runs_candidates import candidates, home_files, index
from sheet_lib import ROOT, TABS, col_letter, load_tab, sha256, status_for, tokens
from tabs_decisions import CONTEXT_CELLS, DECISIONS

T = ROOT / "results/tables"
HOME = {"product_selection": ["05", "07", "08"], "data_dictionary": ["01", "02", "03"], "interview_vs_data": ["06"],
        "rq4_results": ["09", "10", "11"], "band_sensitivity": ["15", "16"]}
rows_out = []


def tab(name):
    return pd.read_csv(T / name)


def num(s):
    return float(s.replace("−", "-").replace(",", "").replace("+", "").rstrip("%"))


def dp_of(s):
    s = s.rstrip("%")
    return len(s.split(".")[1]) if "." in s else 0


def emit(stem, row, col, claim, written, value, source, loc, note="", status=None, dp=None):
    if status is None:
        if isinstance(value, str) or isinstance(written, str) and not re.search(r"\d", written):
            status = "MATCH" if str(value).strip().lower() == str(written).strip().lower() else "MISMATCH"
        else:
            status = status_for(value, num(written), dp_of(written) if dp is None else dp)
    rows_out.append(dict(tab=TABS[stem], sheet_row=row, column=col, claim=claim, number=written, source=source,
                         location=loc, output_value=value if not isinstance(value, float) else round(value, 6),
                         status=status, note=note))


# ---------------------------------------------------------------- free text
class Text:
    def __init__(self, facts):
        self.facts = facts

    def check(self, stem, row, col, text, home):
        seen = {}
        for tok in tokens(mask(text)):
            start, end, written, val, dp, pct = tok
            seen[written] = seen.get(written, 0) + 1
            key = f"{stem} R{row} {col} {written}#{seen[written]}"
            claim = text[max(0, start - 60):min(len(text), end + 25)].replace("\n", " ")
            d = DECISIONS.get(key)
            rec = dict(tab=TABS[stem], sheet_row=row, column=col, claim=claim, number=written, token=key)
            if d is None and start == 0 and text[end:end + 2] == ". ":
                d = ("CONTEXT", "", "", "", "list or section number")
            ctx_cell = d is None and (f"{stem} R{row} {col}" in CONTEXT_CELLS or f"{stem} R{row}" in CONTEXT_CELLS)
            if d is None or d[0] == "FACT":
                pick = d[1] if d else None
                cands = candidates(self.facts, text, tok, home, k=25, pick=pick)
                if not pick and cands and cands[0][0] < 4:
                    cands = []
                if not cands:
                    rec.update(status="REVIEW", source="", location="", output_value="", note="no automatic match")
                else:
                    f = cands[0][1]
                    v = f.value * 100 if (pct and not _same(f.value, val, dp)) else f.value
                    b = bound_of(text, start)
                    if b and bound_of(f.text, f.text.find(f.written)) == b:
                        b = None
                    rec.update(status=status_b(v, val, dp, b), source=f.source, location=f.loc, output_value=f.written,
                               note=(d[2] if d and len(d) > 2 else ""), evidence=f.text)
            elif d[0] == "CALC":
                value, source, location = d[1]()
                rec.update(status=status_b(value, val, dp, bound_of(text, start)), source=source, location=location,
                           output_value=str(value), note=d[2] if len(d) > 2 else "derived from the table, not printed")
            else:
                _, source, location, value, note = (list(d) + [""] * 5)[:5]
                rec.update(status=d[0], source=source, location=location, output_value=value, note=note)
            if ctx_cell:
                found = rec["status"] in ("MATCH", "ROUNDING")
                rec["note"] = ("design setting or definition, confirmed in the output at this location" if found else
                               "design setting or definition (heading/label), not a result")
                if not found:
                    rec.update(source="", location="", output_value="", evidence="")
                rec["status"] = "CONTEXT"
            rows_out.append(rec)


def _same(a, b, dp):
    from sheet_lib import same_at_precision
    return same_at_precision(a, b, dp)


def homes(stem):
    out = set()
    for nb in HOME[stem]:
        out |= home_files(nb)
    return out


# ---------------------------------------------------------------- Interview vs data
NB06 = "notebooks/06_interview_vs_data.ipynb (printed output)"
NBTEXT = None  # set by main()


def printed_claims(products):
    """Index values as notebook 06 prints them in its claim table: 'YES +21.6% 3/3' for C1, C2, C3, C4, C2b."""
    lines = (Path(NBTEXT) / "06_interview_vs_data.txt").read_text(encoding="utf-8").splitlines()
    out = {}
    pat = re.compile(r"(YES|NO) ([+−\-]\d+\.\d)% \d/3")
    for p in products:
        for ln in lines:
            if ln.strip().startswith(p + " ") and len(pat.findall(ln)) == 5:
                vals = [float(v.replace("−", "-")) for _, v in pat.findall(ln)]
                out[p] = dict(zip(["C1", "C2", "C3", "C4", "C2b"], vals))
                break
        assert p in out, p
    return out
def interview(cells_by_row, text):
    stem, src = "interview_vs_data", "results/tables/interview_vs_data.csv"
    t = tab("interview_vs_data.csv").set_index("product_id")
    ps = tab("product_seasonality.csv").set_index("product_id")
    global PRINTED
    PRINTED = printed_claims(t.index)
    claim_cols = {2: "C1", 3: "C2", 4: "C2b", 5: "C3", 6: "C4"}
    cell_re = re.compile(r"^(YES|NO)(?: \(([+−\-]\d+\.\d)\))?(\*)?(?: \((\d)/(\d)\))?$")
    for row in range(6, 30):
        c = cells_by_row[row]
        p = c[0]
        r = t.loc[p]
        emit(stem, row, "B", c[1], c[1], r["section"], src, f"product {p}, column section")
        for j, cl in claim_cols.items():
            m = cell_re.match(c[j])
            assert m, (row, c[j])
            res, idx, star, k, n = m.groups()
            col, loc = col_letter(j), f"product {p}, column {cl}_"
            emit(stem, row, col, c[j], res, r[f"{cl}_result"], src, loc + "result")
            if idx:
                pv = PRINTED[p][cl]
                emit(stem, row, col, c[j], idx, pv, NB06, f"cell nb06 claim table, row {p}, {cl} index",
                     note=f"interview_vs_data.csv {cl}_index_pct = {r[f'{cl}_index_pct']} (2 decimals, so half-way cases like x.x5 can't be rounded from it); the notebook prints 1 decimal from full precision")
            sens = r[f"{cl}_sensitivity"]
            emit(stem, row, col, c[j], "*" if star else "(no *)", "*" if sens == "threshold-dependent" else "(no *)", src,
                 loc + f"sensitivity = {sens}", note="* = threshold-dependent (answer changes at 3% or 10%)")
            if k:
                emit(stem, row, col, c[j], k, r[f"{cl}_years_met"], src, loc + "years_met", note=f"of {n} years")
            elif res == "YES":
                emit(stem, row, col, c[j], "3", r[f"{cl}_years_met"], src, loc + "years_met",
                     note="no (k/3) written, so met in 3 of 3 years")
        emit(stem, row, "H", c[7], c[7], r["n_claims_supported"], src, f"product {p}, column n_claims_supported")
        lab = c[8].split()[0] if c[8] else ""
        lab = "not seasonal" if c[8].startswith("not seasonal") else lab
        emit(stem, row, "I", c[8], lab, r["seasonal_reliability_nb05"], src, f"product {p}, column seasonal_reliability_nb05")
        if p == "Set Yoghurt Flavoured 80 g":
            emit(stem, row, "I", c[8], "stable", ps.loc[p, "seasonal_reliability_excl_events"], "results/tables/product_seasonality.csv",
                 f"product {p}, column seasonal_reliability_excl_events", note="label without the injected events (nb05 @ 573cec1)")
        for tokn in tokens(mask(c[8])):
            emit(stem, row, "I", c[8], tokn[2], ps.loc[p, "Fs_s35_excl_events" if "without" in c[8] or "stable without" in c[8] else "Fs_s35"],
                 "results/tables/product_seasonality.csv",
                 f"product {p}, column {'Fs_s35_excl_events' if 'without' in c[8] else 'Fs_s35'}")
        if len(c) > 9 and c[9]:
            text.check(stem, row, "J", c[9], homes(stem))
    # summary block
    sec_rows = {33: "UHT Milk", 34: "Sterilised Milk", 35: "Yoghurt", 36: "Processed Cheese", 37: "Ice Cream", 38: None}
    for row, sec in sec_rows.items():
        c = cells_by_row[row]
        sub = t if sec is None else t[t["section"] == sec]
        emit(stem, row, "B", c[1], c[1], len(sub), src, f"count of products{'' if sec is None else ' with section ' + sec}",
             note="counted from the table")
        for j, cl in {2: "C1", 3: "C2", 4: "C2b", 5: "C3", 6: "C4"}.items():
            emit(stem, row, col_letter(j), c[j], c[j], int((sub[f"{cl}_result"] == "YES").sum()), src,
                 f"count of {cl}_result == YES{'' if sec is None else ' in ' + sec}", note="counted from the table")
    for row in (1, 2, 3, 41, 42, 43, 44, 45):
        for j, cell in enumerate(cells_by_row.get(row, [])):
            if cell and (row < 40 or j > 0):
                text.check(stem, row, col_letter(j), cell, homes(stem))


# ---------------------------------------------------------------- RQ4 results
def rq4(cells_by_row, text):
    stem = "rq4_results"
    w = tab("rq4_results_table.csv")
    lng = tab("rq4_results_table_long.csv")
    rv = tab("reference_versions_summary.csv").set_index("version")
    src, srcl = "results/tables/rq4_results_table.csv", "results/tables/rq4_results_table_long.csv"
    rmap = {"25 lb": ("25 lb", "V2a"), "5% steps": ("5% steps", "V2b")}
    for row in (6, 7):
        c = cells_by_row[row]
        rnd, v = rmap[c[0]]
        r = w[w["rounding"] == rnd].iloc[0]
        emit(stem, row, "C", c[2], c[2], r["rounding_all_mean_pct"], src, f"rounding {rnd}, column rounding_all_mean_pct")
        emit(stem, row, "D", c[3], c[3], r["rounding_all_max_pct"], src, f"rounding {rnd}, column rounding_all_max_pct")
        emit(stem, row, "E", c[4], c[4], rv.loc[v, "distinct_recorded"], "results/tables/reference_versions_summary.csv",
             f"version {v} (full series), column distinct_recorded")
    pair = re.compile(r"^([−\-]?\d\.\d\d)(?: \(([−\-]?\d\.\d\d)–([−\-]?\d\.\d\d)\))?, (\d+) of (\d+)$")
    blocks = {2: "a_short", 3: "b_round_long", 4: "c_round_short", 5: "d_combined"}
    for row in range(11, 19):
        c = cells_by_row[row]
        model, rnd = c[0].replace("Seasonal naive", "seasonal naive"), c[1]
        r = w[(w["model"] == model) & (w["rounding"] == rnd)]
        assert len(r) == 1, (model, rnd)
        r = r.iloc[0]
        for j, b in blocks.items():
            m = pair.match(c[j])
            assert m, (row, c[j])
            med, lo, hi, k, n = m.groups()
            col, loc = col_letter(j), f"{model}, {rnd}, column {b}_"
            emit(stem, row, col, c[j], med, r[f"{b}_mase_ratio_median"], src, loc + "mase_ratio_median")
            if lo:
                emit(stem, row, col, c[j], lo, r[f"{b}_mase_ratio_min"], src, loc + "mase_ratio_min")
                emit(stem, row, col, c[j], hi, r[f"{b}_mase_ratio_max"], src, loc + "mase_ratio_max")
            else:
                emit(stem, row, col, c[j], med, r[f"{b}_mase_ratio_min"], src, loc + "mase_ratio_min", note="no range written: min = max = median")
                emit(stem, row, col, c[j], med, r[f"{b}_mase_ratio_max"], src, loc + "mase_ratio_max", note="no range written: min = max = median")
            emit(stem, row, col, c[j], k, r[f"{b}_n_worse_mase"], src, loc + "n_worse_mase")
            emit(stem, row, col, c[j], n, r[f"{b}_n_windows"], src, loc + "n_windows")
    for row in range(23, 31):
        c = cells_by_row[row]
        model, rnd = c[0].replace("Seasonal naive", "seasonal naive"), c[1]
        r = w[(w["model"] == model) & (w["rounding"] == rnd)].iloc[0]
        loc = f"{model}, {rnd}, column "
        emit(stem, row, "C", c[2], c[2], r["e_amplification_median"], src, loc + "e_amplification_median")
        f_rows = lng[(lng["step"] == "2f") & (lng["model"] == model) & (lng["statistic"] == "amplification_median")]
        if "both roundings" in c[3]:
            lo, hi = re.findall(r"\d\.\d\d", c[3])
            vals = sorted(f_rows["value"].tolist())
            emit(stem, row, "D", c[3], lo, vals[0], srcl, f"step 2f, {model}, amplification_median (lower of short-V2a, short-V2b)")
            emit(stem, row, "D", c[3], hi, vals[1], srcl, f"step 2f, {model}, amplification_median (higher of short-V2a, short-V2b)")
        else:
            cond = "short-V2a" if rnd == "25 lb" else "short-V2b"
            emit(stem, row, "D", c[3], c[3], f_rows[f_rows["condition"] == cond]["value"].iloc[0], srcl,
                 f"step 2f, {model}, {cond}, amplification_median")
        emit(stem, row, "E", c[4], c[4], r["short_rounded_p95_abs_pct"], src, loc + "short_rounded_p95_abs_pct")
        emit(stem, row, "F", c[5], c[5], r["short_rounded_band_margin_points"], src, loc + "short_rounded_band_margin_points")
        emit(stem, row, "G", c[6], c[6], r["verdict"], src, loc + "verdict")
    band = lng[lng["step"] == "3 band"]
    noise = lng[lng["step"] == "3 recording noise"]
    fc = pd.read_csv(T / "forecasts_rq4.csv")
    for row in (35, 36):
        c = cells_by_row[row]
        rnd, v = rmap[c[0]]
        emit(stem, row, "B", c[1], c[1], noise[(noise["condition"] == f"short-{v}") & (noise["statistic"] == "ratio_noise_upper_bound_pct")]["value"].iloc[0],
             srcl, f"step 3 recording noise, short-{v}, ratio_noise_upper_bound_pct")
        k, n = re.findall(r"[\d,]+", c[2])
        emit(stem, row, "C", c[2], k, int(band[band["statistic"] == "n_outside_band"]["value"].sum()), srcl,
             "step 3 band, sum of n_outside_band over all models and conditions")
        rq = fc[fc["condition"].str.match(r"(long|short)-") & fc["model"].isin(["seasonal naive", "SARIMA", "HW-selected", "Prophet"])]
        emit(stem, row, "C", c[2], n, len(rq), "results/tables/forecasts_rq4.csv",
             "rows of the 4 RQ4 models in the 6 long/short conditions (6 × 4 × 12 windows × 12 months)",
             note="also stated in docs/rq4_results.md ('None of the 3,456 forecasts')")
        mx = band[band["statistic"] == "max_abs_pct"]
        top = mx.loc[mx["value"].idxmax()]
        emit(stem, row, "D", c[3], c[3], top["value"], srcl, f"step 3 band, largest max_abs_pct over all conditions ({top['model']}, {top['condition']})",
             note="'all conditions' = every model and condition, so the same value on both rows")
    for row in (1, 2, 5, 9, 10, 19, 21, 22, 31, 34, 39, 40, 41, 42, 43, 44):
        for j, cell in enumerate(cells_by_row.get(row, [])):
            if cell:
                text.check(stem, row, col_letter(j), cell, homes(stem))


# ---------------------------------------------------------------- Band sensitivity
def band(cells_by_row, text):
    stem, src = "band_sensitivity", "results/tables/band_sensitivity.csv"
    t = tab("band_sensitivity.csv")
    s = tab("band_separation.csv")
    mmap = [("Against sales, 2023–2025", "sales, 2023–2025"), ("Against sales, 2025 only", "sales, 2025"),
            ("Against HW forecast", "forecast HW, 2025"), ("Against best-model forecast", "forecast best, 2025")]

    def method_of(a):
        return next(m for k, m in mmap if a.startswith(k))
    for row in range(6, 18):
        c = cells_by_row[row]
        m = method_of(c[0])
        b = int(c[1].strip("±%"))
        r = t[(t["method"] == m) & (t["band_pct"] == b)].iloc[0]
        loc = f"method '{m}', band_pct {b}, column "
        ne, npm = re.findall(r"\((\d+) events, ([\d,]+) product-months\)", c[0])[0]
        emit(stem, row, "A", c[0], ne, r["n_events"], src, loc + "n_events")
        emit(stem, row, "A", c[0], npm, r["n_product_months"], src, loc + "n_product_months")
        k, n = c[2].split(" of ")
        emit(stem, row, "C", c[2], k, r["events_caught"], src, loc + "events_caught")
        emit(stem, row, "C", c[2], n, r["n_events"], src, loc + "n_events")
        emit(stem, row, "D", c[3], c[3], r["false_alarms"], src, loc + "false_alarms")
        emit(stem, row, "E", c[4], c[4], r["false_alarms_per_100"], src, loc + "false_alarms_per_100")
        ov, un = re.findall(r"\d+", c[5])
        emit(stem, row, "F", c[5], ov, r["false_alarms_over"], src, loc + "false_alarms_over",
             note=f"the header says 'Flags over / under', but these are the false alarms' split; flags_over = {r['flags_over']} (with caught events)")
        emit(stem, row, "F", c[5], un, r["false_alarms_under"], src, loc + "false_alarms_under")
        emit(stem, row, "G", c[6], c[6], r["false_alarms_without_sterilised"], src, loc + "false_alarms_without_sterilised")
        if c[7] == "–":
            emit(stem, row, "H", c[7], "0", r["most_false_alarms_n"], src, loc + "most_false_alarms_n", note="'–' = no false alarms")
        else:
            nn = re.findall(r"\((\d+)(?: each)?\)", c[7])[0]
            emit(stem, row, "H", c[7], nn, r["most_false_alarms_n"], src, loc + f"most_false_alarms_n ({r['most_false_alarms_product']})",
                 note="product names abbreviated in the sheet")
            names = [x.strip() for x in r["most_false_alarms_product"].split(";")]
            short = [x.strip() for x in re.sub(r"\(\d+(?: each)?\)", "", c[7]).split(",")]
            ok = len(names) == len(short) and all(any(w.split()[0].replace("(Choc)", "(Chocolate)") in nm for nm in names) for w in short)
            emit(stem, row, "H", c[7], "; ".join(short), "; ".join(names), src, loc + "most_false_alarms_product",
                 status="MATCH" if ok else "MISMATCH", note="names compared by first word and count")
    smap = {22: "sales, 2023–2025", 23: "sales, 2025", 24: "forecast HW, 2025", 25: "forecast best, 2025"}
    ssrc = "results/tables/band_separation.csv"
    for row, m in smap.items():
        c = cells_by_row[row]
        r = s[s["method"] == m].iloc[0]
        loc = f"method '{m}', column "
        emit(stem, row, "B", c[1], c[1], r["smallest_event_ratio"], ssrc, loc + "smallest_event_ratio")
        emit(stem, row, "C", c[2], c[2], r["smallest_event_deviation_pct"], ssrc, loc + "smallest_event_deviation_pct")
        emit(stem, row, "D", c[3], c[3], r["largest_other_deviation_pct"], ssrc, loc + "largest_other_deviation_pct")
        if c[4] == "none":
            emit(stem, row, "E", c[4], "none", "none" if not r["separable"] else "separable", ssrc, loc + "separable = False")
        else:
            lo, hi = re.findall(r"\d+\.\d", c[4])
            emit(stem, row, "E", c[4], lo, r["band_from_pct"], ssrc, loc + "band_from_pct")
            emit(stem, row, "E", c[4], hi, r["band_below_pct"], ssrc, loc + "band_below_pct")
        g = re.findall(r"[−\-]?\d+\.\d", c[5])[0]
        emit(stem, row, "F", c[5], g, r["gap_points"], ssrc, loc + "gap_points")
        emit(stem, row, "F", c[5], "clear gap" if "clear" in c[5] else "overlap", "clear gap" if r["separable"] else "overlap", ssrc, loc + "separable")
    for row in (1, 2, 5, 18, 20, 21, 27, 28, 29, 30, 31, 33, 34, 35, 36, 37, 38):
        for j, cell in enumerate(cells_by_row.get(row, [])):
            if cell and not (row in (34, 35, 36, 37) and j == 0 and cell.isdigit()):
                text.check(stem, row, col_letter(j), cell, homes(stem))


# ---------------------------------------------------------------- Product selection
def product(cells_by_row, text):
    stem = "product_selection"
    ps = tab("product_seasonality.csv").set_index("product_id")
    rd = tab("recommended_differencing.csv").set_index("product_id")
    rw = tab("ratio_waste_summary.csv").set_index("product_id")
    rank = ps["mean_monthly_sales"].rank(ascending=False).astype(int)
    pss, rds, rws = "results/tables/product_seasonality.csv", "results/tables/recommended_differencing.csv", "results/tables/ratio_waste_summary.csv"
    ev = pd.read_excel(ROOT / "data/raw/Digana_Events_2023-2025.xlsx", sheet_name="Events")
    ev["product_id"] = ev["Product"] + " " + ev["Size"]
    ev["when"] = ev["Month"].str[:3] + " " + ev["Year"].astype(str)
    for row in range(13, 19):
        c = cells_by_row[row]
        p = c[0]
        emit(stem, row, "B", c[1], c[1], ps.loc[p, "section"], pss, f"product {p}, column section")
        mean, rk = re.match(r"([\d,]+) \((\d+)\)", c[2]).groups()
        emit(stem, row, "C", c[2], mean, ps.loc[p, "mean_monthly_sales"], pss, f"product {p}, column mean_monthly_sales")
        emit(stem, row, "C", c[2], rk, int(rank[p]), pss, "rank of mean_monthly_sales among 24 (1 = highest)", note="rank computed from the table")
        fs = re.findall(r"\d\.\d+", c[3])
        emit(stem, row, "D", c[3], fs[0], ps.loc[p, "Fs_s35"], pss, f"product {p}, column Fs_s35 (with events)")
        if len(fs) > 1:
            emit(stem, row, "D", c[3], fs[1], rd.loc[p, "Fs"], rds, f"product {p}, column Fs (notebook 08: injected events replaced)",
                 note=f"header says nb05/08; notebook 05's events-excluded Fs (Fs_s35_excl_events) is {ps.loc[p, 'Fs_s35_excl_events']}")
        amp = re.findall(r"~(\d+)%", c[3])
        if amp:
            rows_out.append(dict(tab=TABS[stem], sheet_row=row, column="D", claim=c[3], number=f"~{amp[0]}%"))
            text_tok = f"~{amp[0]}%"
            # amplitude: decided in tabs_decisions (key below)
            d = DECISIONS[f"{stem} R{row} D {amp[0]}%#1"]
            value, source, location = d[1]()
            rows_out[-1].update(status="ROUNDING" if round(value) == int(amp[0]) else "MISMATCH", source=source, location=location,
                                output_value=round(value, 2), note=d[2])
        emit(stem, row, "E", c[4], c[4], ps.loc[p, "seasonal_reliability_excl_events"], pss, f"product {p}, column seasonal_reliability_excl_events",
             note=f"label with the events (seasonal_reliability) = {ps.loc[p, 'seasonal_reliability']}")
        if "14 days" in c[5]:
            text.check(stem, row, "F", c[5], homes(stem))
        mine = ev[ev["product_id"] == p]
        want = ", ".join(mine["when"]) if len(mine) else "none"
        got = re.sub(r" \(.*\)", "", c[6])
        emit(stem, row, "G", c[6], got, want, "data/raw/Digana_Events_2023-2025.xlsx", f"Events sheet, rows for {p}")
        emit(stem, row, "H", c[7], c[7].replace(",", ", "), "; ".join(rd.loc[p, "candidate_orders"].split("; ")) if isinstance(rd.loc[p, "candidate_orders"], str) else "",
             rds, f"product {p}, column candidate_orders")
        wr = re.findall(r"\d+\.\d+", c[8])
        clean = pd.read_csv(ROOT / "data/processed/digana_monthly_clean.csv")
        cp = clean[clean["product_id"] == p]
        pooled = 100 * cp["waste_units"].sum() / cp["net_products"].sum()
        emit(stem, row, "I", c[8], wr[0], rw.loc[p, "mean_waste_rate_pct"], rws, f"product {p}, column mean_waste_rate_pct",
             note=f"pooled rate (total waste ÷ total net production, not saved in any output) = {pooled:.3f}")
        if len(wr) > 1:
            emit(stem, row, "I", c[8], wr[1], rw.loc[p, "mean_waste_rate_excl_expired_pct"], rws, f"product {p}, column mean_waste_rate_excl_expired_pct")
        rows_out.append(dict(tab=TABS[stem], sheet_row=row, column="J", claim=c[9], number=c[9], status="CONTEXT", source="", location="",
                             output_value="", note="criteria the researcher judged met (no number to check)"))
        text.check(stem, row, "K", c[10], homes(stem))
    for row in (1, 2, 5, 6, 7, 8, 9, 10, 21, 22, 23, 24):
        for j, cell in enumerate(cells_by_row.get(row, [])):
            if cell and not re.fullmatch(r"K\d", cell):
                text.check(stem, row, col_letter(j), cell, homes(stem))


# ---------------------------------------------------------------- Data dictionary
def dictionary(cells_by_row, text):
    stem = "data_dictionary"
    clean_rel = "data/processed/digana_monthly_clean.csv"
    df = pd.read_csv(ROOT / clean_rel)
    c3 = cells_by_row[3][0]
    emit(stem, 3, "A", c3, "864", len(df), clean_rel, "row count")
    emit(stem, 3, "A", c3, "24", df["product_id"].nunique(), clean_rel, "distinct product_id")
    emit(stem, 3, "A", c3, "36", df["date"].nunique(), clean_rel, "distinct date")
    emit(stem, 3, "A", c3, "0c698f87063026d2c955747e823fe9b11ea6307e0c1de10a2d8cb8df143976ce", sha256(clean_rel), clean_rel, "SHA-256 of the file")
    emit(stem, 3, "A", c3, "2023-01-01 to 2025-12-01", f"{df['date'].min()} to {df['date'].max()}", clean_rel, "min and max of date")
    for row in range(8, 27):
        c = cells_by_row[row]
        col, rng, miss = c[0], c[4], c[5]
        s = df[col]
        loc = f"column {col}"
        m = re.fullmatch(r"([\d,.]+) to ([\d,.]+)", rng)
        if m:
            lo, hi = m.groups()
            emit(stem, row, "E", rng, lo, float(s.min()), clean_rel, loc + ", minimum")
            emit(stem, row, "E", rng, hi, float(s.max()), clean_rel, loc + ", maximum")
        elif re.match(r"\d+ distinct values", rng):
            emit(stem, row, "E", rng, rng.split()[0], s.nunique(), clean_rel, loc + ", distinct values")
        elif col == "date":
            emit(stem, row, "E", rng, "36", s.nunique(), clean_rel, loc + ", distinct values")
            emit(stem, row, "E", rng, "1st of each month", "1st of each month" if (pd.to_datetime(s).dt.day == 1).all() else "not all 1st",
                 clean_rel, loc + ", day of month")
        elif col == "month":
            emit(stem, row, "E", rng, "12", s.nunique(), clean_rel, loc + ", distinct values")
        else:
            want = rng.strip('"')
            got = ", ".join(sorted(s.dropna().astype(str).unique()))
            emit(stem, row, "E", rng, want, got, clean_rel, loc + ", distinct values")
        nmiss = int(s.isna().sum())
        if miss == "none":
            emit(stem, row, "F", miss, "0", nmiss, clean_rel, loc + ", missing values", note="'none' = 0 missing")
        else:
            n_rows, n_prod = re.findall(r"(\d+) rows \((\d+)", miss)[0] if "(18" in miss else (re.findall(r"(\d+) rows", miss)[0], None)
            emit(stem, row, "F", miss, n_rows, nmiss, clean_rel, loc + ", missing values")
            emit(stem, row, "F", miss, "18", df.loc[s.isna(), "product_id"].nunique(), clean_rel, loc + ", products with missing values")
            emit(stem, row, "F", miss, "never 0", "never 0" if not (s == 0).any() else "has 0", clean_rel, loc + ", zeros")
        text.check(stem, row, "G", c[6], homes(stem))
        text.check(stem, row, "B", c[1], homes(stem))
    for row in (1, 2, 4, 5, 29, 30, 31, 32, 33):
        for j, cell in enumerate(cells_by_row.get(row, [])):
            if cell and not (j == 0 and cell.isdigit()):
                text.check(stem, row, col_letter(j), cell, homes(stem))
    for tokn in tokens(mask(c3)):
        if tokn[2] not in ("864", "24", "36"):
            raise ValueError(tokn)


def main(now_dir, out_path, review=False):
    global NBTEXT
    NBTEXT = now_dir
    import os
    os.environ["NBTEXT_NOW"] = now_dir
    text = Text(index(build(now_dir)))
    for stem, fn in [("product_selection", product), ("data_dictionary", dictionary), ("interview_vs_data", interview),
                     ("rq4_results", rq4), ("band_sensitivity", band)]:
        fn(load_tab(stem), text)
    fields = ["tab", "sheet_row", "column", "token", "claim", "number", "source", "location", "output_value", "status", "note", "evidence"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows_out)
    print(Counter(r["status"] for r in rows_out))
    print(Counter((r["tab"], r["status"]) for r in rows_out))
    if review:
        for r in rows_out:
            if "token" in r or r["status"] not in ("MATCH",):
                print(f"{r.get('token', r['tab'] + ' R' + str(r['sheet_row']) + ' ' + r['column'])} «{r['number']}» {r['status']} …{str(r['claim'])[:60]} | ={r['output_value']} {r['source'].split('/')[-1][:24]} {str(r['location'])[:30]} :: {r.get('evidence', r['note'])[:90]}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--review" in sys.argv)
