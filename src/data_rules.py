"""Data rules for the MILCO Digana product-month data.

Every notebook and the FastAPI backend must load data through load_monthly(),
so that both rules below are applied and checked in one place.

Rule 1 - Damage is already counted inside Waste Units.
    Damaged units removed at the factory are recorded twice: in the production
    Damage column and in the laboratory's waste records. waste_units therefore
    already includes damage. Total waste is waste_units on its own; damage is a
    breakdown of waste, never something to add to it.

Rule 2 - Values are at cost, not revenue.
    Every unit value is cost basis: 0.68 x the shop price (e.g. UHT Milk Full
    Cream 450 ml = Rs 153 against a Rs 225 shop price). sales_cost_rs is the cost
    of goods sold and waste_cost_rs is waste at cost. Neither may be labelled or
    used as revenue, income or margin. Revenue can only be estimated, with
    estimate_revenue(), and the result is always named *_est*.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

# Ratio of cost to shop price used for every unit value in the
# 14 Dec 2026 cost-basis version of the dataset (unit value = 0.68 x shop price).
COST_TO_SHOP_RATIO = 0.68
VALUE_BASIS = "cost (0.68 x shop price)"

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MONTHLY_PATH = "data/processed/unified_monthly_wide.csv"

# Rule 2: money columns are renamed so the cost basis is part of the name
COST_COLUMN_RENAMES = {
    "unit_value_rs": "unit_cost_rs",
    "sales_value_rs": "sales_cost_rs",
    "waste_value_rs": "waste_cost_rs",
}
_REVENUE_WORDS = re.compile(r"revenue|income|margin", re.IGNORECASE)


def load_monthly(path: str | Path = DEFAULT_MONTHLY_PATH) -> pd.DataFrame:
    """Load the product-month table with both data rules applied.

    This is the approved way to load the data; don't use pd.read_csv directly.

    - Rule 2: renames unit_value_rs, sales_value_rs and waste_value_rs to
      unit_cost_rs, sales_cost_rs and waste_cost_rs, so the cost basis is in the
      column name, and stores df.attrs["value_basis"] = VALUE_BASIS.
    - Rule 1 and Rule 2: calls validate_rules() before returning.

    A relative path is resolved against the project root, so this works from
    notebooks/ as well as from the root.
    """
    path = Path(path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    df = pd.read_csv(path, parse_dates=["date"])

    missing = set(COST_COLUMN_RENAMES) - set(df.columns)
    if missing:
        raise ValueError(f"{path.name} is missing expected value columns: {sorted(missing)}")
    df = df.rename(columns=COST_COLUMN_RENAMES)
    df.attrs["value_basis"] = VALUE_BASIS

    validate_rules(df)
    return df


def validate_rules(df: pd.DataFrame, require_basis: bool = True) -> None:
    """Check that a DataFrame follows both data rules; raise ValueError if not.

    - Rule 1: waste_units must be >= damage wherever damage is recorded. If not,
      damage is not inside waste_units and Rule 1's assumption is broken.
    - Rule 2: no column may be named as revenue, income or margin unless it is
      marked as an estimate ("_est"). With require_basis=True (the default),
      df.attrs["value_basis"] must also be set.

    The waste and revenue-name checks always run. Pass require_basis=False for
    derived tables: pandas operations such as merge, groupby and concat can drop
    df.attrs, so the basis may be missing even though the values are still at
    cost. Alternatively, call ensure_basis() on the derived table first.
    """
    # Rule 1
    if {"waste_units", "damage"} <= set(df.columns):
        recorded = df["damage"].notna()
        bad = df[recorded & (df["waste_units"] < df["damage"])]
        if not bad.empty:
            cols = [c for c in ("product_id", "date", "waste_units", "damage") if c in bad.columns]
            raise ValueError(
                f"Rule 1 broken: {len(bad)} row(s) have waste_units smaller than damage, so damage "
                f"is not inside waste_units. Check the source data before totalling waste.\n"
                f"{bad[cols].head(10).to_string()}"
            )

    # Rule 2
    if require_basis and "value_basis" not in df.attrs:
        raise ValueError(
            'Rule 2: df.attrs["value_basis"] is missing, so the value basis is unknown. '
            "Load the data with load_monthly(), which sets it to "
            f"{VALUE_BASIS!r}. For a table derived from loaded data, call ensure_basis(df) "
            "or validate_rules(df, require_basis=False)."
        )
    revenue_cols = [c for c in df.columns if _REVENUE_WORDS.search(str(c)) and "_est" not in str(c)]
    if revenue_cols:
        raise ValueError(
            f"Rule 2: column(s) {revenue_cols} are named as revenue, income or margin, but values in "
            f"this data are at {VALUE_BASIS}. Use estimate_revenue() for a revenue estimate, "
            "or include '_est' in the name of an estimated column."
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

    Rule 1: damage is part of waste_units, so for rows where damage is recorded,
    other_waste = waste_units - damage, and damage + other_waste adds back to
    waste_units exactly. Rows without damage recorded (cheese and ice cream) are
    left out. Use this for reports that show where waste came from.
    """
    recorded = df[df["damage"].notna()]
    id_cols = [c for c in ("product_id", "date", "Year", "Month", "Section") if c in recorded.columns]
    out = recorded[id_cols + ["waste_units", "damage"]].copy()
    out["other_waste"] = out["waste_units"] - out["damage"]
    assert (out["damage"] + out["other_waste"] == out["waste_units"]).all(), "waste breakdown does not add up"
    return out


def estimate_revenue(df: pd.DataFrame, price_basis: str = "shop") -> pd.DataFrame:
    """Estimate revenue from the cost-basis sales values. The result is an ESTIMATE.

    Rule 2: sales_cost_rs is cost, not revenue, and the data contains no recorded
    revenue. Shop-price revenue can only be estimated by converting back from
    cost: revenue_shop_est_rs = sales_cost_rs / COST_TO_SHOP_RATIO, rounded to
    2 decimals. It is not recorded revenue and must be reported as an estimate.

    Only price_basis="shop" is supported. Any other basis (e.g. "distributor")
    raises NotImplementedError, because no distributor ratio is confirmed for
    the cost-basis data.

    Returns a copy of df with the extra column revenue_shop_est_rs.
    """
    if price_basis != "shop":
        raise NotImplementedError(
            f"price_basis={price_basis!r} is not supported: only the shop-price ratio "
            f"({COST_TO_SHOP_RATIO}) is confirmed for the cost-basis data."
        )
    out = df.copy()
    out["revenue_shop_est_rs"] = (out["sales_cost_rs"] / COST_TO_SHOP_RATIO).round(2)
    return out
