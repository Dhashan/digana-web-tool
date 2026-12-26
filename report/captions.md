# Report figures and tables: captions

Made by `notebooks/20_report_exports.ipynb` (RUN-023) from committed outputs only; no model fitted, no result changed. Font: Times New Roman. Figures are 6.3 in wide at 300 dpi. Each figure's plotted numbers are in the `_data.csv` file next to it. Report sections are proposed and can be renumbered; the SHA-256 of every file is in `manifest.csv`.

## Chapter 5: Data

### Figure 5.1

**Figure 5.1.** Monthly production, units sold and waste by section, January 2023 to December 2025. Researcher-simulated data in MILCO record structures.

Left panels show production (net products) and units sold per section, right panels the waste units on their own scale; shaded months contain an injected test event. Section totals add units of different pack sizes, so they show the shape of each section's year rather than a physical volume.

- File: `report/figures/fig_5_01_production_sales_waste_by_section.png` (data: `report/figures/fig_5_01_production_sales_waste_by_section_data.csv`)
- Source: `04_trends_by_section.ipynb`, RUN-006; section 5.1 Data quality and overview; main

### Figure 5.2

**Figure 5.2.** STL decomposition of monthly units sold for the six focus products (period 12, seasonal window 35, robust). Researcher-simulated data in MILCO record structures.

Each row splits one product's sales into trend (left, over the data in grey), a fixed yearly seasonal pattern (middle) and the remainder (right, red dots: injected event months); Fs, in each row title, is the strength of seasonality (0 none, 1 strong). The x-axis shows two-digit years; STL was recomputed with notebook 05's settings and reproduces its saved Fs and Ft.

- File: `report/figures/fig_5_02_stl_focus_products.png` (data: `report/figures/fig_5_02_stl_focus_products_data.csv`)
- Source: `05_product_decomposition.ipynb`, RUN-007; RUN-010; section 5.3 Seasonality and stationarity; main

### Figure 5.3

**Figure 5.3.** Production-to-sales ratio and waste rate by section and month, 2023–2025. Researcher-simulated data in MILCO record structures.

Panel (a) shows net production divided by units sold for each section, with the ±10% band of the over-production flag; shaded months contain an injected event in at least one product. Panels (b) and (c) show waste as a percentage of net production; yoghurt is shown separately because its rate includes the expired-unsold assumption of the simulated data.

- File: `report/figures/fig_5_03_ratio_and_waste_rate.png` (data: `report/figures/fig_5_03_ratio_and_waste_rate_data.csv`)
- Source: `07_ratio_and_waste.ipynb`, RUN-009; section 5.4 Production ratio and waste; main

### Table 5.1

**Table 5.1.** Data quality checks on the unified dataset and its source files: results by outcome. Researcher-simulated data in MILCO record structures.

Counts of the 73 automated checks by result; the three warnings are listed and none is a data error. INFO lines describe the data and are not counted as checks.

- File: `report/tables/tab_5_01_data_quality_summary.csv`
- Source: `02_data_quality.ipynb`, RUN-004; section 5.1 Data quality and overview; main

### Table 5.2

**Table 5.2.** Focus products and the selection criteria K1–K6 they meet (K1 sections, K2 seasonality contrast, K3 volume contrast, K4 shelf life, K5 test value, K6 four to six products). Researcher-simulated data in MILCO record structures.

One row per focus product, copied from the Experiment Log's Product selection tab (snapshot of 21 Dec 2026); the criteria were written before the products were chosen. All 24 products are still forecast and scored; these six are examined in depth.

- File: `report/tables/tab_5_02_focus_product_selection.csv`
- Source: `Experiment Log, Product selection tab (docs/sheet_snapshot/product_selection.csv)`, –; section 5.2 Focus products; main

### Table 5.3

**Table 5.3.** Differencing chosen for each product's SARIMA model from the seasonal strength and the ADF and KPSS tests. Researcher-simulated data in MILCO record structures.

