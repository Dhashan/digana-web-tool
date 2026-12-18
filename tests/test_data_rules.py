"""Tests for src/data_rules.py: Rule 1 (waste includes damage), Rule 2 (values at cost),
the processed CSV's structure, and a code scan for waste and damage being added together."""
import ast
import json
import re
from pathlib import Path

import pandas as pd
import pytest

from src.data_rules import (
    CLEAN_COLUMNS,
    CLEAN_PATH,
    COST_COLUMN_RENAMES,
    DATA_ORIGIN,
    DATASET_VERSION,
    FIRST_DATE,
    LOADED_COLUMNS,
    N_MONTHS,
    N_PRODUCTS,
    N_PRODUCTS_WITH_LAB_DAMAGE,
    N_ROWS,
    VALUE_BASIS,
    WIDE_COLUMNS,
    WIDE_PATH,
    ensure_basis,
    estimate_revenue,
    load_monthly,
    total_waste_units,
    validate_rules,
    waste_breakdown,
)

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = ROOT / CLEAN_PATH
WIDE_CSV = ROOT / WIDE_PATH

# Tests on the real data skip, with the reason, when the file hasn't been made yet
needs_csv = pytest.mark.skipif(
    not CLEAN_CSV.exists(),
    reason=f"{CLEAN_PATH} not found: run notebooks/01_reshape_unified.ipynb, then notebooks/03_clean_dataset.ipynb",
)
needs_wide_csv = pytest.mark.skipif(
    not WIDE_CSV.exists(),
    reason=f"{WIDE_PATH} not found: run notebooks/01_reshape_unified.ipynb first",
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


def small_monthly(**changes):
    """Two valid product-month rows with the intermediate file's columns (notebook 01's names).
    Keyword arguments replace whole columns, e.g. date=["2023-01-15", "2023-02-01"]."""
    df = pd.DataFrame({
        "product_id": ["UHT Milk Full Cream 450 ml"] * 2,
        "date": ["2023-01-01", "2023-02-01"],
        "period_type": ["month"] * 2,
        "Year": [2023, 2023],
        "Month": ["January", "February"],
        "Section": ["UHT Milk"] * 2,
        "Product": ["UHT Milk Full Cream"] * 2,
        "Size": ["450 ml"] * 2,
        "net_products": [1000, 1100],
        "lab_sample": [3, 4],
        "damage": [10, 12],
        "units_sold": [900, 950],
        "unit_value_rs": [153.0, 153.0],
        "sales_value_rs": [137700.0, 145350.0],
        "waste_units": [15, 12],
        "waste_value_rs": [2295.0, 1836.0],
        "expired_unsold_units": [0, 0],
    })
    for col, values in changes.items():
        df[col] = values
    return df


def write_csv(tmp_path, df):
    path = tmp_path / "monthly.csv"
    df.to_csv(path, index=False)
    return path


def small_clean(**changes):
    """The same two rows with the clean file's column names, order and extra columns."""
    df = small_monthly().rename(columns={"Year": "year", "Month": "month", "Section": "section",
                                         "Product": "product", "Size": "size", **COST_COLUMN_RENAMES})
    df["data_origin"] = DATA_ORIGIN
    df["dataset_version"] = DATASET_VERSION
    df = df[CLEAN_COLUMNS]
    for col, values in changes.items():
        df[col] = values
    return df


# --- load_monthly on the real processed files -----------------------------

@needs_csv
def test_load_monthly_rows_columns_and_basis():
    df = load_monthly()   # default: the clean file
    assert len(df) == N_ROWS
    for col in COST_COLUMN_RENAMES.values():
        assert col in df.columns
    assert df.attrs["value_basis"] == VALUE_BASIS
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


@needs_csv
def test_clean_file_loads_with_origin_and_version():
    df = load_monthly(CLEAN_PATH)
    assert list(df.columns) == CLEAN_COLUMNS
    assert len(df) == N_ROWS
    assert df["product_id"].nunique() == N_PRODUCTS
    assert (df["data_origin"] == "simulated").all()
    assert (df["dataset_version"] == DATASET_VERSION).all()


@needs_wide_csv
def test_intermediate_file_loads_with_clean_names():
    df = load_monthly(WIDE_PATH)
    assert len(df) == N_ROWS
    assert set(LOADED_COLUMNS) <= set(df.columns)
    assert not {"Year", "Month", "Section", "Product", "Size"} & set(df.columns)


@needs_csv
def test_load_monthly_removes_old_value_names():
    df = load_monthly()
    assert not set(COST_COLUMN_RENAMES) & set(df.columns)


# --- load_monthly on small CSVs in tmp_path -------------------------------

def test_load_monthly_accepts_valid_small_csv(tmp_path):
    df = load_monthly(write_csv(tmp_path, small_monthly()))
    assert len(df) == 2
    assert df["date"].tolist() == [pd.Timestamp("2023-01-01"), pd.Timestamp("2023-02-01")]
    assert {"year", "section", "sales_cost_rs"} <= set(df.columns)   # old names renamed


def test_load_monthly_accepts_clean_small_csv_with_extra_columns(tmp_path):
    df = load_monthly(write_csv(tmp_path, small_clean()))
    assert list(df.columns) == CLEAN_COLUMNS
    assert (df["data_origin"] == DATA_ORIGIN).all()


def test_load_monthly_rejects_old_and_new_name_together(tmp_path):
    path = write_csv(tmp_path, small_clean().assign(Year=2023))
    with pytest.raises(ValueError, match="both the old and the new name"):
        load_monthly(path)


@pytest.mark.parametrize("dropped, reported", [
    ("damage", "damage"), ("lab_sample", "lab_sample"), ("waste_units", "waste_units"),
    ("date", "date"), ("sales_value_rs", "sales_cost_rs"), ("Year", "year"),
])
def test_load_monthly_rejects_missing_column(tmp_path, dropped, reported):
    path = write_csv(tmp_path, small_monthly().drop(columns=[dropped]))
    with pytest.raises(ValueError, match=f"missing required column.*{reported}"):
        load_monthly(path)


def test_load_monthly_rejects_missing_column_in_clean_file(tmp_path):
    path = write_csv(tmp_path, small_clean().drop(columns=["damage"]))
    with pytest.raises(ValueError, match="missing required column.*damage"):
        load_monthly(path)


def test_load_monthly_rejects_waste_below_damage(tmp_path):
    path = write_csv(tmp_path, small_monthly(waste_units=[5, 12]))
    with pytest.raises(ValueError, match="Rule 1"):
        load_monthly(path)


def test_load_monthly_rejects_date_not_on_first(tmp_path):
    path = write_csv(tmp_path, small_monthly(date=["2023-01-15", "2023-02-01"]))
    with pytest.raises(ValueError, match="not the 1st of a month"):
        load_monthly(path)


def test_load_monthly_rejects_date_outside_range(tmp_path):
    path = write_csv(tmp_path, small_monthly(date=["2022-12-01", "2023-02-01"]))
    with pytest.raises(ValueError, match="outside"):
        load_monthly(path)


def test_load_monthly_rejects_duplicate_product_month(tmp_path):
    path = write_csv(tmp_path, small_monthly(date=["2023-01-01", "2023-01-01"]))
    with pytest.raises(ValueError, match="appears twice"):
        load_monthly(path)


def test_load_monthly_missing_file_says_how_to_create_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="01_reshape_unified.ipynb, then notebooks/03_clean_dataset.ipynb"):
        load_monthly(tmp_path / "does_not_exist.csv")


