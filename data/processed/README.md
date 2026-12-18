# data/processed

Cleaned and aggregated data produced by notebooks or scripts.

- `unified_monthly_wide.csv` – intermediate product-month table, made by `notebooks/01_reshape_unified.ipynb`.
- `digana_monthly_clean.csv` – final clean dataset (864 product-months, simulated data), made by `notebooks/03_clean_dataset.ipynb`. Load it with `load_monthly()` from `src.data_rules`. Its columns are described in [docs/data_dictionary.md](../../docs/data_dictionary.md).
