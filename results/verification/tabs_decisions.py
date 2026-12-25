"""Explicit decisions for free-text numbers in the non-Runs tabs (same format as runs_decisions.py).

Key: "<tab file stem> R<sheet row> <column letter> <number as written>#<occurrence in the cell>"."""
import pandas as pd

from sheet_lib import ROOT


def table(name):
    return pd.read_csv(ROOT / "results/tables" / name)


def amp(product, excl=True):
    """Seasonal amplitude (% of mean) of a product, with the injected events removed (nb05 STL)."""
    def f():
        t = table("product_seasonality.csv").set_index("product_id")
        return float(t.loc[product, "amplitude_pct_of_mean"]), "results/tables/product_seasonality.csv", f"product {product}, column amplitude_pct_of_mean"
    return f


DECISIONS = {
    "product_selection R13 D 10%#1": ("CALC", amp("Set Yoghurt Plain 80 g"), "amplitude_pct_of_mean (with events)"),
}


def unit_cost(product, when):
    def f():
        d = pd.read_csv(ROOT / "data/processed/digana_monthly_clean.csv")
        s = d[d["product_id"] == product]
        v = s[s["date"] < "2025-04-01"]["unit_cost_rs"].unique() if when == "before" else s[s["date"] >= "2025-04-01"]["unit_cost_rs"].unique()
        assert len(v) == 1, v
        return float(v[0]), "data/processed/digana_monthly_clean.csv", f"{product}, unit_cost_rs {when} April 2025 (one value)"
    return f


def echo(method, band, col):
    """A cell of notebook 16's printed echo-month table (cell nb16-07)."""
    def f():
        import glob
        from pathlib import Path
        import os
        NBTEXT = os.environ["NBTEXT_NOW"]
        lines = (Path(NBTEXT) / "16_band_sensitivity.txt").read_text(encoding="utf-8").splitlines()
        i = next(n for n, ln in enumerate(lines) if "echo_months" in ln and "echo_false_alarms" in ln)
        for ln in lines[i + 1:i + 13]:
            m = ln.strip()
            if m.startswith(method) and m[len(method):].split()[0] == str(band):
                parts = m[len(method):].split()
                v = {"echo_months": parts[1], "echo_false_alarms": parts[2]}[col]
                return int(v), "notebooks/16_band_sensitivity.ipynb (printed output)", f"cell nb16-07, {method}, band {band}, {col}"
        raise KeyError(method)
    return f


def iv_robust():
    t = table("interview_vs_data.csv")
    n = int(sum((t[f"{c}_sensitivity"] == "robust").sum() for c in ["C1", "C2", "C3", "C4"]))
    return n, "results/tables/interview_vs_data.csv", "count of 'robust' in C1_sensitivity..C4_sensitivity"


DECISIONS.update({
    "product_selection R13 F 14#1": ("CONTEXT", "", "", "", "shelf life of set yoghurt from the interviews (theme T5/K4); not in the data"),
    "product_selection R14 K 153#1": ("CALC", unit_cost("UHT Milk Full Cream 450 ml", "before"), "unit cost before the April 2025 price change"),
    "product_selection R14 K 136#1": ("CALC", unit_cost("UHT Milk Full Cream 450 ml", "after"), "unit cost from April 2025"),
    "product_selection R6 B 0.64#1": ("CONTEXT", "notebooks/08_stationarity.ipynb (printed output)", "line 79 (cell nb08-06)", "0.64",
                                      "selection threshold; same as notebook 08's rule 'D = 1 if Fs ≥ 0.64'"),
    "interview_vs_data R44 B 91#1": ("CALC", iv_robust, "counted from the table (the notebook prints the 6 of 120 that change)"),
    "band_sensitivity R29 B 0#1": ("CALC", echo("sales, 2025", 10, "echo_false_alarms"), "row 'Against sales' read as 2025 (3 echo months); 2023–2025 gives 0 of 5"),
    "band_sensitivity R29 B 3#1": ("CALC", echo("sales, 2025", 10, "echo_months"), "2025 scope; over 2023–2025 there are 5 echo months"),
    "band_sensitivity R30 B 2#1": ("CALC", echo("forecast HW, 2025", 10, "echo_false_alarms")),
    "band_sensitivity R30 B 3#1": ("CALC", echo("forecast HW, 2025", 10, "echo_months")),
    "band_sensitivity R31 B 1#1": ("CALC", echo("forecast best, 2025", 10, "echo_false_alarms")),
    "band_sensitivity R31 B 3#1": ("CALC", echo("forecast best, 2025", 10, "echo_months")),
})


