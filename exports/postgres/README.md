# PostgreSQL export (RUN-022)

**Researcher-simulated data in MILCO record structures, not real MILCO data.**

Made by `notebooks/19_export_models_and_forecasts.ipynb` on 2026-12-25T18:09:27+00:00 (UTC), on top of commit `811c08d`, protocol v1.0.
The models it uses are in `models/RUN-022/` (see `manifest.csv` there).

## Tables

| Table | Rows | What it holds |
|---|---|---|
| `products` | 24 | One row per product (`product_key` = product + size): section, shelf life (short/long), unit cost in Dec 2025 (cost basis, Rs), best model (RUN-015) and default model (HW-selected), data origin. |
| `forecasts` | 825 | One row per product × model × origin × target month. 726 backtest rows: RUN-014's rolling forecasts for Jan–Dec 2025 at h = 1 and 3, for each product's best model and HW-selected, copied without refitting. 99 future rows: Jan–Mar 2026 (h = 1–3, origin Dec 2025) from the saved final models. |
| `production_flags` | 1152 | 864 `sales` rows (every product-month 2023–2025): the FR-24 flag after the month, production vs units sold. 288 `forecast_prompt` rows (2025): a planning prompt before the month, production vs the HW-selected h = 1 forecast. Band ±10% (over above 1.10, under below 0.90). |

Flags: forecast_prompt plan_above_expected_demand 14; forecast_prompt plan_below_expected_demand 9; forecast_prompt within 265; sales over_production 9; sales within 855.

## How to load

```
createdb digana
cd exports/postgres
psql -d digana -v ON_ERROR_STOP=1 -f schema.sql
```

`schema.sql` creates the three tables (primary keys, foreign keys to `products`, CHECK constraints for the flag values and for lower ≤ value ≤ upper and lower_95 ≤ lower_80). It then loads the CSV files with psql's `\copy` (FORMAT csv, HEADER true, NULL ''), in one transaction. Load test: not tested: psql isn't installed on this computer, so schema.sql was not loaded into PostgreSQL.

## Notes

- **Two intervals (D-07).** Which 80% interval the tool shows is undecided (D-07), so `forecasts` has both: the model's own interval (`lower_80`, `upper_80`, plus `lower_95`, `upper_95`) and seasonal naive's 80% interval for the same origin and target (`snaive_lower_80`, `snaive_upper_80`).
- **Forecast prompt caveat.** The data has no production plan, so `forecast_prompt` compares *actual* production with the forecast in place of a plan. In the tool it would compare the plan.
- **Lower bounds can be negative.** They are the models' own intervals, not truncated at 0 (16 rows at 95%, 15 at 80%).
- **Shelf life** is a category. `short` means yoghurt, the only section with expired unsold stock in the data. `long` means every other section. No data file gives shelf life in days.
- **Format.** UTF-8, comma-separated, header row, ISO dates, empty string for NULL, booleans `true`/`false`. Forecast units and money have 2 decimals; actual and production units are whole; `ratio` has 6 decimals and `deviation_pct` 4.
- **Cost basis.** Money is at cost (0.68 × the shop price), not revenue.
- `created_at` is the RUN-022 export time and the commit above is the one RUN-022 ran on. Both are fixed in the notebook (`RUN_TIMESTAMP`, `RUN_COMMIT`), so a rerun gives byte-identical files.

## SHA-256

| File | SHA-256 |
|---|---|
| `products.csv` | `8981ebf759ba8b0e5be9ce0405087b51e38245e965186d9395e18007161c88ab` |
| `forecasts.csv` | `2b7ca13f04fb9faa47c91054c825fe51b1005f237fb887973e8f01f1a69afd34` |
| `production_flags.csv` | `10cc5806c68688d52a9fdda5e04978d21a04f4d42f854dad8254ead6ac2f01a8` |
| `schema.sql` | `0346adc4dc73b81e1914433e2a68d125e7216d25330a909f31df47028308603f` |
