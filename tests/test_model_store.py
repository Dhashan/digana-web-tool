"""Tests for src/model_store.py: final fits use the protocol v1.0 settings of RUN-014, and save → load → forecast is exact.

One product per model type is refitted on data to Nov 2025 (35 months, the last rolling origin of RUN-014), so
its h = 1 forecast for Dec 2025 can be compared with RUN-014's saved forecast in forecasts_rolling.csv. That
table holds 6 decimals, so the comparison is |round(forecast, 6) − saved| ≤ 1e-8. The same fits are compared
with src/models.py at full precision.
"""

import re

import numpy as np
import pandas as pd
import pytest

from src import model_store, models
from src.data_rules import load_monthly

ROOT = model_store.ROOT
COLUMNS = ["point", "lo80", "hi80", "lo95", "hi95"]
# one product per model type: the products whose best model (RUN-015) is that model; SARIMA is nobody's best model
CASES = {"seasonal naive": "Sterilised Milk Flavoured 250 ml", "HW-selected": "UHT Milk Full Cream 450 ml",
         "Prophet": "Set Yoghurt Plain 80 g", "SARIMA": "UHT Milk Full Cream 450 ml"}
ORIGIN = pd.Timestamp("2025-11-01")


@pytest.fixture(scope="module")
def series():
    df = load_monthly()
    return {p: g.set_index("date")["units_sold"].astype(float).sort_index().asfreq("MS") for p, g in df.groupby("product_id")}


@pytest.fixture(scope="module")
def orders():
    t = pd.read_csv(ROOT / "results/tables/recommended_differencing.csv").set_index("product_id")
    return {p: tuple(map(int, re.match(r"\((\d), (\d)\)", s).groups())) for p, s in t["candidate_orders"].items()}


@pytest.fixture(scope="module")
def fits(series, orders):
    """{model: (product, training series to Nov 2025, fit)}"""
    out = {}
    for model, product in CASES.items():
        y = series[product].loc[:ORIGIN]
        out[model] = (product, y, model_store.fit_final(y, model, *orders[product]))
    return out


@pytest.fixture(scope="module")
def run014():
    t = pd.read_csv(ROOT / "results/tables/forecasts_rolling.csv", parse_dates=["origin_date", "target_date"])
    return t[(t["design"] == "rolling") & (t["origin_date"] == ORIGIN) & (t["horizon"] == 1)].set_index(["product", "model"])


def reference(model, y, d, D, h):
    """The same forecast from src/models.py, as RUN-014 made it."""
    if model == "seasonal naive":
        return models.seasonal_naive(y, h)
    if model == "SARIMA":
        return models.sarima(y, d, D, h)
    if model == "HW-selected":
        return models.holt_winters(y, h)["HW-selected"]
    return models.prophet_forecast(y, model_store.festival(pd.date_range(y.index[0], periods=len(y) + h, freq="MS")), h)


def saved_bundle(tmp_path, fit, product):
    path = tmp_path / "models" / "test.joblib"
    model_store.save_model(path, fit, product, "0" * 64, "abc1234")
    return model_store.load_model(path, trusted_dir=tmp_path / "models")


@pytest.mark.parametrize("model", list(CASES))
def test_fit_final_matches_models_py(fits, orders, model):
    product, y, fit = fits[model]
    for h in (1, 3):
        expected = reference(model, y, *orders[product], h)
        pd.testing.assert_frame_equal(model_store.forecast(fit, h), expected.table, check_exact=True)
        assert fit["choice"] == expected.info["choice"]
        assert fit["aicc"] == expected.info["aicc"]
        assert fit["fallback"] is expected.info["fallback"] is False


