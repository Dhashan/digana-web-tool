# Production Planning and Demand Forecasting Tool – MILCO Digana

This final-year project is a web-based production planning and demand forecasting tool for MILCO Digana. It will compare time series forecasting models, use them to forecast product demand, and present the results in a web interface to support production planning. Development uses researcher-simulated data in MILCO's record structures, not real factory figures.

## Tech stack

- **Forecasting models:** Python (statsmodels, Prophet)
- **Backend:** FastAPI
- **Frontend:** React + Chart.js
- **Database:** PostgreSQL

## Setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m ipykernel install --user --name digana-venv --display-name "Python (Digana .venv)"
```

The notebooks use the "Python (Digana .venv)" kernel registered by the last command.

Run notebooks/01_reshape_unified.ipynb and then notebooks/03_clean_dataset.ipynb before pytest; 6 tests skip until the processed CSV files exist.

## Data rules

Both rules are enforced in `src/data_rules.py` and tested in `tests/test_data_rules.py`.

1. **Damage is already counted inside Waste Units.** Damaged units are recorded both in the production Damage column and in the laboratory's waste records. Total waste is `waste_units` on its own: never add `damage` to it. Use `total_waste_units()` for totals and `waste_breakdown()` to show damage as part of waste.
2. **Values are at cost, not revenue.** Every unit value is cost basis (0.68 × the shop price), so the value columns are named `unit_cost_rs`, `sales_cost_rs` and `waste_cost_rs`. They must not be labelled or used as revenue, income or margin. Revenue can only be estimated with `estimate_revenue()`, which gives `revenue_shop_est_rs`.

Notebooks and the backend must load the data with `load_monthly()` from `src.data_rules`, not with `pd.read_csv`.

Exceptions: 01_reshape_unified.ipynb creates the processed CSV, and 02_data_quality.ipynb verifies that file against the raw sources, so both read files directly. Every notebook from 03 on loads data with load_monthly().

## Folder layout

```text
Digana Web Tool/
├── data/
│   ├── raw/          – original dataset files exactly as received (never edited)
│   └── processed/    – cleaned and aggregated data produced by notebooks or scripts
│       └── digana_monthly_clean.csv – final clean dataset (notebook 03; load with load_monthly())
├── docs/
│   └── data_dictionary.md – data dictionary for the clean dataset (also as .csv)
├── notebooks/        – Jupyter notebooks (exploration, RO1 model comparison)
├── src/              – Python source code (data loading, forecasting, later the FastAPI backend)
├── results/
│   ├── figures/      – charts saved for the report
│   └── tables/       – result tables (CSV) saved for the report
├── models/           – saved trained models (joblib files)
├── tests/            – pytest tests for the data rules (test_data_rules.py)
├── .gitattributes    – LF line endings for notebooks and Python files
├── .gitignore        – keeps data, models, environments and caches out of Git
├── pytest.ini        – pytest settings (test folder, import path)
├── requirements.txt          – runtime packages, pinned
├── requirements-dev.txt      – runtime + notebook and test packages
├── requirements-lock.txt     – full pinned environment, to rebuild it exactly
└── README.md
```

The contents of `data/raw/`, `data/processed/` and `models/` are not tracked by Git, apart from their `.gitkeep` and `README.md` files.
