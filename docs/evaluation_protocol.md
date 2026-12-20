# Forecast evaluation protocol (RO1 / RQ1) – versions 1.0, 1.1 and 1.2

> Master copy: the Evaluation protocol tab of the Experiment Log (Google Sheets). Locked v1.0 and v1.1 on 19 Dec 2026, before any model was fitted. Locked v1.2 on 21 Dec 2026 (see section 11 for what had already been run).
>
> This file is an exact transcription of that tab (sections 1–12 exported 20 Dec 2026; section 13 added 21 Dec 2026). Only Markdown formatting was added; the wording is unchanged.

Written and locked on 19 Dec 2026, before any forecasting model was fitted. No setting below may be changed after seeing test results. Any change needs a new version (1.1, …) with the date and reason recorded in section 11, and results under both versions must be reported. SIMULATED DATA.

Each entry is: **ID Item.** Pre-registered setting.

## 1. Data

- **1.1 Series.** units_sold per product, monthly, Jan 2023 – Dec 2025 (36 points), 24 products, from data/processed/digana_monthly_clean.csv loaded with load_monthly() (SHA-256 0c698f87…). Unit counts only; no money columns.
- **1.2 Injected events.** Kept in the data as the tool would see them (training and test). Secondary analysis: the same forecasts scored with the 9 event product-months left out of the test set (no refitting).
- **1.3 Products reported in detail.** The 6 on the Product selection tab. All 24 are forecast and scored; summary statistics use all 24.
- **1.4 External check.** The public reference milk series (Reference_Monthly_Milk_Production_1962-1975.xlsx, 168 months) gets the same models and metrics: training = first 144 months, then 24 one-step-ahead origins. Reported separately; not used to choose anything.

## 2. Rolling-origin design

- **2.1 Window.** Expanding window. Initial training = the first 24 months (Jan 2023 – Dec 2024). Every model is refitted at every origin using only data up to that origin.
- **2.2 One-step-ahead (main).** Origins at the end of Dec 2024, Jan 2025, …, Nov 2025: 12 forecasts of h = 1, targets Jan 2025 – Dec 2025.
- **2.3 Three-month horizon.** Origins at the end of Dec 2024 … Sep 2025: 10 origins, each forecasting h = 1, 2, 3 (targets Jan 2025 – Dec 2025). Metrics reported for h = 3 alone and for h = 1–3 averaged.
- **2.4 Fixed holdout (acceptance test AT-04).** Train Jan 2023 – Jun 2025 (30 months), forecast Jul – Dec 2025 (h = 1–6) once. Used only to score AT-04 (median MAPE ≤ 20%; Holt-Winters beats seasonal naive on MAE for ≥ 16 of 24). Not used for model choice.
- **2.5 No peeking.** Nothing computed from the 2025 test months (errors, plots, residuals) may feed back into any setting. Model selection inside an origin uses training data only (information criteria), never test errors.

## 3. Metrics

- **3.1 MAE.** Mean of \|actual − forecast\|, in units. Per product only (scale-dependent).
- **3.2 RMSE.** Square root of the mean squared error, in units. Per product only.
- **3.3 MAPE.** Mean of \|actual − forecast\| / actual × 100. Valid because units_sold > 0 in every month (checked). Reported per product and as the median across products.
- **3.4 MASE (primary).** MAE divided by the in-sample MAE of the seasonal naive method (m = 12) on that origin's training data. MASE < 1 = better than seasonal naive in sample. Primary metric for ranking (scale-free, robust to the yoghurt volumes).
- **3.5 Aggregation.** Per product: mean over origins. Across products: median MASE and median MAPE (main), mean as secondary. MAE and RMSE are never averaged across products.
- **3.6 Forecast scale.** All metrics on the original units scale (log forecasts are back-transformed first, see 6.4).

## 4. Prediction intervals

- **4.1 Levels.** 80% and 95% intervals from every model at every origin and horizon.
- **4.2 Coverage.** Share of actual values inside the interval. Reported pooled over all products (24 × 12 = 288 one-step forecasts) and per product. Target: close to 80% and 95%; a 95% binomial range is shown so over- or under-coverage can be judged.
- **4.3 Width.** Mean interval width as % of the actual value, so narrow-but-wrong intervals are visible.