def test_default_path_is_the_clean_file():
    assert load_monthly.__defaults__[0] == CLEAN_PATH


def test_required_columns_include_lab_sample_and_damage():
    for columns in (WIDE_COLUMNS, LOADED_COLUMNS):
        assert {"lab_sample", "damage", "waste_units", "date", "product_id"} <= set(columns)


# --- Rule 1: waste includes damage ---------------------------------------

def test_total_waste_units_sums_waste_only():
    df = make_df(waste_units=[100, 50, 30], damage=[40, 10, None])
    assert total_waste_units(df) == 180          # waste_units alone
    assert total_waste_units(df) != 180 + 50     # not waste_units plus damage


def test_total_waste_units_by_group():
    df = make_df(waste_units=[100, 50, 30], damage=[40, 10, None])
    df["Year"] = [2023, 2023, 2024]
    totals = total_waste_units(df, by="Year")
    assert totals.to_dict() == {2023: 150, 2024: 30}


def test_waste_breakdown_values():
    df = make_df(waste_units=[100, 50, 30], damage=[40, 50, None])
    out = waste_breakdown(df)
    assert len(out) == 2  # the row without damage is left out
    assert out["damage"].tolist() == [40, 50]
    assert out["other_waste"].tolist() == [60, 0]


def test_waste_breakdown_rejects_waste_below_damage():
    df = make_df(waste_units=[5], damage=[10])
    with pytest.raises(ValueError, match="Rule 1"):
        waste_breakdown(df)


def test_waste_breakdown_needs_both_columns():
    with pytest.raises(ValueError, match="needs column"):
        waste_breakdown(pd.DataFrame({"waste_units": [1]}))


@needs_csv
def test_waste_breakdown_on_real_data():
    out = waste_breakdown(load_monthly())
    assert len(out) == N_PRODUCTS_WITH_LAB_DAMAGE * N_MONTHS
    assert (out["other_waste"] >= 0).all()