def products():
    d = pd.read_csv(ROOT / "data/processed/digana_monthly_clean.csv")
    return d["product_id"].nunique(), "data/processed/digana_monthly_clean.csv", "distinct product_id"


def sections(only=None):
    def f():
        d = pd.read_csv(ROOT / "data/processed/digana_monthly_clean.csv")
        if only:
            d = d[d["product_id"].isin(only)]
        return d["section"].nunique(), "data/processed/digana_monthly_clean.csv", "distinct section" + (" among the 6 focus products" if only else "")
    return f


FOCUS = ["Set Yoghurt Plain 80 g", "UHT Milk Full Cream 450 ml", "Sterilised Milk Flavoured 250 ml", "Processed Cheese 100 g",
         "Ice Cup (Vanilla/Strawberry/Chocolate) 80 ml", "Mixed Berry with White Chocolate Chips Ice Cream 500 ml"]


def rank(product):
    def f():
        t = table("product_seasonality.csv").set_index("product_id")
        r = t["mean_monthly_sales"].rank(ascending=False).astype(int)
        return int(r[product]), "results/tables/product_seasonality.csv", f"rank of mean_monthly_sales for {product} (1 = highest of 24)"
    return f


def iv(product, col):
    def f():
        t = table("interview_vs_data.csv").set_index("product_id")
        return t.loc[product, col], "results/tables/interview_vs_data.csv", f"product {product}, column {col}"
    return f


def bsv(method, band, col):
    def f():
        t = table("band_sensitivity.csv")
        r = t[(t["method"] == method) & (t["band_pct"] == band)].iloc[0]
        v = r["n_events"] - r["events_caught"] if col == "missed" else r[col]
        return int(v), "results/tables/band_sensitivity.csv", f"method '{method}', band_pct {band}, " + ("n_events − events_caught" if col == "missed" else col)
    return f


def rq(fn, desc):
    def f():
        t = table("rq4_results_table.csv")
        return fn(t), "results/tables/rq4_results_table.csv", desc
    return f


FIT = ["SARIMA", "HW-selected"]

# cells (or whole rows) that are headings, definitions or design settings: their numbers are CONTEXT
CONTEXT_CELLS = {
    "interview_vs_data R1", "interview_vs_data R2", "interview_vs_data R3",
    "rq4_results R1", "rq4_results R9", "rq4_results R10", "rq4_results R19", "rq4_results R21", "rq4_results R22",
    "rq4_results R31", "rq4_results R34",
    "band_sensitivity R1", "band_sensitivity R5", "band_sensitivity R20", "band_sensitivity R21", "band_sensitivity R27",
    "band_sensitivity R28",
    "product_selection R1", "product_selection R6", "product_selection R8", "product_selection R9", "product_selection R10",
}