## 5. Baseline

- **5.1 Seasonal naive.** Forecast = the value 12 months earlier (same month last year); for h > 12 it repeats. Intervals: residual SD of the training seasonal differences, scaled by sqrt(k + 1) with k = floor((h − 1)/12) (Hyndman & Athanasopoulos, FPP3 §5.5). All models are compared with it; it is also the fallback when a model fails.

## 6. SARIMA

- **6.1 Implementation.** statsmodels SARIMAX on log(units_sold), seasonal period 12, maximum likelihood, enforce stationarity and invertibility.
- **6.2 Differencing.** Primary: the recommended (d, D) for each product from results/tables/recommended_differencing.csv (notebook 08, commit a9b8665). Alternative candidate orders in that file are run as a separate variant 'SARIMA-alt' and reported, but the primary result is fixed now. (AIC can't compare different differencing orders, so they are not chosen by AIC.)
- **6.3 Order search (limits).** p, q ∈ {0, 1, 2}; P, Q ∈ {0, 1}; p + q ≤ 3; P + Q ≤ 1. Constant: tried with and without when d + D ≤ 1; none when d + D = 2. Chosen by AICc on the training data, at every origin. Fits that fail to converge or give non-stationary/non-invertible estimates are dropped; if none remain, the seasonal naive forecast is used and counted as a fallback.
- **6.4 Back-transform.** Point forecast = exp(forecast mean on the log scale) (the median); interval bounds = exp(log-scale bounds). Stated in the report.

## 7. Holt-Winters

- **7.1 Implementation.** statsmodels ETSModel (state-space exponential smoothing, which gives prediction intervals), on units_sold, seasonal period 12, additive trend.
- **7.2 Variants.** HW-additive: additive error, additive seasonality. HW-multiplicative: multiplicative error, multiplicative seasonality. Both reported. Damped trend: fitted with and without, chosen by AICc within each variant at each origin.
- **7.3 Selected HW.** ‘HW-selected’ = the variant with the lower AICc on the training data at each origin (never by test error). This replaces ‘chosen by holdout error’ in FR-FC-01 for the evaluation; the requirement text will be updated to match.
- **7.4 Intervals.** Simulation-based intervals from ETSModel (1,000 paths, seed 2026) where analytic ones aren't available.

## 8. Prophet

- **8.1 Implementation.** prophet 1.6.0, monthly data (ds = 1st of month), yearly seasonality with Fourier order 3, weekly and daily seasonality off, seasonality_mode = multiplicative, changepoint_prior_scale 0.05, n_changepoints 5, interval_width 0.80 and 0.95 (two fits or one fit with samples), uncertainty_samples 1,000, seed 2026.
- **8.2 Festival regressor.** festival = 1 in April and December, 0 otherwise (the two peaks supported by the interviews and notebook 06; May–June is not a separate peak and is not used). Added with add_regressor, mode multiplicative. Known in advance, so it is available for future months.
- **8.3 Variant.** ‘Prophet-no-regressor’ (same settings without the festival regressor) to measure what the regressor adds. Reported, not used for choice.

## 9. Comparison and decisions

- **9.1 Main ranking.** Models ranked by median MASE over the 24 products for h = 1 rolling origin. Main models: seasonal naive, SARIMA (primary), HW-selected, Prophet (with regressor).
- **9.2 Beats the baseline.** For each model: the number of products where its MASE is below the seasonal naive's, and the median ratio of the two.
- **9.3 Significance.** Paired Wilcoxon signed-rank test over the 24 products on MASE (h = 1): each of the 3 main models vs seasonal naive, and each of the 3 pairs of main models (6 comparisons), with Holm correction; α = 0.05. With 24 products and 12 origins, differences may be small; non-significance will be reported as such.
- **9.4 Best model per product.** The lowest mean MASE (h = 1). Ties within 0.02 go to the simpler model (order: seasonal naive, HW, SARIMA, Prophet).
- **9.5 Model for the tool.** The overall best main model by 9.1 becomes the tool's default (FR-21 currently names Holt-Winters for the proof of concept; if another model wins, that is reported and decided separately, not by changing this protocol).
- **9.6 Secondary results.** h = 3 and h = 1–3, interval coverage, the event-excluded scoring (1.2), the alternative SARIMA orders (6.2), the HW variants (7.2), Prophet without regressor (8.3) and the reference milk series (1.4). None of these change the main ranking.

## 10. Reproducibility

- **10.1 Environment.** Python 3.12.10, packages as in requirements-lock.txt; random seed 2026 for everything random.
- **10.2 Recording.** Every run gets a Run ID in the Runs tab with the notebook, commit hash, dataset version and protocol version. All forecasts (product, model, origin, horizon, point, 80% and 95% bounds, actual) are saved to results/tables/forecasts_rolling.csv; metrics to results/tables/metrics_*.csv.
- **10.3 Failures.** Every fit failure, warning about convergence and fallback is logged per product and origin and reported with the results.
- **10.4 Expectations stated in advance.** Sterilised Milk is expected to forecast poorly with every model (irregular, not seasonal); this is a data limitation, not a model fault. Accuracy on simulated data partly reflects how the data was built.

## 11. Change log

| Version | Date | Change |
|---|---|---|
| v1.0 | 19 Dec 2026 | Protocol written and locked before any model was fitted. |
| v1.1 | 19 Dec 2026 | Section 12 added (RQ4 experiment on the reference series), after the data versions were built (notebook 09 @ a9886f0) and before any model was fitted on them. Sections 1–11 unchanged. |
| v1.2 | 21 Dec 2026 | Section 13 added (festival regressor ablation), after RUN-014 and RUN-015 and before any SARIMA-festival or Prophet-May–June model was fitted. The Prophet comparison in 13.2 uses RUN-014 forecasts whose results were already reported (stated in 13.2). Sections 1–12 unchanged. |

## 12. RQ4 experiment (v1.1)

- **12.1 Question and data.** How much forecast accuracy is lost when records are coarse (rounded) and short (3 years), measured on the public reference milk series (168 months), not MILCO data. Data versions from notebook 09 @ a9886f0: data/processed/reference_versions.csv; design in docs/rq4_design.md. Transfer of the result to MILCO is an assumption and will be stated as such.
- **12.2 Conditions.** History {long, short} × recording {clean, V2a nearest 25 lb, V2b 5% steps} = 6 conditions. Short = window months 1–24 (V3, V4a, V4b). Long = Jan 1962 to window month 24; long-rounded histories are cut from V2a and V2b (to be added in the modelling notebook).
- **12.3 Windows and origins.** 12 windows (Jan 1962 … Jan 1973 starts). In each window, an expanding-window rolling origin as in 2.1–2.2: origins at window months 24–35, 12 one-step forecasts of window months 25–36, refitting each time. Long and short use the same origins and targets.
- **12.4 Models.** Same as sections 5–8: seasonal naive, SARIMA, HW-selected, Prophet. Prophet without the festival regressor (the Sri Lankan festival months don't apply to this series). SARIMA (d, D) fixed once by the notebook 08 rule (D = 1 if Fs ≥ 0.64, then KPSS for d) on the clean first 144 months, and used in every condition, so only the data changes.
- **12.5 Scoring.** Primary: forecasts scored against value_clean (the truth). Secondary: against value_recorded. MASE denominator: in-sample seasonal-naive MAE on the CLEAN data of the window's months 1–24, the same for all 6 conditions in that window, so rounding or a longer history doesn't change the scale.
- **12.6 Accuracy loss.** Per window and model: MASE ratio = MASE(condition) / MASE(long-clean), and the MAPE difference in points. Interaction: does rounding hurt more when data is short? = [short-rounded / short-clean] vs [long-rounded / long-clean]. Summaries: median and min–max over windows 2–12 (11 windows; window 1 has no extra history and is excluded from long-vs-short, but kept for rounding-only comparisons with short-clean as the reference).
- **12.7 Inference.** Windows share training data (each test year later becomes training data), so they are not independent. Report medians, ranges and the number of windows where the degraded condition is worse. A Wilcoxon signed-rank test over the 11 windows is shown as indicative only, without claiming independence.
- **12.8 Main result for RQ4.** The median MASE ratio of short-rounded (V4a, V4b) vs long-clean, per model, with its range over windows. This is the expected accuracy cost of monthly, rounded, 3-year records like Digana's, relative to long, exact records.
- **12.9 Outputs.** results/tables/metrics_rq4_windows.csv (window × condition × model × metric) and metrics_rq4_summary.csv; each run logged in the Runs tab with protocol version 1.1.
- **12.10 Fixed now.** Rounding schemes, windows, split, conditions, models, MASE denominator and summary statistics above may not change after results are seen; any change = v1.2 with the reason.

## 13. Festival regressor ablation (v1.2)

- **13.1 Question.** Does adding the section 8.2 festival regressor (1 in April and December, 0 otherwise; interview theme T6) lower the one-step MASE of Prophet and SARIMA on the Digana data? Sections 1–10 apply unless stated here. The RQ1 ranking and the default model (sections 9.1 and 9.5) don't change, whatever the result.
- **13.2 Prophet.** Prophet (with the regressor, 8.2) against Prophet-no-regressor (8.3), both from the saved forecasts of RUN-014 (commit 7894fff), all 24 products, no refitting. Section 8.2 doesn't state the regressor's prior scale; RUN-014 used Prophet's default, 10. This comparison is not blind: RUN-014 had already reported both medians and the number of products improved (22 of 24) before this section was written. It is therefore confirmatory in form only, and will be reported as such.
- **13.3 SARIMA.** SARIMA-festival = regression with SARIMA errors: the same log scale, order grid, constant, AICc selection, fallback and recommended (d, D) as section 6, plus the festival dummy as an exogenous variable. Compared with the saved primary SARIMA forecasts of RUN-014. Same rolling origins as RQ1 (sections 2.1–2.3). Fitted only for products where the dummy is identifiable, that is, where the dummy after the product's own differencing (d, D) over the first 24 months is neither all zeros nor constant. With D = 1 the dummy is the same every year, so seasonal differencing removes it completely. Checked before any fitting: 1 of 24 products is identifiable (Sterilised Milk Flavoured 250 ml, d = 0, D = 0). The other 23 are recorded as “not identifiable under seasonal differencing”, which is itself a result.
- **13.4 Metrics.** Primary: the MASE ratio (with ÷ without) per product at h = 1, then the median over products and the number of products improved (ratio < 1). Secondary: the same at h = 3; the mean scaled error (as in 3.4) in the festival target months (April and December 2025) and in the other ten months, at h = 1; and the pooled 80% coverage.
- **13.5 Decision rule (fixed now).** The regressor “helps” a model if all three hold at h = 1: the median MASE ratio is below 1; at least 16 of the products tested improve; and a two-sided paired Wilcoxon signed-rank test on the per-product MASE values gives p < 0.05. Otherwise: “no evidence it helps”. If fewer than 6 products are identifiable for SARIMA, its result is descriptive only, with no test and no verdict. Secondary metrics don't change the verdict.
- **13.6 Secondary sensitivity (descriptive, no decision).** Prophet-May–June: the same Prophet settings with one festival dummy that is 1 in April, May, June and December (the interview Dansal claim, which RUN-008 found weak). Fitted for all 24 products at the same rolling origins, compared with Prophet (8.2) using the metrics in 13.4. No test.
- **13.7 Cautions.** The data is simulated, so a festival effect may be there by construction. At monthly resolution the festival months are the same every year, so the dummy can't be separated from ordinary April and December seasonality: a gain for Prophet may only show that three Fourier terms are too smooth for sharp single-month peaks. There are only 2 festival test months per product. A “no evidence” or “not identifiable” result is consistent with the seasonal terms already capturing festivals that fall in fixed months; it doesn't show that the festivals don't matter.
- **13.8 Outputs.** results/tables/ablation_festival.csv, ablation_festival_summary.csv and fit_log_ablation.csv; results/figures/fig_ablation_festival.png; docs/festival_ablation.md; notebook 14. The run is logged in the Runs tab with protocol version 1.2.