def test_validate_rules_rejects_waste_below_damage():
    df = make_df(waste_units=[100, 5], damage=[40, 10])
    with pytest.raises(ValueError, match="Rule 1"):
        validate_rules(df)


def test_validate_rules_ignores_missing_damage():
    validate_rules(make_df(waste_units=[100, 0], damage=[40, None]))


# --- Dates ----------------------------------------------------------------

def test_validate_rules_rejects_non_datetime_date():
    df = make_df(waste_units=[100], damage=[40])
    df["date"] = [FIRST_DATE]  # a string, not a datetime
    with pytest.raises(ValueError, match="datetime"):
        validate_rules(df)


def test_validate_rules_skips_date_checks_without_date_column():
    validate_rules(make_df(waste_units=[100], damage=[40]))


# --- Rule 2: values at cost ----------------------------------------------

@pytest.mark.parametrize("name", ["revenue", "income_rs", "Gross_Margin", "net_revenue_rs",
                                  "gross_profit_rs", "profit"])
def test_validate_rules_rejects_revenue_names(name):
    df = make_df(waste_units=[100], damage=[40])
    df[name] = 1.0
    with pytest.raises(ValueError, match="Rule 2"):
        validate_rules(df)


@pytest.mark.parametrize("name", ["revenue_estimate", "revenueest", "revenue_rs_estd", "profit_test"])
def test_validate_rules_rejects_misplaced_est(name):
    df = make_df(waste_units=[100], damage=[40])
    df[name] = 1.0
    with pytest.raises(ValueError, match="Rule 2"):
        validate_rules(df)


@pytest.mark.parametrize("name", ["revenue_shop_est_rs", "profit_est"])
def test_validate_rules_allows_estimate_columns(name):
    df = make_df(waste_units=[100], damage=[40])
    df[name] = 1.0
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
    yearly = df.groupby("year", as_index=False)[["units_sold", "waste_units", "sales_cost_rs"]].sum()
    yearly.attrs.clear()  # derived tables may lose attrs
    validate_rules(yearly, require_basis=False)
    validate_rules(ensure_basis(yearly))


def test_estimate_revenue_shop():
    df = pd.DataFrame({"units_sold": [1], "sales_cost_rs": [153.0]})
    out = estimate_revenue(df)
    assert out["revenue_shop_est_rs"].iloc[0] == 225.0
    assert "revenue_shop_est_rs" not in df.columns  # input is not modified


def test_estimate_revenue_distributor_not_supported():
    df = pd.DataFrame({"units_sold": [1], "sales_cost_rs": [153.0]})
    with pytest.raises(NotImplementedError):
        estimate_revenue(df, price_basis="distributor")


def test_estimate_revenue_needs_cost_column():
    df = pd.DataFrame({"units_sold": [1], "sales_value_rs": [153.0]})  # e.g. read with pd.read_csv
    with pytest.raises(ValueError, match="load_monthly"):
        estimate_revenue(df)


# --- Code scan: nobody adds waste and damage together ---------------------

# Folders to scan. Add "backend" here once the FastAPI backend has its own folder.
SCAN_DIRS = ["src", "notebooks"]
# Files and folders allowed to name waste_units and damage together (where the rules live)
ALLOWED_FILES = {"src/data_rules.py"}
ALLOWED_DIRS = {"tests"}

# Check 1, line by line: waste_units and damage joined by "+".
# One operand: optional prefix (df. / df[" / wide[' ...), the column name,
# optional closing bracket, and optional method calls such as .fillna(0) or .sum()
_PREFIX = r"""(?:\w+\s*\.\s*|\w+\s*\[\s*["'])?"""
_SUFFIX = r"""(?:["']\s*\])?(?:\s*\.\s*\w+\s*\([^()]*\))*"""
_WASTE = _PREFIX + r"waste_units" + _SUFFIX
_DAMAGE = _PREFIX + r"damage" + _SUFFIX
WASTE_PLUS_DAMAGE = re.compile(
    rf"\b{_WASTE}\s*\+\s*{_DAMAGE}|\b{_DAMAGE}\s*\+\s*{_WASTE}"
)

# Check 2, statement by statement: any statement that names both columns
WASTE_NAME = re.compile(r"\bwaste_units\b|\bWaste Units\b")
DAMAGE_NAME = re.compile(r"\bdamage\b|\bDamage\b")
_BODY_FIELDS = {"body", "orelse", "finalbody", "handlers", "cases"}


