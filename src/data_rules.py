"""Data rules for the MILCO Digana product-month data.

Every notebook from 03 on and the FastAPI backend must load data through
load_monthly(), so that both rules below are applied and checked in one place.

Rule 1 - Damage is already counted inside Waste Units.
    Damaged units removed at the factory are recorded twice: in the production
    Damage column and in the laboratory's waste records. waste_units therefore
    already includes damage. Total waste is waste_units on its own; damage is a
    breakdown of waste, never something to add to it.

Rule 2 - Values are at cost, not revenue.
    Every unit value is cost basis: 0.68 x the shop price (e.g. UHT Milk Full
    Cream 450 ml = Rs 153 against a Rs 225 shop price). sales_cost_rs is the cost
    of goods sold and waste_cost_rs is waste at cost. Neither may be labelled or
    used as revenue, income, profit or margin. Revenue can only be estimated,
    with estimate_revenue(), and the result is always marked "_est".

This module also holds the dataset's shape (MONTHS, N_PRODUCTS, ...) and its
column names, so notebooks and tests import them instead of repeating them.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

# --- Dataset shape -----------------------------------------------------------

MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]
N_PRODUCTS = 24                   # products, identified by Product + Size
N_MONTHS = 36                     # January 2023 to December 2025
N_ROWS = N_PRODUCTS * N_MONTHS    # 864 product-months
FIRST_DATE = "2023-01-01"
LAST_DATE = "2025-12-01"
N_PRODUCTS_WITH_LAB_DAMAGE = 6    # UHT, sterilised milk and yoghurt record lab sample and damage

# --- Value basis (Rule 2) ----------------------------------------------------

# Ratio of cost to shop price used for every unit value in the
# 14 Dec 2026 cost-basis version of the dataset (unit value = 0.68 x shop price).
COST_TO_SHOP_RATIO = 0.68
VALUE_BASIS = f"cost ({COST_TO_SHOP_RATIO} x shop price)"

# --- Column names ------------------------------------------------------------

# Measure names in the unified dataset's "Long Format" sheet -> processed CSV columns
LONG_MEASURE_TO_COLUMN = {
    "Net Products": "net_products",
    "Lab Sample": "lab_sample",
    "Damage": "damage",
    "Units Sold": "units_sold",
    "Unit Value": "unit_value_rs",
    "Sales Value": "sales_value_rs",
    "Waste Units": "waste_units",
    "Waste Value": "waste_value_rs",
    "Expired Unsold Units": "expired_unsold_units",
}
# Column names in the unified dataset's "Monthly Product Table" sheet -> processed CSV columns
MONTHLY_TABLE_TO_COLUMN = {
    "Net Products": "net_products",
    "Lab Sample": "lab_sample",
    "Damage": "damage",
    "Units Sold": "units_sold",
    "Unit Value (Rs)": "unit_value_rs",
    "Sales Value (Rs)": "sales_value_rs",
    "Waste Units": "waste_units",
    "Waste Value (Rs)": "waste_value_rs",
    "Expired Unsold Units": "expired_unsold_units",
}
MEASURE_COLUMNS = list(LONG_MEASURE_TO_COLUMN.values())
# Measures counted in units (whole numbers); lab_sample and damage may be NaN
COUNT_COLUMNS = ["net_products", "lab_sample", "damage", "units_sold",
                 "waste_units", "expired_unsold_units"]
ID_COLUMNS = ["product_id", "date", "period_type", "Year", "Month", "Section", "Product", "Size"]
# Columns of the intermediate file written by notebook 01 (unified_monthly_wide.csv)
WIDE_COLUMNS = ID_COLUMNS + MEASURE_COLUMNS

# Rule 2: money columns are renamed on loading so the cost basis is part of the name
COST_COLUMN_RENAMES = {
    "unit_value_rs": "unit_cost_rs",
    "sales_value_rs": "sales_cost_rs",
    "waste_value_rs": "waste_cost_rs",
}
# Old column names (intermediate file) -> names in the clean file. load_monthly() renames
# each one only if it is present, so it reads both files.
LEGACY_RENAMES = {
    "Year": "year", "Month": "month", "Section": "section", "Product": "product", "Size": "size",
    **COST_COLUMN_RENAMES,
}

# --- Clean dataset (notebook 03) -----------------------------------------------

DATA_ORIGIN = "simulated"
DATASET_VERSION = "unified_2023-2025_cost-basis_2026-12-14"
# Columns of the clean file, in order
CLEAN_COLUMNS = [
    "date", "period_type", "year", "month", "section", "product", "size", "product_id",
    *[COST_COLUMN_RENAMES.get(c, c) for c in MEASURE_COLUMNS],
    "data_origin", "dataset_version",
]
# Columns load_monthly() requires (after renaming); data_origin and dataset_version are optional
LOADED_COLUMNS = [c for c in CLEAN_COLUMNS if c not in ("data_origin", "dataset_version")]

# Wording used in the data dictionary, kept here with the rules it describes
VALUE_BASIS_NOTE = (
    f"All money values are at cost: {COST_TO_SHOP_RATIO} × the shop price (e.g. UHT Milk Full Cream "
    "450 ml: Rs 153 cost vs Rs 225 shop). They are not revenue, income, profit or margin."
)
RULE_1_NOTE = "damage is already included in waste_units; never add them together."

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WIDE_PATH = "data/processed/unified_monthly_wide.csv"     # intermediate, made by notebook 01
CLEAN_PATH = "data/processed/digana_monthly_clean.csv"    # final clean file, made by notebook 03
DEFAULT_MONTHLY_PATH = CLEAN_PATH

_REVENUE_WORDS = re.compile(r"revenue|income|margin|profit", re.IGNORECASE)


def load_monthly(path: str | Path = DEFAULT_MONTHLY_PATH) -> pd.DataFrame:
    """Load the product-month table with both data rules applied.

    This is the approved way to load the data; don't use pd.read_csv directly.
    The default is the clean file made by notebook 03 (CLEAN_PATH). It also reads
    the intermediate file made by notebook 01 (WIDE_PATH), and returns the same
    column names for both.

    - Renames old column names to the clean ones (LEGACY_RENAMES), each only if
      it is present: Year -> year and so on, and, for Rule 2, unit_value_rs,
      sales_value_rs and waste_value_rs -> unit_cost_rs, sales_cost_rs and
      waste_cost_rs, so the cost basis is in the column name.
    - Checks that every column in LOADED_COLUMNS is present, including lab_sample
      and damage, and raises a ValueError naming any that are missing. Extra
      columns, such as data_origin and dataset_version, are kept.
    - Stores df.attrs["value_basis"] = VALUE_BASIS (Rule 2).
    - Rule 1, Rule 2 and the date checks: calls validate_rules() before returning.

    A relative path is resolved against the project root, so this works from
    notebooks/ as well as from the root. A missing file raises FileNotFoundError.
    """
    path = Path(path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found: create it by running notebooks/01_reshape_unified.ipynb, "
            "then notebooks/03_clean_dataset.ipynb."
        )
    df = pd.read_csv(path)

    clashes = [f"{old}/{new}" for old, new in LEGACY_RENAMES.items() if old in df.columns and new in df.columns]
    if clashes:
        raise ValueError(f"{path.name} has both the old and the new name for column(s): {clashes}")
    df = df.rename(columns={old: new for old, new in LEGACY_RENAMES.items() if old in df.columns})

    missing = [c for c in LOADED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name} is missing required column(s): {missing}")
    try:
        df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
    except (ValueError, TypeError) as e:
        raise ValueError(f"{path.name}: every date must be written as yyyy-mm-dd ({e})") from e

    df.attrs["value_basis"] = VALUE_BASIS

    validate_rules(df)
    return df


def check_waste_includes_damage(df: pd.DataFrame) -> None:
    """Rule 1 check: raise ValueError if any row has waste_units below damage.

    Damage is part of waste_units, so waste_units must be at least damage wherever
    damage is recorded. Rows where damage is NaN (not recorded) are skipped.
    """
    recorded = df["damage"].notna()
    below = (df["waste_units"] < df["damage"]).fillna(False).astype(bool)
    bad = df[recorded & below]
    if not bad.empty:
        cols = [c for c in ("product_id", "date", "waste_units", "damage") if c in bad.columns]
        raise ValueError(
            f"Rule 1 broken: {len(bad)} row(s) have waste_units smaller than damage, so damage "
            f"is not inside waste_units. Check the source data before totalling waste.\n"
            f"{bad[cols].head(10).to_string()}"
        )


def _is_estimate(name) -> bool:
    """True if "est" is a whole part of the column name, split on "_"."""
    return "est" in str(name).lower().split("_")


def _check_dates(df: pd.DataFrame) -> None:
    """Every date is the 1st of a month from FIRST_DATE to LAST_DATE; no product-month twice."""
    dates = df["date"]
    if not pd.api.types.is_datetime64_any_dtype(dates):
        raise ValueError(f"date must be a datetime column, not {dates.dtype}")

    not_first = df[~(dates.dt.is_month_start & (dates == dates.dt.normalize()))]
    if not not_first.empty:
        raise ValueError(
            f"{len(not_first)} date(s) are not the 1st of a month, e.g. "
            f"{not_first['date'].head(5).astype(str).tolist()}"
        )
    out_of_range = df[(dates < pd.Timestamp(FIRST_DATE)) | (dates > pd.Timestamp(LAST_DATE))]
    if not out_of_range.empty:
        raise ValueError(
            f"{len(out_of_range)} date(s) fall outside {FIRST_DATE} to {LAST_DATE}, e.g. "
            f"{out_of_range['date'].head(5).astype(str).tolist()}"
        )
    if "product_id" in df.columns:
        dups = df[df.duplicated(["product_id", "date"], keep=False)]
        if not dups.empty:
            raise ValueError(
                f"{len(dups)} rows share a (product_id, date): a product-month appears twice, e.g.\n"
                f"{dups[['product_id', 'date']].head(10).to_string()}"
            )


def validate_rules(df: pd.DataFrame, require_basis: bool = True) -> None:
    """Check that a DataFrame follows both data rules; raise ValueError if not.

    - Rule 1: waste_units must be >= damage wherever damage is recorded (see
      check_waste_includes_damage). Runs when both columns are present.
    - Rule 2: no column may be named as revenue, income, profit or margin unless
      "est" is a whole part of its name (e.g. revenue_shop_est_rs). With
      require_basis=True (the default), df.attrs["value_basis"] must also be set.
    - Dates: when a date column is present, every date must be the 1st of a month
      from FIRST_DATE to LAST_DATE, and no (product_id, date) may appear twice.

    The waste, revenue-name and date checks always run. Pass require_basis=False
    for derived tables: pandas operations such as merge, groupby and concat can
    drop df.attrs, so the basis may be missing even though the values are still
    at cost. Alternatively, call ensure_basis() on the derived table first.
    """
    # Rule 1
    if {"waste_units", "damage"} <= set(df.columns):
        check_waste_includes_damage(df)

    # Dates
    if "date" in df.columns:
        _check_dates(df)

    # Rule 2
    if require_basis and "value_basis" not in df.attrs:
        raise ValueError(
            'Rule 2: df.attrs["value_basis"] is missing, so the value basis is unknown. '
            "Load the data with load_monthly(), which sets it to "
            f"{VALUE_BASIS!r}. For a table derived from loaded data, call ensure_basis(df) "
            "or validate_rules(df, require_basis=False)."
        )
    revenue_cols = [c for c in df.columns if _REVENUE_WORDS.search(str(c)) and not _is_estimate(c)]
    if revenue_cols:
        raise ValueError(
            f"Rule 2: column(s) {revenue_cols} are named as revenue, income, profit or margin, but "
            f"values in this data are at {VALUE_BASIS}. Use estimate_revenue() for a revenue "
            "estimate, or mark an estimated column with a separate '_est' part (e.g. revenue_shop_est_rs)."
        )


def ensure_basis(df: pd.DataFrame) -> pd.DataFrame:
    """Mark a DataFrame's values as cost basis and return it.

    Rule 2: sets df.attrs["value_basis"] = VALUE_BASIS. Use it on tables derived
    from load_monthly() data, where pandas operations dropped df.attrs. Only use
    it on data whose values are still at cost. The DataFrame is changed in place
    and also returned, so it can be chained.
    """
    df.attrs["value_basis"] = VALUE_BASIS
    return df


def total_waste_units(df: pd.DataFrame, by: list[str] | str | None = None):
    """Total waste in units: the only approved way to total waste.

    Rule 1: sums waste_units only. Damage is already inside waste_units; it is a
    breakdown of waste, not an addition to it, so damage is never added here.

    With by=None, returns a single number. With a column name or list of
    columns, returns the totals per group as a Series.
    """
    if by is None:
        return df["waste_units"].sum()
    return df.groupby(by)["waste_units"].sum()


def waste_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Split waste into damage and other waste, without double counting.

    Rule 1: damage is part of waste_units. The Rule 1 check runs first, then for
    rows where damage is recorded, other_waste = waste_units - damage. A negative
    other_waste raises ValueError. Rows without damage recorded (cheese and ice
    cream) are left out. Use this for reports that show where waste came from.
    """
    missing = [c for c in ("waste_units", "damage") if c not in df.columns]
    if missing:
        raise ValueError(f"waste_breakdown needs column(s) {missing}")
    check_waste_includes_damage(df)

    recorded = df[df["damage"].notna()]
    id_cols = [c for c in ("product_id", "date", "Year", "Month", "Section") if c in recorded.columns]
    out = recorded[id_cols + ["waste_units", "damage"]].copy()
    out["other_waste"] = out["waste_units"] - out["damage"]
    negative = out[out["other_waste"] < 0]
    if not negative.empty:
        raise ValueError(f"Rule 1 broken: {len(negative)} row(s) have negative other_waste")
    return out


