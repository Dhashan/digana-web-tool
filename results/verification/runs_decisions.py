"""Explicit decisions for Runs-tab tokens that the automatic rule can't settle, or settles wrongly.

Key: "R<sheet row> <column> <number as written>#<its occurrence in that cell>".
Value: ("FACT", "<text that identifies the right output line>", "note")  -> use that fact
       ("CALC", function returning (value, source, location), "note")
       ("CONTEXT" | "NOT FOUND" | "MISMATCH" | "MATCH" | "ROUNDING", source, location, output value, note)"""

import pandas as pd

from sheet_lib import ROOT

# Settings-column numbers that are results, not design settings
RESULTS_IN_SETTINGS = {
    "R2 Settings 6,480#1", "R3 Settings 36#1", "R3 Settings 2,449#1", "R4 Settings 19#1", "R7 Settings 180#1", "R7 Settings 9#1",
    "R7 Settings 3#1", "R8 Settings 0.449#1", "R8 Settings 7.13#1", "R10 Settings 6#1", "R12 Settings 3,024#1",
    "R13 Settings 0.981#1", "R13 Settings 0.10#1", "R14 Settings 2#1", "R15 Settings 8#1", "R16 Settings 15#1",
    "R16 Settings 5#1", "R16 Settings 4#1", "R17 Settings 1#1", "R17 Settings 23#1", "R17 Settings 24#1",
    "R18 Settings 864#1", "R18 Settings 288#1", "R19 Settings 9#1", "R19 Settings 864#1", "R19 Settings 4#1",
    "R19 Settings 288#1", "R19 Settings 4#2", "R19 Settings 288#2"}


def table(name):
    return pd.read_csv(ROOT / "results/tables" / name)


def iv_robust():
    t = table("interview_vs_data.csv")
    n = int(sum((t[f"{c}_sensitivity"] == "robust").sum() for c in ["C1", "C2", "C3", "C4"]))
    return n, "results/tables/interview_vs_data.csv", "count of 'robust' in C1_sensitivity..C4_sensitivity (24 × 4 answers)"


def lb_count(which):
    def f():
        r = table("residual_checks.csv")
        if which == "best":
            n, loc = int((r[r["is_best"]]["lb_pvalue"] < 0.05).sum()), "rows with is_best, lb_pvalue < 0.05"
        elif which == "hw":
            n, loc = int((r[r["model"] == "HW-selected"]["lb_pvalue"] < 0.05).sum()), "rows with model HW-selected, lb_pvalue < 0.05"
        else:   # "holm_best" or "holm_default"
            n, loc = int((r[f"lb_{which}"] < 0.05).sum()), f"lb_{which} < 0.05 (Holm-adjusted p)"
        return n, "results/tables/residual_checks.csv", loc
    return f


def bs(method, band, col, table_name="band_sensitivity.csv"):
    """One cell of band_sensitivity.csv; method like 'sales, 2023–2025' or 'forecast HW, 2025'."""
    def f():
        t = table(table_name)
        r = t[(t["method"] == method) & (t["band_pct"] == band)]
        assert len(r) == 1, (method, band)
        return r.iloc[0][col], f"results/tables/{table_name}", f"method '{method}', band_pct {band}, column {col}"
    return f


def sep(method, col):
    def f():
        t = table("band_separation.csv")
        r = t[t["method"] == method]
        return r.iloc[0][col], "results/tables/band_separation.csv", f"method '{method}', column {col}"
    return f


def caught(scenario, checks, _unused, fn):
    """Bands at which every row of this scenario (both S2 months) is flagged for all the given checks."""
    def f():
        t = table("shortfall_scenarios.csv")
        r = t[(t["scenario"] == scenario) & t["check"].isin(checks)]
        bands = [b for b in range(5, 16) if (r[f"flag_{b}pct"] != "within").all()]
        return fn(bands), "results/tables/shortfall_scenarios.csv", f"{scenario}, {' and '.join(checks)}: flag_<band>pct != within at ±{min(bands)}–{max(bands)}%"
    return f


def bd(col, fn, value=True):
    def f():
        t = table("band_decision.csv")
        bands = t.loc[t[col] == value, "band_pct"].tolist()
        return fn(bands), "results/tables/band_decision.csv", f"band_pct where {col} == {value}: {bands}"
    return f


