"""Tests for src/data_rules.py: Rule 1 (waste includes damage) and Rule 2 (values at cost)."""
import json
import re
from pathlib import Path

import pandas as pd
import pytest

from src.data_rules import (
    COST_TO_SHOP_RATIO,
    VALUE_BASIS,
    ensure_basis,
    estimate_revenue,
    load_monthly,
    total_waste_units,
    validate_rules,
    waste_breakdown,
)

ROOT = Path(__file__).resolve().parents[1]
MONTHLY_CSV = ROOT / "data" / "processed" / "unified_monthly_wide.csv"
OLD_COLUMNS = ["unit_value_rs", "sales_value_rs", "waste_value_rs"]
NEW_COLUMNS = ["unit_cost_rs", "sales_cost_rs", "waste_cost_rs"]

needs_csv = pytest.mark.skipif(
    not MONTHLY_CSV.exists(),
    reason="data/processed/unified_monthly_wide.csv not found: run notebooks/01_reshape_unified.ipynb first",
)


def make_df(waste_units, damage):
    """Small made-up table with the value_basis attribute set."""
    df = pd.DataFrame({
        "product_id": [f"P{i}" for i in range(len(waste_units))],
        "waste_units": waste_units,
        "damage": damage,
        "sales_cost_rs": [153.0] * len(waste_units),
    })
    df.attrs["value_basis"] = VALUE_BASIS
    return df


# --- load_monthly ---------------------------------------------------------

@needs_csv
def test_load_monthly_rows_columns_and_basis():
    df = load_monthly()
    assert len(df) == 864
    for col in NEW_COLUMNS:
        assert col in df.columns
    assert df.attrs["value_basis"] == VALUE_BASIS
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


@needs_csv
def test_load_monthly_removes_old_value_names():
    df = load_monthly()
    assert not set(OLD_COLUMNS) & set(df.columns)


# --- Rule 1: waste includes damage ---------------------------------------

def test_total_waste_units_sums_waste_only():
    df = make_df(waste_units=[100, 50, 30], damage=[40, 10, None])
    total = total_waste_units(df)
    assert total == df.waste_units.sum() == 180
    double_counted = df.waste_units.sum() + df.damage.sum()
    assert total != double_counted


def test_total_waste_units_by_group():
    df = make_df(waste_units=[100, 50, 30], damage=[40, 10, None])
    df["Year"] = [2023, 2023, 2024]
    totals = total_waste_units(df, by="Year")
    assert totals.to_dict() == {2023: 150, 2024: 30}


def test_waste_breakdown_adds_back_exactly():
    df = make_df(waste_units=[100, 50, 30], damage=[40, 50, None])
    out = waste_breakdown(df)
    assert len(out) == 2  # the row without damage is left out
    assert (out["damage"] + out["other_waste"] == out["waste_units"]).all()
    assert out["other_waste"].tolist() == [60, 0]


@needs_csv
def test_waste_breakdown_on_real_data():
    out = waste_breakdown(load_monthly())
    assert len(out) == 216
    assert (out["damage"] + out["other_waste"] == out["waste_units"]).all()
    assert (out["other_waste"] >= 0).all()


def test_validate_rules_rejects_waste_below_damage():
    df = make_df(waste_units=[100, 5], damage=[40, 10])
    with pytest.raises(ValueError, match="Rule 1"):
        validate_rules(df)


def test_validate_rules_ignores_missing_damage():
    validate_rules(make_df(waste_units=[100, 0], damage=[40, None]))


# --- Rule 2: values at cost ----------------------------------------------

def test_validate_rules_rejects_revenue_column():
    df = make_df(waste_units=[100], damage=[40])
    df["revenue"] = 1.0
    with pytest.raises(ValueError, match="Rule 2"):
        validate_rules(df)


@pytest.mark.parametrize("name", ["income_rs", "Gross_Margin", "net_revenue_rs"])
def test_validate_rules_rejects_other_revenue_names(name):
    df = make_df(waste_units=[100], damage=[40])
    df[name] = 1.0
    with pytest.raises(ValueError, match="Rule 2"):
        validate_rules(df)


def test_validate_rules_allows_estimated_revenue_column():
    df = make_df(waste_units=[100], damage=[40])
    df["revenue_shop_est_rs"] = 1.0
    validate_rules(df)


def test_validate_rules_requires_value_basis():
    df = make_df(waste_units=[100], damage=[40])
    df.attrs.clear()
    with pytest.raises(ValueError, match="value_basis"):
        validate_rules(df)


def test_validate_rules_without_basis_requirement_allows_missing_basis():
    df = make_df(waste_units=[100], damage=[40])
    df.attrs.clear()
    validate_rules(df, require_basis=False)


def test_validate_rules_without_basis_requirement_still_checks_waste():
    df = make_df(waste_units=[5], damage=[10])
    df.attrs.clear()
    with pytest.raises(ValueError, match="Rule 1"):
        validate_rules(df, require_basis=False)