D is the number of seasonal (12-month) differences and d the number of ordinary differences; candidate orders list the (d, D) pairs carried forward when the tests disagree. KPSS p-values are bounded at 0.10 by the test's table, so '> 0.10' means no evidence against stationarity.

- File: `report/tables/tab_5_03_differencing_choices.csv`
- Source: `08_stationarity.ipynb`, RUN-010; section 5.3 Seasonality and stationarity; main

## Chapter 6: Results

### Figure 6.1

**Figure 6.1.** MASE of the four models for each of the 24 products, one month ahead over the 12 rolling origins of 2025. Researcher-simulated data in MILCO record structures.

Each row is a product (the six focus products first, in bold, then by section); the grey line spans the four models' errors. MASE below 1 means the forecast error was smaller than seasonal naive's average in-sample error, the scale used for every product.

- File: `report/figures/fig_6_01_mase_by_product.png` (data: `report/figures/fig_6_01_mase_by_product_data.csv`)
- Source: `12_rq1_models.ipynb`, RUN-014; section 6.1 Forecast accuracy (RQ1); main

### Figure 6.2

**Figure 6.2.** One-month-ahead forecasts for 2025 with 80% prediction intervals, six focus products. Intervals below zero are shown clipped at zero. Researcher-simulated data in MILCO record structures.

Black is actual units sold from January 2024; coloured lines are the 12 rolling one-month-ahead forecasts of each product's best model and of the default HW-selected, with their own 80% intervals shaded; red dots on the units-sold line mark injected event months. Ice Cup and Mixed Berry are shortened names; the dotted line marks the first forecast origin (December 2024).

- File: `report/figures/fig_6_02_forecasts_2025_focus.png` (data: `report/figures/fig_6_02_forecasts_2025_focus_data.csv`)
- Source: `12_rq1_models.ipynb`, RUN-014; section 6.1 Forecast accuracy (RQ1); main

### Figure 6.3

**Figure 6.3.** Critical-difference diagram of the four models' average MASE ranks over 24 products, one and three months ahead (Friedman test with Nemenyi post-hoc comparison). Descriptive supplementary comparison of RUN-014's forecasts (RUN-020). Researcher-simulated data in MILCO record structures.

Models are placed at their average rank (1 = best) across the 24 products; a thick bar joins models whose ranks differ by less than the critical difference CD and so are not significantly different (α = 0.05). HW-selected is separated from SARIMA and seasonal naive at both horizons; at h = 3 Prophet is also just separated from seasonal naive.

- File: `report/figures/fig_6_03_cd_diagram.png` (data: `report/figures/fig_6_03_cd_diagram_data.csv`)
- Source: `18_model_comparison.ipynb`, RUN-020; section 6.2 Model comparison and significance; main

### Figure 6.4

**Figure 6.4.** Coverage of the 80% prediction intervals by product and model, one month ahead over 2025 (12 forecasts each). Researcher-simulated data in MILCO record structures.

Each dot is the share of a product's 12 actual values that fell inside the model's 80% interval, with a 95% Wilson interval for that share; the dashed line is the nominal 80%. Filled dots mark products where 80% lies outside the Wilson interval; the panel label gives the pooled coverage over all 288 forecasts.

- File: `report/figures/fig_6_04_interval_coverage.png` (data: `report/figures/fig_6_04_interval_coverage_data.csv`)
- Source: `13_best_model_diagnostics.ipynb`, RUN-015; section 6.3 Prediction intervals and residuals; main

### Figure 6.5

**Figure 6.5.** Production divided by units sold (2023–2025) and by the HW-selected one-month-ahead forecast (2025), with ±10% flags, six focus products. Descriptive analysis for FR-24, not part of the evaluation protocol (RUN-017). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

Black is the after-the-month check against units sold; orange is the planning check against the forecast, which uses actual production in place of a production plan. Red circles are over-production flags and crosses are planning prompts outside the grey ±10% band; shaded months contain an injected event. Each panel has its own y-scale; Sterilised Milk's is wide because its forecasts miss by up to a factor of four.