def pl(col, band):
    def f():
        t = table("band_decision_placements.csv")
        return t.loc[t["band_pct"] == band, col].iloc[0], "results/tables/band_decision_placements.csv", f"band_pct {band}, column {col}"
    return f


def dm(a, b, loss="absolute"):
    """Holm p of the pooled DM test, main family, all 24 products, h = 1."""
    def f():
        t = table("dm_pooled.csv")
        r = t[(t["family"] == "main") & (t["scope"] == "all 24 products") & (t["horizon"] == 1) & (t["loss"] == loss)
              & (t["model_a"] == a) & (t["model_b"] == b)]
        assert len(r) == 1
        return r.iloc[0]["p_holm"], "results/tables/dm_pooled.csv", f"main, all 24 products, h = 1, {loss} loss, {a} vs {b}, column p_holm"
    return f


BAND = ("CONTEXT", "", "", "", "band label (design setting)")


def excl_reliability(label):
    def f():
        t = table("product_seasonality.csv")
        return int((t["seasonal_reliability_excl_events"] == label).sum()), "results/tables/product_seasonality.csv", \
            f"count of seasonal_reliability_excl_events == '{label}'"
    return f


NB = "notebooks/{}.ipynb (printed output)".format
TESTS = ("NOT FOUND", "", "", "", "pytest count: no committed output records the test count at that commit; "
         "the notebooks don't run pytest. Save `pytest -v` output (e.g. results/verification/pytest_<commit>.txt) when logging a run.")