def test_validate_rules_without_basis_requirement_still_checks_revenue_names():
    df = make_df(waste_units=[100], damage=[40])
    df.attrs.clear()
    df["revenue"] = 1.0
    with pytest.raises(ValueError, match="Rule 2"):
        validate_rules(df, require_basis=False)


def test_ensure_basis_sets_attribute_and_returns_same_df():
    df = make_df(waste_units=[100], damage=[40])
    df.attrs.clear()
    out = ensure_basis(df)
    assert out is df
    assert df.attrs["value_basis"] == VALUE_BASIS
    validate_rules(df)


@needs_csv
def test_derived_table_passes_after_ensure_basis():
    df = load_monthly()
    yearly = df.groupby("Year", as_index=False)[["units_sold", "waste_units", "sales_cost_rs"]].sum()
    yearly.attrs.clear()  # derived tables may lose attrs
    validate_rules(yearly, require_basis=False)
    validate_rules(ensure_basis(yearly))


def test_estimate_revenue_shop():
    df = pd.DataFrame({"units_sold": [1], "sales_cost_rs": [153.0]})
    out = estimate_revenue(df)
    assert out["revenue_shop_est_rs"].iloc[0] == 225.0
    assert 153 / COST_TO_SHOP_RATIO == pytest.approx(225.0)
    assert "revenue_shop_est_rs" not in df.columns  # input is not modified


def test_estimate_revenue_distributor_not_supported():
    df = pd.DataFrame({"units_sold": [1], "sales_cost_rs": [153.0]})
    with pytest.raises(NotImplementedError):
        estimate_revenue(df, price_basis="distributor")


# --- Code scan: nobody adds waste and damage together ---------------------

# One operand: optional prefix (df. / df[" / wide[' ...), the column name,
# optional closing bracket, and optional method calls such as .fillna(0) or .sum()
_PREFIX = r"""(?:\w+\s*\.\s*|\w+\s*\[\s*["'])?"""
_SUFFIX = r"""(?:["']\s*\])?(?:\s*\.\s*\w+\s*\([^()]*\))*"""
_WASTE = _PREFIX + r"waste_units" + _SUFFIX
_DAMAGE = _PREFIX + r"damage" + _SUFFIX
WASTE_PLUS_DAMAGE = re.compile(
    rf"\b{_WASTE}\s*\+\s*{_DAMAGE}|\b{_DAMAGE}\s*\+\s*{_WASTE}"
)

# data_rules.py's own assertion that the breakdown adds back to waste_units
ALLOWED = {("data_rules.py", 'assert (out["damage"] + out["other_waste"] == out["waste_units"]).all()')}


@pytest.mark.parametrize("line", [
    "total = waste_units + damage",
    "total = damage + waste_units",
    'df["waste_units"] + df["damage"]',
    "df['damage'] + df['waste_units']",
    "df.waste_units + df.damage",
    'wide["waste_units"] + wide["damage"].fillna(0)',
    'df["damage"].fillna(0) + df["waste_units"]',
    "df.waste_units.sum() + df.damage.sum()",
    "x = df.waste_units+df.damage",
])
def test_scan_pattern_catches(line):
    assert WASTE_PLUS_DAMAGE.search(line)


@pytest.mark.parametrize("line", [
    'out["damage"] + out["other_waste"] == out["waste_units"]',
    'other = df["waste_units"] - df["damage"]',
    'df["waste_units"] >= df["damage"]',
    "units_sold + waste_units",
    "lab_sample + damage",
])
def test_scan_pattern_ignores(line):
    assert not WASTE_PLUS_DAMAGE.search(line)


def _code_lines():
    """Yield (file, line number, line) for every .py file in src/ and every notebook code cell."""
    for path in sorted((ROOT / "src").rglob("*.py")):
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            yield path, f"line {no}", line
    for path in sorted((ROOT / "notebooks").rglob("*.ipynb")):
        if ".ipynb_checkpoints" in path.parts:
            continue
        nb = json.loads(path.read_text(encoding="utf-8"))
        for cell_no, cell in enumerate(nb["cells"], start=1):
            if cell["cell_type"] != "code":
                continue
            source = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
            for no, line in enumerate(source.splitlines(), start=1):
                yield path, f"cell {cell_no}, line {no}", line


def test_no_code_adds_waste_and_damage():
    hits = []
    for path, where, line in _code_lines():
        if (path.name, line.strip()) in ALLOWED:
            continue
        if WASTE_PLUS_DAMAGE.search(line):
            hits.append(f"{path.relative_to(ROOT)}, {where}: {line.strip()}")
    for h in hits:
        print("waste + damage found:", h)
    assert not hits, "Rule 1: waste_units and damage added together:\n" + "\n".join(hits)
