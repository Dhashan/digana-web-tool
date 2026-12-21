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