- File: `report/figures/fig_6_05_production_vs_sales_and_forecast.png` (data: `report/figures/fig_6_05_production_vs_sales_and_forecast_data.csv`)
- Source: `15_production_deviation.ipynb`, RUN-017; section 6.6 Production deviation flags (FR-24); main

### Figure 6.6

**Figure 6.6.** Prophet's MASE with and without the April/December festival regressor for each of the 24 products, one and three months ahead. Researcher-simulated data in MILCO record structures.

Each dot is a product; dots below the dashed line forecast better with the regressor. The gain is not proof of a festival effect, because the dummy marks the same months every year and cannot be separated from seasonality.

- File: `report/figures/fig_6_06_festival_ablation.png` (data: `report/figures/fig_6_06_festival_ablation_data.csv`)
- Source: `14_festival_ablation.ipynb`, RUN-016; section 6.4 Ablation / sensitivity; main

### Figure 6.7

**Figure 6.7.** RQ4: MASE of each condition divided by the same window's long-history clean MASE, four models, rolling windows 2–12. Public reference milk series (1962–1975), not MILCO data.

Each point is one 12-month test window; the bar and number give the median ratio, and values above 1 mean the condition forecast worse than the long clean history. Short histories with rounded values hurt SARIMA and HW-selected most; Prophet's ratios stay near 1 because its clean error is already large.

- File: `report/figures/fig_6_07_rq4_mase_ratio.png` (data: `report/figures/fig_6_07_rq4_mase_ratio_data.csv`)
- Source: `10_rq4_models.ipynb`, RUN-012; section 6.5 Recording precision (RQ4); main

### Figure 6.8

**Figure 6.8.** RQ4: change in one-month-ahead MAPE caused by rounding, against the size of the rounding, short history, 12 windows per model and rounding scheme. Post-hoc summary of RUN-012's locked results (RUN-013). Public reference milk series (1962–1975), not MILCO data.

Each point is one window: the x-axis is how far the recorded values were from the clean ones on average, and the y-axis how much the forecast error grew when the model was trained on the rounded values. Points on the dashed line would mean the rounding passed into the forecast error one-to-one; most points lie below it.

- File: `report/figures/fig_6_08_rq4_error_vs_rounding.png` (data: `report/figures/fig_6_08_rq4_error_vs_rounding_data.csv`)
- Source: `11_rq4_results_table.ipynb`, RUN-013; section 6.5 Recording precision (RQ4); main

### Figure 6.9

**Figure 6.9.** Events caught and false alarms of the production flag for bands from ±1% to ±30%, against sales and against the forecast. Descriptive sensitivity analysis, not part of the evaluation protocol; the band was not chosen from these results (RUN-018). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

Panel (a) shows the share of injected over-production events that each check flags, panel (b) the false alarms per 100 other product-months; the dotted line marks ±10%. Against sales every event is caught with no false alarms from about ±7% to ±13%, while the forecast check catches none of the 2025 events at ±5% or wider.

- File: `report/figures/fig_6_09_band_sweep.png` (data: `report/figures/fig_6_09_band_sweep_data.csv`)
- Source: `16_band_sensitivity.ipynb`, RUN-018; section 6.6 Production deviation flags (FR-24); main

### Figure 6.10

**Figure 6.10.** FR-24 band decision: false alarms and the decision-rule criteria for bands ±5% to ±15%, with three injected shortfall scenarios in 2025. Descriptive; design and rule fixed before the draw, not part of the evaluation protocol (RUN-019). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

Panel (a) shows false alarms per 100 other product-months (not events or shortfall months) for each band; panel (b) shows which criteria each band meets: catch all 9 over-production events and both shortfalls S1 and S2 against sales, with no false alarms. Bands ±7% to ±10% qualify and ±10% is kept; the S3 stockout is invisible against sales and only the forecast check shows it.

