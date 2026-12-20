# RQ4 design note: coarse and short data

RQ4 asks how much forecast accuracy is lost when records are coarse and short. The experiment uses versions of a public reference series whose true values are known. **No model has been fitted yet.** The rules below were fixed before any forecasting.

They follow the evaluation protocol, `docs/evaluation_protocol.md` ([evaluation_protocol.md](evaluation_protocol.md)): section 1.4 (reference series), sections 2.1–2.2 (rolling origin) and section 12 (RQ4 experiment, v1.1). The protocol also sets the models, metrics and summaries for RQ4. If this note and the protocol ever differ, the protocol applies.

## Source

| | |
|---|---|
| Series | Milk production, pounds per cow, monthly, January 1962 to December 1975 (168 months). Public data, not MILCO data |
| Input file | `data/raw/Reference_Monthly_Milk_Production_1962-1975.xlsx` |
| SHA-256 | `287c07b2035e420e47f8e27c2e255b095414464e82d8d66dcd36e7fac71ed506` |
| Notebook | `notebooks/09_reference_versions.ipynb` |
| Run on top of commit | `a9886f026c56238751397db76bc95a61b82c2de5` |
| Notebook's own commit | `git log -1 --format=%H -- notebooks/09_reference_versions.ipynb` (a commit can't contain its own hash) |
| Range and mean | 553 to 969 lb, mean 754.7 lb |

## Versions

| Version | Content | Windows | History |
|---|---|---|---|
| V1 | clean: the series as is | full series | full |
| V2a | rounded to the nearest 25 lb | full series | full |
| V2b | rounded to 5% steps | full series | full |
| V3 | clean, 36-month windows | 1–12 | short and long |
| V4a | V2a values in the V3 windows | 1–12 | short |
| V4b | V2b values in the V3 windows | 1–12 | short |

## Rounding rules

- **V2a, coarse unit:** the nearest 25 lb, about 3% of the series mean, mimicking records kept in round numbers.
- **V2b, 5% steps:** the nearest power of 1.05, `1.05 ** round(log(y) / log(1.05))`, so each value is within about ±2.5% of the truth. The step grows with the value and is about 38 lb at the mean.
- The full series is rounded first and then cut into windows, so a month has the same rounded value in every window.

| Scheme | Mean abs. error | Max abs. error | Distinct values (clean → recorded) | Months changed |
|---|---|---|---|---|
| V2a | 6.56 lb (0.89%) | 12.00 lb (2.04%) | 142 → 18 | 95.8% |
| V2b | 9.22 lb (1.22%) | 21.32 lb (2.36%) | 142 → 13 | 100.0% |

Powers of 1.05 aren't whole numbers, so V2b changes every month by at least a fraction of a pound.

## Windows and train/test split

Window *w* starts in January of 1961 + *w* and lasts 36 months, so it covers January to December three times, like the Digana data. Months 1–24 are train and months 25–36 are test (12 targets), mirroring the Digana rolling-origin design ([evaluation_protocol.md](evaluation_protocol.md), sections 2.1–2.2 and 12.3).

| Window | Start | Train end | Test months | Train months, long counterpart |
|---|---|---|---|---|
| 1 | Jan 1962 | Dec 1963 | Jan 1964 – Dec 1964 | 24 |
| 2 | Jan 1963 | Dec 1964 | Jan 1965 – Dec 1965 | 36 |
| 3 | Jan 1964 | Dec 1965 | Jan 1966 – Dec 1966 | 48 |
| 4 | Jan 1965 | Dec 1966 | Jan 1967 – Dec 1967 | 60 |
| 5 | Jan 1966 | Dec 1967 | Jan 1968 – Dec 1968 | 72 |
| 6 | Jan 1967 | Dec 1968 | Jan 1969 – Dec 1969 | 84 |
| 7 | Jan 1968 | Dec 1969 | Jan 1970 – Dec 1970 | 96 |
| 8 | Jan 1969 | Dec 1970 | Jan 1971 – Dec 1971 | 108 |
| 9 | Jan 1970 | Dec 1971 | Jan 1972 – Dec 1972 | 120 |
| 10 | Jan 1971 | Dec 1972 | Jan 1973 – Dec 1973 | 132 |
| 11 | Jan 1972 | Dec 1973 | Jan 1974 – Dec 1974 | 144 |
| 12 | Jan 1973 | Dec 1974 | Jan 1975 – Dec 1975 | 156 |

- **Overlap:** consecutive windows share 24 months. The test years don't overlap, but one window's test year is training data for the next two windows, so the 12 results aren't independent.
- **Full-length versions (V1, V2a, V2b):** train is the first 144 months (to December 1973) and test is the last 24 ([evaluation_protocol.md](evaluation_protocol.md), section 1.4).

## Short against long

See [evaluation_protocol.md](evaluation_protocol.md), sections 12.2 and 12.6.

Each V3 window has a long counterpart: the clean history from January 1962 to the same training end, with the same 12 test months. Short and long training can then be compared on identical targets.

Window 1 has no extra history, so its long and short versions are the same. It is flagged (`long_equals_short` in the summary table) and should be left out of the short-against-long comparison.

## Scoring rule

See [evaluation_protocol.md](evaluation_protocol.md), section 12.5.

- **Primary:** every test target is scored against the clean value (`value_clean`). Rounding applies only to the inputs, because the question is how much accuracy coarse records lose relative to the truth.
- **Secondary:** scoring against the recorded value (`value_recorded`) can be reported as well, labelled as secondary.

## Outputs

- `data/processed/reference_versions.csv`: 3,024 rows in long format (not tracked by Git; rebuild it by running the notebook).
- `results/tables/reference_versions_summary.csv`: one row per version, window and history.
- `results/figures/fig_reference_versions.png`
