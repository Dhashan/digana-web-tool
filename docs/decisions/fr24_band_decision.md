# FR-24 band decision: under-production test and final band

Decision record for the over/under-production flag (FR-24). Researcher-simulated data in MILCO record structures, with test events and test shortfalls added by the researcher. Not real MILCO data.

## Design (fixed before results)

Written on 21 Dec 2026 and committed before any product or month was drawn and before any shortfall was injected. Nothing in this section may be changed after results are seen.

**What was already known.** Notebook 16 (RUN-018, commit 820210c) had shown that, against sales, whole-number bands from ±7% to ±13% catch all 9 over-production events with no false alarm. This test can therefore only narrow that range, by adding the under-production side. How the shortfalls would score was not known.

### 1. Data

- `data/processed/digana_monthly_clean.csv` (SHA-256 `0c698f87063026d2c955747e823fe9b11ea6307e0c1de10a2d8cb8df143976ce`) is copied to `data/processed/digana_monthly_shortfall_test.csv`. The clean file is never modified.
- The copy has one extra column, `injected_scenario`: empty, S1, S2 or S3. Injected rows have `data_origin` = "simulated + injected shortfall (test only)".
- Waste units and the factory's other loss columns stay unchanged. The cost columns of the changed rows are recalculated at cost basis (units × `unit_cost_rs`).
- Changed quantities are rounded to whole units.

### 2. Scenarios (all in 2025)

| Scenario | Production (`net_products`) | Sales (`units_sold`) | Duration |
|---|---|---|---|
| **S1** raw-milk shortage | × 0.75 | unchanged | 1 month |
| **S2** line breakdown | × 0.88 | unchanged | 2 consecutive months |
| **S3** stockout with lost sales | × 0.80 | × 0.80 | December 2025 only, so no later forecast origin would have seen the reduced sales |

### 3. Choosing products and months

- **Allowed products (19):** all except Sterilised Milk (its forecast is too noisy) and the four products with an over-production event in 2025 (both set yoghurts, Mixed Berry 500 ml, Coffee & Cookies 500 ml).
- **Allowed months for S1 and S2:** the months of 2025 that are not within 1 month of any existing event, for any product. The 2025 events are in July and November, which leaves January to May and September. S2 needs two consecutive allowed months, so it can start in January, February, March or April.
- **S3 is fixed in December 2025.** December is within 1 month of the November events, so S3 is an exception to the month rule. Those events belong to other products, which are excluded.
- **Draw:** `numpy.random.default_rng(2026)`. From the allowed products in alphabetical order, draw 3 different products; they are given to S1, S2 and S3 in the order drawn. If none of them is a focus product, draw 3 again with the same generator, at most 10 draws in all, and log every draw. If no draw includes a focus product, keep the last one and say so. Then draw the month of S1, and then the start month of S2.

### 4. Scoring

- **Definitions** as in notebook 16: "over" if r > 1 + b, "under" if r < 1 − b, otherwise "within".
- **Checks:** against sales (production ÷ sales, 2023–2025); against the forecast (production ÷ one-month-ahead HW-selected forecast from RUN-014, 2025); and, as a secondary check, against each product's best-model forecast.
- **No refitting is needed.** S1 and S2 don't change sales, and S3 changes sales only in the last month, so the training data before every target month is unchanged.
- **Shortfall caught:** every injected month of it is flagged "under".
- **Over-production event caught:** its product-month is flagged "over".
- **False alarm:** a flag in any product-month that is neither an event nor injected.

### 5. Decision rule

- **(a)** Candidates: symmetric bands ±b, with b from 5% to 15% in steps of 1 point.
- **(b)** Using the check **against sales**, keep only the bands that catch all 9 over-production events **and** both S1 and S2, with zero false alarms over 2023–2025. S3 is not required, because it is expected to be undetectable against sales by construction: production and sales fall together.
- **(c)** If ±10% is among them, keep ±10%: it is the current FR-24 value, and there is no reason to change it. Otherwise choose the band closest to the middle of the range that qualifies, rounded to the nearest whole %. If the middle is exactly between two whole numbers, take the one closer to 10%.
- **(d)** If no band qualifies, choose none. Report the trade-off between events missed and false alarms per band, and stop for a decision by the researcher.
- **(e)** The check against the forecast doesn't choose the band. It is reported as the planning prompt, including whether it catches S3.

**Expected difficulty.** Ordinary ratios against sales lie between 0.952 and 1.064 (RUN-018). A 12% cut therefore gives a ratio between about 0.84 and 0.94, depending on the month drawn, so S2 may be missed at ±10% or even at every band that has no false alarms. That is a possible result of this test, not a reason to change it.

### 6. Cautions

- The shortfall sizes were set by the researcher to straddle the candidate bands. They were not taken from MILCO.
- There are only 3 shortfalls. Their placement is random, but there are too few of them to give a detection rate.
- The other months of the clean data are unusually tight (RUN-018), so the separation is probably cleaner than in real records.

## Results and decision

Written by `notebooks/17_shortfall_band_decision.ipynb` from its tables, after the design above was committed (e509323).

**Decision: the FR-24 band stays ±10%** (rule step (c), first part). ±10% is one of the bands that qualify, so the current value stays.

### The rule, step by step

- **(a) Candidates:** ±5% to ±15%.
- **(b) Removed for missing an over-production event:** ±14% and ±15%. **For missing S1 or S2:** ±11% to ±15%. **For false alarms:** ±5% and ±6%. **Bands that qualify: ±7% to ±10%.**
- **(c)** ±10% is one of the bands that qualify, so the current value stays.
- **(e) The check against the forecast** didn't choose the band. It catches S3 at ±5% to ±15%.