- File: `report/figures/fig_6_10_band_decision.png` (data: `report/figures/fig_6_10_band_decision_data.csv`)
- Source: `17_shortfall_band_decision.ipynb`, RUN-019; section 6.6 Production deviation flags (FR-24); main

### Table 6.1

**Table 6.1.** RQ1 summary over the 24 products, one month ahead, 12 rolling origins in 2025: median MASE with range, median MAPE, average rank, products won and products where the model beats seasonal naive. Researcher-simulated data in MILCO record structures.

MASE below 1 means a smaller error than seasonal naive's average in-sample error; the average rank is over the 24 products (1 = best). HW-selected is the default model under protocol rules 9.1 and 9.5 because it has the lowest median MASE.

- File: `report/tables/tab_6_01_rq1_summary.csv`
- Source: `12_rq1_models.ipynb`, RUN-014; section 6.1 Forecast accuracy (RQ1); main

### Table 6.2

**Table 6.2.** MASE of the four models for the six focus products, one month ahead over 2025, with each product's best model. Researcher-simulated data in MILCO record structures.

Values are MASE over 12 rolling forecasts; the best model is the lowest mean MASE, with ties within 0.02 given to the simpler model (protocol rule 9.4).

- File: `report/tables/tab_6_02_focus_mase_by_model.csv`
- Source: `12_rq1_models.ipynb; 13_best_model_diagnostics.ipynb`, RUN-014; RUN-015; section 6.1 Forecast accuracy (RQ1); main

### Table 6.3

**Table 6.3.** Significance of the differences between model pairs, one month ahead: Wilcoxon signed-rank test over products (protocol 9.3), pooled Diebold-Mariano test and Nemenyi critical difference. The DM and Nemenyi columns are a descriptive supplementary comparison of RUN-014's forecasts (RUN-020). Researcher-simulated data in MILCO record structures.

Each result names the better model when the test is significant at 5% after Holm correction, or 'no difference'. All three tests agree that HW-selected beats seasonal naive and SARIMA; HW-selected against Prophet is significant only in the Wilcoxon test, which treats products as independent.

- File: `report/tables/tab_6_03_significance_tests.csv`
- Source: `18_model_comparison.ipynb; 12_rq1_models.ipynb`, RUN-020; RUN-014; section 6.2 Model comparison and significance; main

### Table 6.4

**Table 6.4.** Coverage of the 80% and 95% prediction intervals over all 288 one-month-ahead forecasts, and the factor by which each interval would need widening to reach its nominal coverage. The scale factors are descriptive, measured on the test months (RUN-015). Researcher-simulated data in MILCO record structures.

Coverage is the share of actual values inside the interval; the Wilson range is a 95% interval for that share. A scale above 1 means the intervals are too narrow (HW-selected would need about twice the width); the factors are not to be applied in the tool without their own rule and a fresh test.

- File: `report/tables/tab_6_04_interval_coverage_and_scale.csv`
- Source: `13_best_model_diagnostics.ipynb`, RUN-015; section 6.3 Prediction intervals and residuals; main

### Table 6.5

**Table 6.5.** Seasonality claims from the staff interviews against the monthly sales data (injected events excluded): number of products supporting each claim. Researcher-simulated data in MILCO record structures.

A claim is supported when the STL seasonal index is at least +5% (peak) or at most −5% (low) and is met in at least 2 of 3 years; 'robust' means the answer does not change at 3% or 10%. Agreement is partly by construction, because the simulated data was built from the same interviews.

- File: `report/tables/tab_6_05_interview_claims_vs_data.csv`
- Source: `06_interview_vs_data.ipynb`, RUN-008; section 6.7 Interview claims vs data; main

### Table 6.6

**Table 6.6.** Festival regressor ablation: forecast error with and without the April/December festival dummy, one and three months ahead. SARIMA-festival and Prophet-May–June are descriptive only (RUN-016). Researcher-simulated data in MILCO record structures.

A ratio below 1 means the version with the regressor forecast better; rule 13.5 needs a median ratio below 1, at least 16 of 24 products improved and a Wilcoxon p below 0.05. Only Prophet can be tested on all products: seasonal differencing removes a fixed-month dummy for SARIMA on 23 of 24 products.