def estimate_revenue(df: pd.DataFrame, price_basis: str = "shop") -> pd.DataFrame:
    """Estimate revenue from the cost-basis sales values. The result is an ESTIMATE.

    Rule 2: sales_cost_rs is cost, not revenue, and the data contains no recorded
    revenue. Shop-price revenue can only be estimated by converting back from
    cost: revenue_shop_est_rs = sales_cost_rs / COST_TO_SHOP_RATIO, rounded to
    2 decimals. It is not recorded revenue and must be reported as an estimate.

    Only price_basis="shop" is supported. Any other basis (e.g. "distributor")
    raises NotImplementedError, because no distributor ratio is confirmed for
    the cost-basis data. A table without sales_cost_rs raises ValueError.

    Returns a copy of df with the extra column revenue_shop_est_rs.
    """
    if price_basis != "shop":
        raise NotImplementedError(
            f"price_basis={price_basis!r} is not supported: only the shop-price ratio "
            f"({COST_TO_SHOP_RATIO}) is confirmed for the cost-basis data."
        )
    if "sales_cost_rs" not in df.columns:
        raise ValueError(
            "estimate_revenue needs a sales_cost_rs column: load the data with load_monthly(), "
            "which renames sales_value_rs to sales_cost_rs."
        )
    out = df.copy()
    out["revenue_shop_est_rs"] = (out["sales_cost_rs"] / COST_TO_SHOP_RATIO).round(2)
    return out