@pytest.mark.parametrize("model", list(CASES))
def test_fit_final_reproduces_run014(fits, run014, model):
    """Same origin as RUN-014's last rolling origin: the Dec 2025 forecast is RUN-014's, at its 6 saved decimals."""
    product, y, fit = fits[model]
    row = run014.loc[(product, model)]
    got = model_store.forecast(fit, 1).iloc[0]
    assert got.name == row["target_date"] == pd.Timestamp("2025-12-01")
    np.testing.assert_allclose(got[COLUMNS].round(6).to_numpy(float), row[COLUMNS].to_numpy(float), rtol=0, atol=1e-8)
    aicc = "" if fit["aicc"] is None else f"; AICc {fit['aicc']:.2f}"
    assert fit["choice"] + aicc == row["model_info"]


@pytest.mark.parametrize("model", list(CASES))
def test_save_load_forecast_is_exact(tmp_path, fits, model):
    product, _, fit = fits[model]
    bundle = saved_bundle(tmp_path, fit, product)
    for h in (1, 3):
        pd.testing.assert_frame_equal(model_store.forecast(bundle, h), model_store.forecast(fit, h), check_exact=True)


@pytest.mark.parametrize("model", list(CASES))
def test_bundle_metadata(tmp_path, fits, model):
    product, y, fit = fits[model]
    bundle = saved_bundle(tmp_path, fit, product)
    assert type(bundle) is dict and set(model_store.METADATA_KEYS) <= set(bundle)
    assert bundle["model_name"] == model and bundle["product_key"] == product
    assert len(y) == 35
    assert (bundle["train_start"], bundle["train_end"], bundle["n_obs"]) == ("2023-01-01", "2025-11-01", 35)
    assert bundle["protocol"] == "v1.0" and bundle["run_id"] == "RUN-022"
    assert set(bundle["versions"]) == {"python", "statsmodels", "prophet", "pandas", "numpy", "joblib"}
    assert bundle["settings"]["seed"] == 2026


def test_how_each_model_is_stored(fits):
    from statsmodels.tsa.exponential_smoothing.ets import ETSResultsWrapper
    from statsmodels.tsa.statespace.sarimax import SARIMAXResultsWrapper

    assert isinstance(fits["Prophet"][2]["fitted"]["json"], str)                       # JSON, not the Prophet object
    assert isinstance(fits["SARIMA"][2]["fitted"]["results"], SARIMAXResultsWrapper)
    assert isinstance(fits["HW-selected"][2]["fitted"]["results"], ETSResultsWrapper)
    naive = fits["seasonal naive"][2]["fitted"]
    y = fits["seasonal naive"][1].to_numpy()
    np.testing.assert_array_equal(naive["last_12"], y[-12:])
    assert naive["sigma"] == np.sqrt(np.mean((y[12:] - y[:-12]) ** 2))                 # FPP3 Eq. 5.1, uncentred


def test_prophet_settings_include_festival_regressor(fits):
    s = fits["Prophet"][2]["settings"]
    assert s["regressor"] == "festival" and s["regressor_months"] == [4, 12] and s["yearly_seasonality"] == 3
    assert s["seasonality_mode"] == "multiplicative" and s["n_changepoints"] == 5 and s["changepoint_prior_scale"] == 0.05


def test_load_refuses_files_outside_trusted_folder(tmp_path, fits):
    product, _, fit = fits["seasonal naive"]
    path = tmp_path / "elsewhere.joblib"
    model_store.save_model(path, fit, product, "0" * 64, "abc1234")
    with pytest.raises(ValueError, match="refusing to load"):
        model_store.load_model(path, trusted_dir=tmp_path / "models")


def test_sarima_needs_orders(series):
    with pytest.raises(ValueError, match="d and D"):
        model_store.fit_final(series[CASES["SARIMA"]], "SARIMA")


def test_unknown_model(series):
    with pytest.raises(ValueError, match="unknown model"):
        model_store.fit_final(series[CASES["SARIMA"]], "ARIMA")


def test_festival_regressor():
    f = model_store.festival(pd.date_range("2025-01-01", periods=15, freq="MS"))
    assert f.name == "festival"
    assert f[f == 1].index.strftime("%Y-%m").tolist() == ["2025-04", "2025-12"]