- File: `report/tables/tab_6_06_festival_ablation.csv`
- Source: `14_festival_ablation.ipynb`, RUN-016; section 6.4 Ablation / sensitivity; main

### Table 6.7

**Table 6.7.** RQ4: median MASE ratios for shorter history, rounding and both, the amplification of rounding into forecast error, and the 95th-percentile error against the ±10% band. Post-hoc summary of RUN-012's locked results (RUN-013). The band result is consistent with ±10% on simulated data; not validated for MILCO. Public reference milk series (1962–1975), not MILCO data.

Each ratio is the median over the windows of the degraded condition's MASE divided by its reference, with the number of windows where it was worse; (e) is the MAPE change per 1% of rounding error. Rounding, more than shortness, drives the loss for SARIMA and HW-selected, but their one-step errors still stay inside the ±10% band with margin.

- File: `report/tables/tab_6_07_rq4_results.csv`
- Source: `11_rq4_results_table.ipynb`, RUN-013; section 6.5 Recording precision (RQ4); main

### Table 6.8

**Table 6.8.** Sensitivity of the production flag to the band width (±5%, ±10%, ±15%), against sales and against the forecast. Descriptive sensitivity analysis, not part of the evaluation protocol; the band was not chosen from these results (RUN-018). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

An event is caught when its product-month is flagged; a false alarm is a flag in any other month. Against sales ±10% catches all 9 events with no false alarms; the forecast check catches none of the 4 events of 2025 at any of the three bands.

- File: `report/tables/tab_6_08_band_sensitivity.csv`
- Source: `16_band_sensitivity.ipynb`, RUN-018; section 6.6 Production deviation flags (FR-24); main

### Table 6.9

**Table 6.9.** FR-24 band decision: injected over-production events and the three 2025 shortfall scenarios caught at each band, false alarms, and the result of the pre-registered rule. Descriptive; design and rule fixed before the draw, not part of the evaluation protocol (RUN-019). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

S1 is a raw-milk shortage (production × 0.75), S2 a two-month line breakdown (× 0.88) and S3 a stockout (production and sales × 0.80); a band qualifies when it catches all 9 events and S1 and S2 against sales with no false alarms. Bands ±7% to ±10% qualify and ±10% is kept (rule step c).

- File: `report/tables/tab_6_09_shortfall_band_decision.csv`
- Source: `17_shortfall_band_decision.ipynb`, RUN-019; section 6.6 Production deviation flags (FR-24); main

### Table 6.10

**Table 6.10.** Published dairy and food forecasting results next to this study's results; the published figures come from abstracts only and use different data, horizons and error measures. Researcher-simulated data in MILCO record structures. Public reference milk series (1962–1975), not MILCO data.

The first three rows are taken from the studies' abstracts and were not read in full, so their set-up cannot be compared in detail. This study's RQ1 row is the median over 24 simulated products at one month ahead; the RQ4 row is the median over windows 2–12 of the clean, long-history reference series.

- File: `report/tables/tab_6_10_published_dairy_results.csv`
- Source: `12_rq1_models.ipynb; 10_rq4_models.ipynb`, RUN-014; RUN-012; section 6.8 Comparison with published results; main

## Appendix

### Figure A.1

**Figure A.1.** Residuals of each focus product's best model fitted on all 36 months, over time and as autocorrelations at lags 1–12. Residual diagnostics were not pre-specified in protocol v1.0 (RUN-015). Researcher-simulated data in MILCO record structures.

Left panels show residuals over time (in thousand units, or in % for the multiplicative Holt-Winters fit), right panels their autocorrelation with ±1.96/√T bounds; the Ljung-Box p-value tests the first lags jointly. Seasonal naive residuals start in 2024 because they are year-on-year differences; residuals were computed from the saved RUN-022 models without refitting.