DECISIONS = {
    # RUN-002 / RUN-003 / RUN-004 / RUN-005 (notebooks 02, 03)
    "R3 Metrics 0#1": ("FACT", "passed 50, failed 0"),
    "R4 Metrics 12#1": ("FACT", "12/12 checks passed"),
    "R4 Metrics 12#2": ("FACT", "12/12 checks passed"),
    "R4 Notes 85#1": TESTS,
    "R5 Notes 85#1": TESTS,
    "R6 Metrics 85#1": TESTS,
    "R5 Settings 10#1": ("CONTEXT", "data/raw/README.md", "Files and versions table", "10 Dec 2026 version",
                       "file version date; README lists the production files as the 10 Dec 2026 version"),
    "R5 Metrics 0#2": ("FACT", "0 not checked"),
    "R5 Metrics 5#1": ("FACT", "INFO            5"),
    "R5 Metrics 216#1": ("FACT", "lab_sample: 216 of 216"),
    "R5 Metrics 216#2": ("FACT", "lab_sample: 216 of 216"),
    "R5 Metrics 216#3": ("FACT", "damage: 216 of 216"),
    "R5 Metrics 216#4": ("FACT", "(216 rows)"),
    # RUN-006 (notebook 04)
    "R7 Settings 3#1": ("MATCH", NB("04_trends_by_section"), "cell outputs 'Saved results\\figures\\fig_trend_by_section.png', "
                       "'fig_waste_rate_by_section.png', 'fig_yearly_change_by_section.png'", "3", "count of figures saved"),
    "R7 Metrics +8.46%#1": ("FACT", "units_sold           8.46"),
    "R7 Metrics +8.15%#1": ("FACT", "units_sold           8.46"),
    # RUN-007 (notebook 05 @ d778b35)
    "R8 Notes 131%#1": ("FACT", "changes is 131%"),
    "R8 Notes 21%#1": ("FACT", "median of 21%"),
    # RUN-008 (notebook 06)
    "R9 Metrics 21#2": ("FACT", "C4, October–November low:** 21 of 24"),
    "R9 Metrics 24#5": ("FACT", "C4, October–November low:** 21 of 24"),
    "R9 Metrics 91#1": ("CALC", iv_robust, "not printed: the notebook prints '6 of the 120 answers change' (C1–C4 and C2b); 91 counts C1–C4 only"),
    # RUN-009 (notebook 07)
    "R10 Settings 6#1": ("MATCH", NB("07_ratio_and_waste"), "6 lines 'Saved results\\figures\\…png'", "6", "count of figures saved"),
    "R10 Metrics 9#1": ("FACT", "9 of 864 product-months are above"),
    # RUN-010 (notebook 08)
    "R11 Metrics 1#1": ("FACT", "(0, 0)             1"),
    "R11 Metrics −0.5#1": ("CONTEXT", NB("08_stationarity"), "cell nb08-13", "-0.5", "flag threshold (design setting)"),
    "R11 Notes 0.38#1": ("FACT", "Fs 0.38 → 0.76"),
    "R11 Notes 0.76#1": ("FACT", "Fs 0.38 → 0.76"),
    "R11 Notes 0.57#1": ("FACT", "Fs 0.57 → 0.78"),
    "R11 Metrics 5#1": ("FACT", "Conflicts (series after D):      5"),
    "R11 Metrics 24#1": ("FACT", "Conflicts (series after D):      5 of 24"),
    "R11 Notes 18#1": ("CALC", excl_reliability("stable")),
    "R11 Notes 5#1": ("CALC", excl_reliability("moderate")),
    "R11 Notes 1#1": ("CALC", excl_reliability("not seasonal")),
    # RUN-012 (notebook 10)
    "R13 Settings 117#1": TESTS,
    "R13 Metrics 1.00#1": ("FACT", "| seasonal naive | 1.06 (0.95–1.22); worse in 9 of 11 | 1.00"),
    "R13 Metrics 1.00#2": ("FACT", "| Prophet | 0.92 (0.69–1.27); worse in 4 of 11 | 1.00"),
    "R13 Metrics 11#1": ("FACT", "| SARIMA | 2.32 (1.32–3.76); worse in 11 of 11"),
    "R13 Metrics 11#2": ("FACT", "| SARIMA | 2.32 (1.32–3.76); worse in 11 of 11"),
    "R13 Metrics 7#1": ("FACT", "| HW-selected | 1.13 (0.51–1.94); worse in 7 of 11"),
    "R13 Metrics 11#3": ("FACT", "| HW-selected | 1.13 (0.51–1.94); worse in 7 of 11"),
    "R13 Metrics 1#1": ("CONTEXT", "", "", "", "threshold in 'Interaction > 1' (design setting)"),
    "R13 Notes 51#1": ("FACT", "HW-selected              63.9      77.8      76.4         51.4"),
    "R13 Notes 58%#1": ("FACT", "HW-selected              63.9      77.8      76.4         51.4       56.2       58.3"),
    "R13 Notes 56#1": ("FACT", "SARIMA                   79.2      88.2      87.5         63.9       56.2"),
    "R13 Notes 74%#1": ("FACT", "SARIMA                   79.2      88.2      87.5         63.9       56.2       74.3"),
    # RUN-013 (notebook 11)
    "R14 Metrics 0#1": ("MATCH", NB("11_rq4_results_table"), "cell nb11-13", "None of the 3,456",
                        "'None of the 3,456 forecasts over all models and conditions is more than 10% off'"),
    "R14 Metrics 10%#1": ("CONTEXT", "docs/rq4_results.md", "", "±10%", "FR-24 band (design setting)"),
    "R14 Notes 10%#1": ("CONTEXT", "docs/rq4_results.md", "", "±10%", "FR-24 band (design setting)"),
    "R14 Notes 1#1": ("CONTEXT", "", "", "", "threshold in 'SARIMA > 1' (amplification means e > 1)"),
    # RUN-014 (notebook 12 @ 7894fff)
    "R15 Metrics 0.36#1": ("FACT", "| 1 | HW-selected | 0.592 (0.36"),
    "R15 Metrics 1.14#1": ("FACT", "| 1 | HW-selected | 0.592 (0.36"),
    "R15 Metrics 4.63%#1": ("FACT", "| 1 | HW-selected | 0.592"),
    "R15 Metrics 5.33%#1": ("FACT", "| 2 | Prophet | 0.603"),
    "R15 Metrics 5.23%#1": ("FACT", "| SARIMA | 0.711"),
    "R15 Metrics 6.89%#1": ("FACT", "| seasonal naive | 0.904"),
    "R15 Metrics 15#1": ("FACT", "| 1 | HW-selected | 0.592"),
    "R15 Metrics 5#1": ("FACT", "| seasonal naive | 0.904"),
    "R15 Metrics 4#1": ("FACT", "| 2 | Prophet | 0.603"),
    "R15 Metrics 0#1": ("FACT", "| SARIMA | 0.711"),
    "R15 Metrics 80%#1": ("CONTEXT", "", "", "", "interval level (label)"),
    "R15 Metrics 68.1%#1": ("FACT", "| SARIMA | 68.1%"),
    "R15 Metrics 57.3%#1": ("FACT", "| HW-selected | 57.3%"),
    "R15 Metrics 0#2": ("FACT", "0 of 6,688 forecasts"),
    # RUN-015 (notebook 13)
    "R16 Metrics 0#1": ("MATCH", NB("13_best_model_diagnostics"), "cell nb13-13", "SARIMA for none", "'… Prophet for 4 and SARIMA for none'"),
    "R16 Metrics 6#1": ("FACT", "Tie rule used for 6 products"),
    "R16 Metrics 5%#1": ("CONTEXT", "", "", "", "test level (design setting)"),
    "R16 Metrics 10#1": ("CALC", lb_count("best")),
    "R16 Metrics 10#2": ("CALC", lb_count("hw")),
    "R16 Metrics 24#1": ("CALC", lambda: (int(table("residual_checks.csv")["is_best"].sum()), "results/tables/residual_checks.csv", "rows with is_best")),
    "R16 Metrics 24#2": ("CALC", lambda: (int((table("residual_checks.csv")["model"] == "HW-selected").sum()), "results/tables/residual_checks.csv", "rows with model HW-selected")),
    "R16 Metrics 5#2": ("CALC", lb_count("holm_best"), "Holm within the best models"),
    "R16 Metrics 4#2": ("CALC", lb_count("holm_default"), "Holm within HW-selected on all products"),
    "R16 Metrics 36#1": ("CONTEXT", "", "", "", "series length T = 36 (setting of the simulation)"),
    "R16 Metrics 80%#1": ("CONTEXT", "", "", "", "interval level (label)"),
    "R16 Metrics 95%#1": ("CONTEXT", "", "", "", "interval level (label)"),
    "R16 Metrics 80%#2": ("CONTEXT", "", "", "", "interval level (label)"),
    "R16 Metrics 57.3#1": ("FACT", "HW-selected             288     165            57.3"),
    "R16 Metrics 71.2%#1": ("FACT", "True     205            71.2"),
    "R16 Metrics 56.6#1": ("FACT", "Prophet                 288     163            56.6"),
    "R16 Metrics 75.0%#1": ("FACT", "True     216            75.0"),
    "R16 Metrics 69.1#1": ("FACT", "best model per product  288     199            69.1"),
    "R16 Metrics 80.6%#1": ("FACT", "True     232            80.6"),
    "R16 Notes 2#2": ("FACT", "scale_needed80=1.93", "'~2× width' restates HW's 80% scale factor 1.93"),
    "R16 Notes 12#1": ("FACT", "12 forecasts per product and model"),
    # RUN-016 (notebook 14)
    "R17 Metrics 80%#1": ("CONTEXT", "", "", "", "interval level (label)"),
    "R17 Metrics 56.6%#1": ("FACT", "| 0.793 (23 of 24) | 56.6% / 58.0%"),
    "R17 Metrics 58.0%#1": ("FACT", "| 0.793 (23 of 24) | 56.6% / 58.0%"),
    "R17 Metrics 1#1": ("FACT", "| SARIMA | 1 of 24"),
    "R17 Metrics 23#1": ("FACT", "| 0.793 (23 of 24)"),
    "R17 Metrics 24#2": ("FACT", "| 0.793 (23 of 24)"),
    "R17 Metrics 13#1": ("FACT", "| 0.972 (13 of 24)"),
    "R17 Metrics 24#3": ("FACT", "| 0.972 (13 of 24)"),
    "R17 Metrics 0#1": ("FACT", "Fallbacks: {'Prophet-May-June': 0"),
    "R17 Notes 3#1": ("CONTEXT", "docs/evaluation_protocol.md", "Prophet settings", "3", "Prophet yearly Fourier order (design setting)"),
    "R17 Notes 13.2#1": ("CONTEXT", "", "", "", "section reference"),
    "R17 Notes 13.1#1": ("CONTEXT", "", "", "", "section reference"),
    # RUN-017 (notebook 15)
    "R18 Metrics 4#1": ("FACT", "(4 of 4 in 2025"),
    "R18 Metrics 4#2": ("FACT", "(4 of 4 in 2025"),
    "R18 Metrics 0#1": ("MATCH", NB("15_production_deviation"), "cell nb15-12, row '2025 events caught (of 4)'", "0.000 (HW) / 0.000 (best)",
                        "also 'it finds none of the 4 events' (summary cell)"),
    "R18 Metrics 4#3": ("FACT", "finds none of the 4 events"),
    "R18 Metrics 23#1": ("FACT", "finds none of the 4 events and raises 23 false alarms"),
    "R18 Metrics 11#1": ("FACT", "23 false alarms.** 11 of them"),
    "R18 Metrics 23#2": ("MATCH", NB("15_production_deviation"), "cell nb15-12, row 'False alarms', column (B) best model per product", "23.000", ""),
    "R18 Metrics 6#1": ("MATCH", NB("15_production_deviation"), "cell nb15-12, row 'of which Sterilised Milk', column (B) best model per product", "6.000", ""),
    "R18 Metrics 9#1": ("FACT", "the 9 flagged product-months"),
    # RUN-018 (notebook 16)
    "R19 Metrics 5%#1": BAND, "R19 Metrics 10%#1": BAND, "R19 Metrics 15%#1": BAND, "R19 Metrics 5%#2": BAND,
    "R19 Metrics 10%#2": BAND, "R19 Metrics 15%#2": BAND, "R19 Metrics 10%#3": BAND, "R19 Metrics 10%#4": BAND,
    "R19 Notes 10%#1": BAND, "R19 Notes 10%#2": BAND,
    "R19 Metrics 9#1": ("CALC", bs("sales, 2023–2025", 5, "events_caught"), "results table"),
    "R19 Metrics 9#2": ("CALC", bs("sales, 2023–2025", 5, "n_events"), "results table"),
    "R19 Metrics 81#1": ("CALC", bs("sales, 2023–2025", 5, "false_alarms"), "results table"),
    "R19 Metrics 9#3": ("CALC", bs("sales, 2023–2025", 10, "events_caught"), "results table"),
    "R19 Metrics 9#4": ("CALC", bs("sales, 2023–2025", 10, "n_events"), "results table"),
    "R19 Metrics 0#1": ("CALC", bs("sales, 2023–2025", 10, "false_alarms"), "results table"),
    "R19 Metrics 4#1": ("CALC", bs("sales, 2023–2025", 15, "events_caught"), "results table"),
    "R19 Metrics 9#5": ("CALC", bs("sales, 2023–2025", 15, "n_events"), "results table"),
    "R19 Metrics 0#2": ("CALC", bs("sales, 2023–2025", 15, "false_alarms"), "results table"),
    "R19 Metrics 0#3": ("CALC", bs("forecast HW, 2025", 5, "events_caught"), "results table"),
    "R19 Metrics 4#2": ("CALC", bs("forecast HW, 2025", 5, "n_events"), "results table"),
    "R19 Metrics 101#1": ("CALC", bs("forecast HW, 2025", 5, "false_alarms"), "results table"),
    "R19 Metrics 0#4": ("CALC", bs("forecast HW, 2025", 10, "events_caught"), "results table"),
    "R19 Metrics 4#3": ("CALC", bs("forecast HW, 2025", 10, "n_events"), "results table"),
    "R19 Metrics 23#1": ("CALC", bs("forecast HW, 2025", 10, "false_alarms"), "results table"),
    "R19 Metrics 0#5": ("CALC", bs("forecast HW, 2025", 15, "events_caught"), "results table"),
    "R19 Metrics 4#4": ("CALC", bs("forecast HW, 2025", 15, "n_events"), "results table"),
    "R19 Metrics 14#1": ("CALC", bs("forecast HW, 2025", 15, "false_alarms"), "results table"),
    "R19 Metrics 102#1": ("CALC", bs("forecast best, 2025", 5, "false_alarms"), "results table"),
    "R19 Metrics 23#2": ("CALC", bs("forecast best, 2025", 10, "false_alarms"), "results table"),
    "R19 Metrics 8#1": ("CALC", bs("forecast best, 2025", 15, "false_alarms"), "results table"),
    "R19 Metrics 13.6%#1": ("CALC", sep("sales, 2023–2025", "smallest_event_deviation_pct"), "results table"),
    "R19 Metrics 6.4%#1": ("CALC", sep("sales, 2023–2025", "largest_other_deviation_pct"), "results table"),
    "R19 Metrics 6.4%#2": ("CALC", sep("sales, 2023–2025", "band_from_pct"), "results table"),
    "R19 Metrics 13.6%#2": ("CALC", sep("sales, 2023–2025", "band_below_pct"), "results table"),
    "R19 Metrics 7.3#1": ("CALC", sep("sales, 2023–2025", "gap_points"), "results table"),
    "R19 Metrics 0.98#1": ("CALC", sep("forecast HW, 2025", "smallest_event_ratio"), "same for the best model"),
    "R19 Metrics 1.05#1": ("CALC", sep("forecast best, 2025", "largest_event_ratio"), "HW: 1.037"),
    "R19 Metrics 4#5": ("FACT", "Catching all four"),
    "R19 Metrics 1%#1": ("FACT", "Catching all four needs ±1%"),
    "R19 Metrics 2%#1": ("FACT", "and ±2% with the best-model"),
    "R19 Metrics 2#1": ("FACT", "| forecast HW, 2025 | ±10% | 2 of 3"),
    "R19 Metrics 3#1": ("FACT", "| forecast HW, 2025 | ±10% | 2 of 3"),
    "R19 Metrics 1#1": ("FACT", "| forecast best, 2025 | ±10% | 1 of 3"),
    "R19 Metrics 3#2": ("FACT", "| forecast best, 2025 | ±10% | 1 of 3"),
    "R19 Metrics 0#6": ("FACT", "| sales, 2023–2025 | ±10% | 0 of 5"),
    "R19 Notes +14#1": ("FACT", "Production is 14% to 25%"),
    "R19 Notes 25%#1": ("FACT", "Production is 14% to 25%"),
    "R19 Metrics 4#5": ("MATCH", NB("16_band_sensitivity"), "cell nb16-13", "four", "'Catching all four needs ±1% with the HW forecast'"),
    "R21 Settings 134#1": ("MATCH", "results/verification/pytest_log.txt", "last line", "134 passed",
                           "pytest -v run in this verification on 76e0c03; tests/ and src/ unchanged since 2dd96c7 (RUN-019's commit)"),
    # RUN-019 (notebook 17)
    "R20 Metrics 5#1": ("CALC", caught("S1", ["against sales", "against the HW forecast"], [], min), "bands where S1 is flagged both ways"),
    "R20 Metrics 15%#1": ("CALC", caught("S1", ["against sales", "against the HW forecast"], [], max), "bands where S1 is flagged both ways"),
    "R20 Metrics 5#2": ("CALC", caught("S2", ["against sales"], [], min), "bands where both S2 months are flagged against sales"),
    "R20 Metrics 10%#1": ("CALC", caught("S2", ["against sales"], [], max), "bands where both S2 months are flagged against sales"),
    "R20 Metrics 5#3": ("CALC", caught("S2", ["against the HW forecast"], [], min), "bands where both S2 months are flagged against the HW forecast"),
    "R20 Metrics 11%#1": ("CALC", caught("S2", ["against the HW forecast"], [], max), "bands where both S2 months are flagged against the HW forecast"),
    "R20 Metrics 5#4": ("CALC", caught("S3", ["against the HW forecast"], [], min), "bands where S3 is flagged against the HW forecast"),
    "R20 Metrics 15%#2": ("CALC", caught("S3", ["against the HW forecast"], [], max), "bands where S3 is flagged against the HW forecast"),
    "R20 Metrics 7%#1": ("CALC", bd("qualifies", min), "results table"),
    "R20 Metrics 10%#2": ("CALC", bd("qualifies", max), "results table"),
    "R20 Metrics 5#5": ("CALC", bd("b_no_false_alarms", min, False), "bands failing 'no false alarms'"),
    "R20 Metrics 6%#1": ("CALC", bd("b_no_false_alarms", max, False), "bands failing 'no false alarms'"),
    "R20 Metrics 11#1": ("CALC", bd("b_S1_and_S2", min, False), "bands failing 'S1 and S2 caught'"),
    "R20 Metrics 15%#3": ("CALC", bd("b_S1_and_S2", max, False), "bands failing 'S1 and S2 caught'"),
    "R20 Metrics 10%#3": ("CALC", bd("chosen", max), "band_pct with chosen = True"),
    "R20 Metrics 25%#1": ("CONTEXT", "docs/decisions/fr24_band_decision.md", "", "25%", "size of the injected cut (design setting)"),
    "R20 Metrics 100%#1": ("CALC", pl("S1_caught_pct", 10), "S1 is caught in 100% of placements at every band ±5–15%"),
    "R20 Metrics 7#1": BAND, "R20 Metrics 10%#4": BAND,
    "R20 Metrics 12%#1": ("CONTEXT", "docs/decisions/fr24_band_decision.md", "", "12%", "size of the injected cut (design setting)"),
    "R20 Metrics 92%#1": ("CALC", pl("S2_caught_pct", 7), "results table"),
    "R20 Metrics 79%#1": ("CALC", pl("S2_caught_pct", 8), "results table"),
    "R20 Metrics 54%#1": ("CALC", pl("S2_caught_pct", 9), "results table"),
    "R20 Metrics 43%#1": ("CALC", pl("S2_caught_pct", 10), "results table"),
    "R20 Metrics 7%#2": BAND, "R20 Metrics 8%#1": BAND, "R20 Metrics 9%#1": BAND, "R20 Metrics 10%#5": BAND, "R20 Metrics 10%#6": BAND,
    "R20 Notes 10%#1": BAND, "R20 Notes 10%#2": BAND, "R20 Notes 10%#3": BAND, "R20 Notes 10%#4": BAND,
    "R20 Notes 0.900#1": ("CONTEXT", "", "", "", "lower edge of the ±10% band (1 − 0.10)"),
    "R20 Notes 12%#1": ("CONTEXT", "", "", "", "size of the injected S2 cut (design setting)"),
    "R20 Notes 7#1": BAND, "R20 Notes 8%#1": BAND,
    # RUN-020 (notebook 18)
    "R21 Metrics 0.001#2": ("CALC", dm("HW-selected", "seasonal naive"), "reported as '< 0.001'"),
    "R21 Metrics 0.023#1": ("CALC", dm("Prophet", "seasonal naive"), "results table"),
    "R21 Metrics 0.023#2": ("CALC", dm("HW-selected", "SARIMA"), "results table"),
    "R21 Metrics 0.290#1": ("CALC", dm("SARIMA", "seasonal naive"), "results table"),
    "R21 Metrics 0.435#1": ("CALC", dm("HW-selected", "Prophet"), "results table"),
    "R21 Metrics 0.479#1": ("CALC", dm("SARIMA", "Prophet"), "results table"),
    "R21 Notes 0.435#1": ("CALC", dm("HW-selected", "Prophet"), "results table"),
    "R21 Notes 0.427#1": ("CALC", dm("HW-selected", "SARIMA", "squared"), "results table"),
    "R21 Metrics 11#1": ("FACT", "Significant at 5%: raw 11 of 144"),
    "R21 Metrics 144#1": ("FACT", "Significant at 5%: raw 11 of 144"),
    "R21 Metrics 7#1": ("FACT", "Holm within product 2, BH 0. Expected by chance if no model differed: about 7"),
    "R21 Notes 10#1": ("CONTEXT", "", "", "", "number of h = 3 origins (design setting)"),
    "R21 Notes 1#1": ("CONTEXT", "", "", "", "label 'Rank 1'"),
    "R21 Notes 9.4#1": ("CONTEXT", "", "", "", "section reference"),
    "R21 Metrics 0.001#1": ("CALC", lambda: (table("model_rank_summary.csv").query("set == 'main'")["friedman_p"].max(),
                                             "results/tables/model_rank_summary.csv", "set main, h = 1 and h = 3, largest friedman_p"),
                            "claim 'p < 0.001' for both horizons"),
    # numbers in Settings that are results
    "R3 Settings 36#1": ("FACT", "the 36 monthly sales sheets"),
    "R13 Settings 0.10#1": ("MATCH", NB("10_rq4_models"), "cell nb10-06", "p = 0.1000 (edge of the table: the true value is higher)",
                            "KPSS p-value at the upper edge of the lookup table, so p > 0.10"),
    "R14 Settings 2#1": ("MATCH", NB("11_rq4_results_table"), "cell nb11-12",
                         "2 (fig_rq4_error_vs_rounding.png, fig_rq4_band.png)", "count of figures saved"),
    "R17 Settings 1#1": ("FACT", "1 of 24 products is identifiable"),
    "R18 Settings 864#1": ("FACT", "PASS 864 product-months, 288"),
    "R18 Settings 288#1": ("FACT", "PASS 864 product-months, 288"),
    "R19 Settings 9#1": ("FACT", "| sales, 2023–2025 | production ÷ sales | 9 events"),
    "R19 Settings 4#2": ("FACT", "| forecast HW, 2025 | production ÷ HW-selected forecast (the tool's default) | 4 events"),
    "R19 Settings 288#2": ("FACT", "(the tool's default) | 4 events, 288"),
}