| Band | Over-production events (sales) | S1 (sales) | S2 (sales) | False alarms (sales) | Qualifies | S1 / S2 / S3 (HW forecast) | False alarms (HW forecast) |
|---|---|---|---|---|---|---|---|
| ±5% | 9 of 9 | yes | yes | 81 | no | yes / yes / yes | 101 |
| ±6% | 9 of 9 | yes | yes | 28 | no | yes / yes / yes | 82 |
| ±7% | 9 of 9 | yes | yes | 0 | **yes** | yes / yes / yes | 69 |
| ±8% | 9 of 9 | yes | yes | 0 | **yes** | yes / yes / yes | 49 |
| ±9% | 9 of 9 | yes | yes | 0 | **yes** | yes / yes / yes | 36 |
| **±10%** | 9 of 9 | yes | yes | 0 | **yes** | yes / yes / yes | 23 |
| ±11% | 9 of 9 | yes | no | 0 | no | yes / yes / yes | 21 |
| ±12% | 9 of 9 | yes | no | 0 | no | yes / no / yes | 19 |
| ±13% | 9 of 9 | yes | no | 0 | no | yes / no / yes | 18 |
| ±14% | 7 of 9 | yes | no | 0 | no | yes / no / yes | 18 |
| ±15% | 4 of 9 | yes | no | 0 | no | yes / no / yes | 14 |

![Band decision](../../results/figures/fig_band_decision.png)

### The three shortfalls

The products and months were drawn with seed 2026 (1 draw). "Caught" lists the bands that flag every injected month of the shortfall as "under".

| Scenario | Type | Product | Month | Ratio, sales | Caught (sales) | Ratio, HW forecast | Caught (HW forecast) | Ratio, best model | Caught (best model) |
|---|---|---|---|---|---|---|---|---|---|
| S1 | raw-milk shortage | Cheese Spread 170 g | March 2025 | 0.774 | ±5% to ±15% | 0.777 | ±5% to ±15% | 0.810 | ±5% to ±15% |
| S2 | line breakdown | Real Strawberry Ice Cream 500 ml | January and February 2025 | 0.840 and 0.898 | ±5% to ±10% | 0.882 and 0.855 | ±5% to ±11% | 0.882 and 0.855 | ±5% to ±11% |
| S3 | stockout with lost sales | Ice Cup (Vanilla/Strawberry/Chocolate) 80 ml (focus) | December 2025 | 0.982 | no band | 0.806 | ±5% to ±15% | 0.806 | ±5% to ±15% |

- **S1 (25% cut)** is caught against sales at ±5% to ±15%.
- **S2 (12% cut)** is caught against sales at ±5% to ±10%. The limit is set by its weaker month: a ratio of 0.898 is seen only by bands narrower than 10.2%. Before the cut, the two ratios were 0.954 and 1.020, so the same 12% cut in other months could score differently.
- **S3 (stockout with lost sales)** is not caught against sales at any band: production and sales fell together, so their ratio is still 0.982. Against the forecast the ratio is 0.806, and it is caught at ±5% to ±15%.

![The injected shortfalls](../../results/figures/fig_shortfall_ratios.png)

### How much the draw mattered (added after the results; not part of the rule)

S2 passes ±10% only narrowly, so the same cuts were repeated for every allowed product and month (114 placements for S1 and 76 for S2). Share caught against sales:

| Band | S1, 25% cut | S2, 12% cut in both months |
|---|---|---|
| ±5% | 100% | 100% |
| ±6% | 100% | 100% |
| ±7% | 100% | 92% |
| ±8% | 100% | 79% |
| ±9% | 100% | 54% |
| **±10%** | 100% | 43% |
| ±11% | 100% | 32% |
| ±12% | 100% | 22% |
| ±13% | 100% | 14% |
| ±14% | 100% | 5% |
| ±15% | 100% | 4% |

- **A 25% cut is caught in every placement at every band up to ±15%.**
- **A 12% cut is caught in both months in only 43% of the placements at ±10%,** against 92% at ±7%. At least one of the two months is flagged in 84% of them. The drawn placement was a favourable one.
- **So "±10% catches S2" is true for this draw, not in general.** A band of ±10% is reliable for large shortfalls. For shortfalls close to its own size, it depends on the month.

### What this means for the design of FR-24

1. **The check against sales flags over- and under-production after the month,** at ±10%.
2. **It can't see a stockout.** When customers find no stock, recorded sales fall with production and the ratio looks normal. Only the check against the forecast can show an S3-type loss.
3. **The planning prompt should therefore warn in both directions:** when production is well above expected demand, and also when it is **well below** it.
4. **The prompt stays a prompt.** At ±10% it raises 23 false alarms in 2025, 9 of them "under", so it should ask for a check, not report a shortfall.

### Cautions

- **The shortfall sizes were set by the researcher** to straddle the candidate bands. They were not taken from MILCO.
- **Only 3 shortfalls, with random but few placements.** This shows whether a type of shortfall can be seen, not how often it would be.
- **The clean data's other months are unusually tight** (RUN-018), so the separation is probably cleaner than in real records.
- **Part of the outcome was known in advance.** RUN-018 had already shown which bands catch the over-production events with no false alarm; only the shortfall side was open.

### Follow-up

- **Recheck on real MILCO records.** Before relying on ±10%, repeat the over-production, shortfall and false-alarm counts on real records, if they become available.