DECISIONS.update({
    # Product selection
    "product_selection R2 A 24#1": ("CALC", products),
    "product_selection R2 A 6#1": ("CONTEXT", "", "", "", "number of focus products chosen (the tab lists 6)"),
    "product_selection R5 B 5#1": ("CALC", sections()),
    "product_selection R7 B 5#1": ("CONTEXT", "", "", "", "selection threshold (top 5)"),
    "product_selection R7 B 24#1": ("CALC", products),
    "product_selection R21 B 5#1": ("CALC", sections(FOCUS)),
    "product_selection R23 B 5#1": ("CONTEXT", "", "", "", "selection threshold (top 5)"),
    "product_selection R23 B 1#1": ("CALC", rank("Set Yoghurt Plain 80 g")),
    "product_selection R23 B 4#1": ("CALC", rank("Ice Cup (Vanilla/Strawberry/Chocolate) 80 ml")),
    "product_selection R23 B 5#2": ("CALC", rank("UHT Milk Full Cream 450 ml")),
    "product_selection R23 B 8#1": ("CALC", rank("Sterilised Milk Flavoured 250 ml")),
    "product_selection R23 B 9#1": ("CALC", rank("Processed Cheese 100 g")),
    "product_selection R15 K 131%#1": ("FACT", "standard deviation of its month-to-month changes is 131%"),
    # Data dictionary
    "data_dictionary R20 G 14#1": ("CONTEXT", "", "", "", "date of the cost-basis data version (14 Dec 2026)"),
    "data_dictionary R21 G 14#1": ("CONTEXT", "", "", "", "date of the cost-basis data version (14 Dec 2026)"),
    "data_dictionary R22 G 14#1": ("CONTEXT", "", "", "", "date of the cost-basis data version (14 Dec 2026)"),
    "data_dictionary R23 G 14#1": ("CONTEXT", "", "", "", "date of the cost-basis data version (14 Dec 2026)"),
    "data_dictionary R4 A 153#1": ("CALC", unit_cost("UHT Milk Full Cream 450 ml", "before"), "unit cost before April 2025"),
    "data_dictionary R4 A 0.68#1": ("CONTEXT", "notebooks/02_data_quality.ipynb (printed output)", "cell f613e19f", "0.68",
                                    "value basis (design of the simulated data); confirmed in notebook 02"),
    "data_dictionary R20 B 0.68#1": ("CONTEXT", "notebooks/02_data_quality.ipynb (printed output)", "cell f613e19f", "0.68",
                                     "value basis; confirmed in notebook 02"),
    # Interview vs data
    "interview_vs_data R6 J 6.0#1": ("CALC", iv("UHT Milk Chocolate 180 ml", "C2b_rise_pp")),
    "interview_vs_data R10 J 7%#1": ("CALC", amp("Set Yoghurt Flavoured 80 g"), "amplitude_pct_of_mean (the only amplitude saved)"),
    "interview_vs_data R10 J 5%#1": ("CONTEXT", "", "", "", "claim threshold (±5%)"),
    "interview_vs_data R11 J 10%#1": ("CONTEXT", "", "", "", "sensitivity threshold (10%)"),
    "interview_vs_data R13 J 1#1": ("CALC", iv("Processed Cheese 1 kg", "C2b_years_met")),
    "interview_vs_data R13 J 3#1": ("CONTEXT", "", "", "", "number of years in the data"),
    "interview_vs_data R23 J 1#1": ("CALC", iv("Plastic Container (Chocolate) 1 L", "C2b_years_met")),
    "interview_vs_data R23 J 3#1": ("CONTEXT", "", "", "", "number of years in the data"),
    "interview_vs_data R16 J 1.9#1": ("CALC", iv("Processed Cheese 50 g", "C2b_rise_pp")),
    "interview_vs_data R43 B 5%#1": ("CONTEXT", "", "", "", "claim threshold (±5%)"),
    "interview_vs_data R43 B 10%#1": ("CONTEXT", "", "", "", "sensitivity threshold (10%)"),
    "interview_vs_data R43 B 7%#1": ("CALC", amp("Set Yoghurt Flavoured 80 g"), "amplitude_pct_of_mean"),
    "interview_vs_data R44 B 3%#1": ("CONTEXT", "", "", "", "sensitivity thresholds"),
    "interview_vs_data R44 B 5%#1": ("CONTEXT", "", "", "", "sensitivity thresholds"),
    "interview_vs_data R44 B 10%#1": ("CONTEXT", "", "", "", "sensitivity thresholds"),
    "interview_vs_data R44 B 96#1": ("FACT", "86 of the 96 answers"),
    "interview_vs_data R41 B 3#1": ("FACT", "in 3 of 3 years", "C1/C3/C4: met in 3 of 3 years (count of years_met per product)"),
    "interview_vs_data R41 B 3#2": ("CONTEXT", "", "", "", "number of years in the data"),
    # RQ4 results
    "rq4_results R5 C 12#1": ("CALC", rq(lambda t: int(t["c_round_short_n_windows"].max()), "c_round_short_n_windows (12 short windows)")),
    "rq4_results R39 A 1%#1": ("CONTEXT", "", "", "", "unit of e (per 1% rounding error)"),
    "rq4_results R39 A 1#2": ("CONTEXT", "", "", "", "reference value 1 (one-for-one)"),
    "rq4_results R39 A 7#1": ("CALC", rq(lambda t: int(t[(t.model == "SARIMA") & (t.rounding == "25 lb")]["e_amplification_n_above_1"].iloc[0]),
                                         "SARIMA, 25 lb, e_amplification_n_above_1")),
    "rq4_results R39 A 12#1": ("CALC", rq(lambda t: int(t[(t.model == "SARIMA") & (t.rounding == "25 lb")]["e_amplification_n_windows"].iloc[0]),
                                          "SARIMA, 25 lb, e_amplification_n_windows")),
    "rq4_results R39 A 0.55#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["e_amplification_median"].min(), "min of e_amplification_median, SARIMA and HW")),
    "rq4_results R39 A 1.15#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["e_amplification_median"].max(), "max of e_amplification_median, SARIMA and HW")),
    "rq4_results R40 A 0.97#1": ("CALC", rq(lambda t: t[t.model != "seasonal naive"]["a_short_mase_ratio_median"].min(), "min of a_short_mase_ratio_median, fitted models")),
    "rq4_results R40 A 1.13#1": ("CALC", rq(lambda t: t[t.model != "seasonal naive"]["a_short_mase_ratio_median"].max(), "max of a_short_mase_ratio_median, fitted models")),
    "rq4_results R40 A 13%#1": ("CALC", rq(lambda t: 100 * (t[t.model == "HW-selected"]["a_short_mase_ratio_median"].iloc[0] - 1), "HW-selected: (a_short_mase_ratio_median − 1) × 100")),
    "rq4_results R40 A 7#1": ("CALC", rq(lambda t: int(t[t.model == "HW-selected"]["a_short_n_worse_mase"].iloc[0]), "HW-selected, a_short_n_worse_mase")),
    "rq4_results R40 A 11#1": ("CALC", rq(lambda t: int(t[t.model == "HW-selected"]["a_short_n_windows"].iloc[0]), "HW-selected, a_short_n_windows")),
    "rq4_results R40 A 1.91#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["d_combined_mase_ratio_median"].min(), "min of d_combined_mase_ratio_median, SARIMA and HW")),
    "rq4_results R40 A 2.32#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["d_combined_mase_ratio_median"].max(), "max of d_combined_mase_ratio_median, SARIMA and HW")),
    "rq4_results R41 A 95%#1": ("CONTEXT", "", "", "", "definition of P95"),
    "rq4_results R41 A 3.8#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["short_rounded_p95_abs_pct"].min(), "min of short_rounded_p95_abs_pct, SARIMA and HW")),
    "rq4_results R41 A 4.6%#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["short_rounded_p95_abs_pct"].max(), "max of short_rounded_p95_abs_pct, SARIMA and HW")),
    "rq4_results R41 A 5#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["short_rounded_band_margin_points"].min(), "min of short_rounded_band_margin_points, SARIMA and HW")),
    "rq4_results R41 A 6#1": ("CALC", rq(lambda t: t[t.model.isin(FIT)]["short_rounded_band_margin_points"].max(), "max of short_rounded_band_margin_points, SARIMA and HW")),
    "rq4_results R41 A 10%#1": ("CONTEXT", "", "", "", "FR-24 band"),
    "rq4_results R41 A 10%#2": ("CONTEXT", "", "", "", "FR-24 band"),
    "rq4_results R42 A 0.90#1": ("CONTEXT", "", "", "", "FR-24 band limits"),
    "rq4_results R42 A 1.10#1": ("CONTEXT", "", "", "", "FR-24 band limits"),
    "rq4_results R44 A 10%#1": ("CONTEXT", "", "", "", "FR-24 band"),
    # Band sensitivity
    "band_sensitivity R18 A 4#1": ("CALC", bsv("forecast HW, 2025", 10, "n_events")),
    "band_sensitivity R18 A 9#1": ("CALC", bsv("sales, 2023–2025", 10, "n_events")),
    "band_sensitivity R34 A 10%#1": ("CONTEXT", "", "", "", "FR-24 band"),
    "band_sensitivity R34 A 9#1": ("CALC", bsv("sales, 2023–2025", 10, "events_caught")),
    "band_sensitivity R35 A 5%#1": ("CONTEXT", "", "", "", "band tested"),
    "band_sensitivity R35 A 15%#1": ("CONTEXT", "", "", "", "band tested"),
    "band_sensitivity R35 A +15%#1": ("CONTEXT", "", "", "", "band tested"),
    "band_sensitivity R35 A 81#1": ("CALC", bsv("sales, 2023–2025", 5, "false_alarms")),
    "band_sensitivity R35 A 5#1": ("CALC", bsv("sales, 2023–2025", 15, "missed")),
    "band_sensitivity R35 A 9#1": ("CALC", bsv("sales, 2023–2025", 15, "n_events")),
    "band_sensitivity R36 A 4#1": ("CALC", bsv("forecast HW, 2025", 10, "n_events")),
    "band_sensitivity R36 A 1%#1": ("FACT", "Catching all four needs ±1%"),
    "band_sensitivity R36 A 2%#1": ("FACT", "and ±2% with the best-model"),
    "band_sensitivity R38 A 10%#1": ("CONTEXT", "", "", "", "FR-24 band"),
    "band_sensitivity R38 A +14%#1": ("FACT", "Production is 14% to 25% above sales"),
    "band_sensitivity R38 A +25%#1": ("FACT", "Production is 14% to 25% above sales"),
    "band_sensitivity R38 A 4#1": ("CALC", bsv("forecast HW, 2025", 10, "n_events")),
})

DECISIONS["interview_vs_data R41 B 3#1"] = ("CALC", lambda: (3, "results/tables/interview_vs_data.csv",
    "years_met of the C1, C3 and C4 YES answers: 62 of 65 are 3 of 3 ('nearly all')"), "qualitative claim; 62 of 65 YES answers met in 3 of 3 years")