def statements_naming_both(source):
    """Return (line, text) for every statement in source that names both waste and damage.

    Parses whole files or notebook cells with ast, so a statement split over several
    lines counts as one. Comments are ignored. For compound statements (if, for, def, ...)
    only the header is checked; the statements inside are checked on their own.
    """
    # Notebook magics (%...) and shell commands (!...) are not Python
    src = "\n".join("" if line.lstrip().startswith(("%", "!")) else line for line in source.splitlines())
    try:
        tree = ast.parse(src)
    except SyntaxError:
        # Can't split into statements: treat the whole text as one
        return [(1, source)] if WASTE_NAME.search(source) and DAMAGE_NAME.search(source) else []

    hits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.stmt):
            continue
        parts = []
        for field, value in ast.iter_fields(node):
            if field in _BODY_FIELDS:
                continue
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, ast.AST):
                    segment = ast.get_source_segment(src, item)
                    if segment:
                        parts.append(segment)
        text = " ".join(parts)
        if WASTE_NAME.search(text) and DAMAGE_NAME.search(text):
            hits.append((node.lineno, " ".join(text.split())))
    return hits


MISSED_BEFORE = [
    'df[["waste_units", "damage"]].sum(axis=1)',
    'cols = ["waste_units", "damage"]',
    'df["waste_units"].add(df["damage"], fill_value=0)',
    "np.add(df.waste_units, df.damage)",
    'df["waste_units"] += df["damage"]',
    'total = (df["waste_units"]\n         + df["damage"])',
    'mpt["Waste Units"] + mpt["Damage"]',
    'df.groupby("Year")[["waste_units", "damage"]].sum().sum(axis=1)',
]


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
def test_scan_line_pattern_catches(line):
    assert WASTE_PLUS_DAMAGE.search(line)


@pytest.mark.parametrize("line", [
    'out["damage"] + out["other_waste"] == out["waste_units"]',
    'other = df["waste_units"] - df["damage"]',
    "units_sold + waste_units",
    "lab_sample + damage",
])
def test_scan_line_pattern_ignores(line):
    assert not WASTE_PLUS_DAMAGE.search(line)


@pytest.mark.parametrize("source", MISSED_BEFORE + [
    "total = waste_units + damage",
    "if df.waste_units.sum() > df.damage.sum():\n    pass",
    'print(f"{df.waste_units.sum() + df.damage.sum()}")',
    "def f():\n    return wide.waste_units + wide.damage",
])
def test_scan_statement_check_catches(source):
    assert statements_naming_both(source), source


@pytest.mark.parametrize("source", [
    'total = df["waste_units"].sum()',
    'lab = df[["lab_sample", "damage"]].count()',
    "# a comment about waste_units and damage\nx = 1",
    'breakdown = waste_breakdown(wide)\nprint(breakdown["other_waste"].min())',
    'if df.waste_units.sum() > 0:\n    print(df.damage.sum())',  # different statements
])
def test_scan_statement_check_ignores(source):
    assert not statements_naming_both(source), source


def _sources():
    """Yield (relative path, location, source) for each .py file and each notebook code cell."""
    for folder in SCAN_DIRS:
        base = ROOT / folder
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.py")):
            yield path.relative_to(ROOT).as_posix(), "", path.read_text(encoding="utf-8")
        for path in sorted(base.rglob("*.ipynb")):
            if ".ipynb_checkpoints" in path.parts:
                continue
            nb = json.loads(path.read_text(encoding="utf-8"))
            for cell_no, cell in enumerate(nb["cells"], start=1):
                if cell["cell_type"] == "code":
                    source = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
                    yield path.relative_to(ROOT).as_posix(), f"cell {cell_no}, ", source


def _allowed(rel_path):
    return rel_path in ALLOWED_FILES or rel_path.split("/")[0] in ALLOWED_DIRS


def test_scan_covers_src_and_notebooks():
    scanned = {rel for rel, _, _ in _sources()}
    assert "src/data_rules.py" in scanned
    assert any(p.endswith(".ipynb") for p in scanned)


def test_no_code_adds_waste_and_damage():
    """Check 1: no line joins waste_units and damage with '+' (no file is exempt)."""
    hits = []
    for rel, where, source in _sources():
        for no, line in enumerate(source.splitlines(), start=1):
            if WASTE_PLUS_DAMAGE.search(line):
                hits.append(f"{rel}, {where}line {no}: {line.strip()}")
    for h in hits:
        print("waste + damage found:", h)
    assert not hits, "Rule 1: waste_units and damage added together:\n" + "\n".join(hits)


def test_no_statement_names_waste_and_damage():
    """Check 2: outside the allow-list, no statement names both waste and damage."""
    hits = []
    for rel, where, source in _sources():
        if _allowed(rel):
            continue
        for no, text in statements_naming_both(source):
            hits.append(f"{rel}, {where}line {no}: {text[:150]}")
    for h in hits:
        print("waste and damage in one statement:", h)
    assert not hits, (
        "Rule 1: statements name both waste_units and damage. Use total_waste_units() or "
        "waste_breakdown() from src.data_rules instead:\n" + "\n".join(hits)
    )
