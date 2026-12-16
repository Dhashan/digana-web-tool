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
```

## Folder layout

```text
Digana Web Tool/
├── data/
│   ├── raw/          – original dataset files exactly as received (never edited)
│   └── processed/    – cleaned and aggregated data produced by notebooks or scripts
├── notebooks/        – Jupyter notebooks (exploration, RO1 model comparison)
├── src/              – Python source code (data loading, forecasting, later the FastAPI backend)
├── results/
│   ├── figures/      – charts saved for the report
│   └── tables/       – result tables (CSV) saved for the report
├── models/           – saved trained models (joblib files)
├── .gitignore
└── README.md
```

The contents of `data/raw/`, `data/processed/` and `models/` are not tracked by Git, apart from their `.gitkeep` and `README.md` files.