- File: `report/figures/fig_A_01_residuals_focus.png` (data: `report/figures/fig_A_01_residuals_focus_data.csv`)
- Source: `13_best_model_diagnostics.ipynb`, RUN-015; section 6.3 Prediction intervals and residuals; appendix

### Figure A.2

**Figure A.2.** Diebold-Mariano tests (Harvey-Leybourne-Newbold correction) for each product and model pair, one month ahead, absolute scaled errors. Descriptive supplementary comparison of RUN-014's forecasts (RUN-020). Researcher-simulated data in MILCO record structures.

Colour shows the unadjusted p-value on a log scale, orange when the first model of the pair had the smaller loss and purple when the second did; * marks p < 0.05 (11 of 144, about 7 expected by chance). None remains significant after the Benjamini-Hochberg adjustment across all 144 tests, so no per-product winner can be shown with 12 forecasts.

- File: `report/figures/fig_A_02_dm_per_product.png` (data: `report/figures/fig_A_02_dm_per_product_data.csv`)
- Source: `18_model_comparison.ipynb`, RUN-020; section 6.2 Model comparison and significance; appendix

### Figure A.3

**Figure A.3.** RQ4 example: one-month-ahead forecasts for the 12 test months of window 12 (1975) under four training conditions, four models. Public reference milk series (1962–1975), not MILCO data.

Black is the clean series; coloured lines are the rolling one-step forecasts after training on the long clean history or on the 36-month short history, clean or rounded. The dotted line marks the first forecast origin; window 12 is the last of the 12 windows and stands for the pattern in the others.

- File: `report/figures/fig_A_03_rq4_example_window.png` (data: `report/figures/fig_A_03_rq4_example_window_data.csv`)
- Source: `10_rq4_models.ipynb`, RUN-012; section 6.5 Recording precision (RQ4); appendix

### Figure A.4

**Figure A.4.** RQ4: 95th percentile of the absolute one-month-ahead error for each model and training condition, against the ±10% flag band (144 forecasts each). Post-hoc summary of RUN-012's locked results (RUN-013). The band result is consistent with ±10% on simulated data; not validated for MILCO. Public reference milk series (1962–1975), not MILCO data.

Markers are the 95th percentile, and the line runs from the median to the largest error; the shaded area is the 5% margin and the dashed line the ±10% band. None of the 3,456 forecasts misses by more than 10%, so forecast error alone would rarely trigger the flag on this series.

- File: `report/figures/fig_A_04_rq4_p95_error_vs_band.png` (data: `report/figures/fig_A_04_rq4_p95_error_vs_band_data.csv`)
- Source: `11_rq4_results_table.ipynb`, RUN-013; section 6.5 Recording precision (RQ4); appendix

### Figure A.5

**Figure A.5.** Production against units sold and against the HW-selected one-month-ahead forecast for all 288 product-months of 2025. Descriptive analysis for FR-24, not part of the evaluation protocol (RUN-017). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

Each point is a product-month; the grey bands are ±10% on each check. The four injected events are far right of the band against sales but inside it against the forecast, because the events are demand drops with normal production and the forecast does not know about them.

- File: `report/figures/fig_A_05_production_vs_sales_and_forecast_scatter.png` (data: `report/figures/fig_A_05_production_vs_sales_and_forecast_scatter_data.csv`)
- Source: `15_production_deviation.ipynb`, RUN-017; section 6.6 Production deviation flags (FR-24); appendix

### Figure A.6

**Figure A.6.** Distribution of the production ratio against sales (864 product-months, 2023–2025) and against the HW-selected forecast (288, 2025), with injected events in red. Descriptive sensitivity analysis, not part of the evaluation protocol (RUN-018). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

Against sales the 9 events sit 13.6–25% above 1 while every other month stays within 6.4%, so any band in between separates them perfectly; against the forecast the events mix with ordinary months. Counts use a symmetric log scale so that single months stay visible; ratios outside 0.5–1.58 are drawn in the edge bins.

- File: `report/figures/fig_A_06_ratio_distributions.png` (data: `report/figures/fig_A_06_ratio_distributions_data.csv`)
- Source: `16_band_sensitivity.ipynb`, RUN-018; section 6.6 Production deviation flags (FR-24); appendix

### Figure A.7

**Figure A.7.** Production ratios before and after the three injected 2025 shortfalls (S1 raw-milk shortage, S2 line breakdown, S3 stockout), against sales and against the forecasts. Descriptive test of the FR-24 band, not part of the evaluation protocol (RUN-019). The band result is consistent with ±10% on simulated data; not validated for MILCO. Researcher-simulated data in MILCO record structures.

Arrows run from the ratio in the unchanged data to the ratio after the shortfall; a shortfall is caught when the filled marker falls below the lower band edge (dotted line at 0.90 for ±10%; the shaded area spans ±5% to ±15%). S2's weaker month (0.898 against sales) is caught at ±10% only narrowly, and S3 cannot be seen against sales because sales fell with production.

- File: `report/figures/fig_A_07_shortfall_ratios.png` (data: `report/figures/fig_A_07_shortfall_ratios_data.csv`)
- Source: `17_shortfall_band_decision.ipynb`, RUN-019; section 6.6 Production deviation flags (FR-24); appendix

### Table A.1

**Table A.1.** Best model for each product by protocol rule 9.4 (lowest mean MASE one month ahead; ties within 0.02 go to the simpler model), with the runner-up and the default model's MASE. Researcher-simulated data in MILCO record structures.

HW-selected is best for 15 products, seasonal naive for 5 and Prophet for 4; SARIMA is never best. Sterilised Milk's high MAPE reflects its irregular series.

- File: `report/tables/tab_A_01_best_model_per_product.csv`
- Source: `13_best_model_diagnostics.ipynb`, RUN-015; section 6.1 Forecast accuracy (RQ1); appendix

### Table A.2

**Table A.2.** Residual checks for each product's best model and for HW-selected on every product: Ljung-Box test, bias test and largest autocorrelation, fitted on all 36 months. Residual diagnostics were not pre-specified in protocol v1.0; the false-rejection column is a post-hoc simulation (RUN-015). Researcher-simulated data in MILCO record structures.

Ljung-Box uses lag min(24, T/5) with the model's parameters removed from the degrees of freedom; Holm p-values adjust within each group. The post-hoc simulation shows that a correct HW model is rejected about 40% of the time at T = 36, so single rejections say little.

- File: `report/tables/tab_A_02_residual_checks.csv`
- Source: `13_best_model_diagnostics.ipynb`, RUN-015; section 6.3 Prediction intervals and residuals; appendix

### Table A.3

**Table A.3.** Diebold-Mariano tests with the Harvey-Leybourne-Newbold correction for every product and model pair, one and three months ahead, absolute scaled errors. Descriptive supplementary comparison of RUN-014's forecasts; h = 3 results are unreliable with 10 overlapping forecasts (post-hoc simulation, RUN-020). Researcher-simulated data in MILCO record structures.

A negative mean loss difference means model A had the smaller error. Holm p-values adjust within each product and BH p-values across all 144 tests of a horizon.

- File: `report/tables/tab_A_03_dm_per_product.csv`
- Source: `18_model_comparison.ipynb`, RUN-020; section 6.2 Model comparison and significance; appendix

### Table A.4

**Table A.4.** Full RQ1 accuracy metrics for every product, model (main and secondary), horizon (1, 3 and 1–3 months) and scoring (all months, events excluded). Researcher-simulated data in MILCO record structures.

MASE is scaled by seasonal naive's in-sample error of each product; coverage and width describe the 80% and 95% prediction intervals. Secondary models (HW-additive, HW-multiplicative, SARIMA-alt, Prophet without regressor) are reported for completeness and were not used to choose the default.

- File: `report/tables/tab_A_04_rq1_metrics_per_product.csv`
- Source: `12_rq1_models.ipynb`, RUN-014; section 6.1 Forecast accuracy (RQ1); appendix
