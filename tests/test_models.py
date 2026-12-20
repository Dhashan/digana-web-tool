"""Tests for src/models.py (docs/evaluation_protocol.md, sections 3 and 5-8)."""

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from src import models


def make_series(n=36, seed=1, trend=1.0):
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    values = 500 + trend * t + 60 * np.sin(2 * np.pi * t / 12) + rng.normal(0, 8, n)
    return pd.Series(values, index=pd.date_range("2020-01-01", periods=n, freq="MS"), name="y")


@pytest.fixture(scope="module")
def train():
    return make_series()


# ---------------------------------------------------------------- seasonal naive

def test_seasonal_naive_known_series():
    y = pd.Series(np.r_[np.arange(1, 13), np.arange(1, 13) + 10].astype(float),
                  index=pd.date_range("2020-01-01", periods=24, freq="MS"))
    f = models.seasonal_naive(y, h=14)
    assert f.table["point"].tolist() == [*range(11, 23), 11, 12]       # repeats last year after 12 months
    assert f.table.index[0] == pd.Timestamp("2022-01-01")
    z = norm.ppf(0.975)                                                # every seasonal difference is 10, so sigma = 10
    np.testing.assert_allclose(f.table["hi95"] - f.table["point"], [10 * z] * 12 + [10 * np.sqrt(2) * z] * 2)
    assert f.info["fallback"] is False


@pytest.mark.parametrize("h, k", [(1, 0), (12, 0), (13, 1)])
def test_seasonal_naive_interval_scaling(train, h, k):
    row = models.seasonal_naive(train, h=h).table.iloc[-1]
    sigma = np.sqrt((train.diff(12).dropna() ** 2).mean())
    assert row["hi95"] - row["point"] == pytest.approx(norm.ppf(0.975) * sigma * np.sqrt(k + 1))
    assert row["point"] - row["lo80"] == pytest.approx(norm.ppf(0.90) * sigma * np.sqrt(k + 1))


def test_seasonal_naive_sigma_is_not_centred():
    """FPP3 Eq. 5.1 by hand, on a series with a clear trend: six differences of 30 and six of 40."""
    first = [100.0] * 12
    y = pd.Series(first + [130.0] * 6 + [140.0] * 6, index=pd.date_range("2020-01-01", periods=24, freq="MS"))
    sigma = np.sqrt((6 * 30 ** 2 + 6 * 40 ** 2) / 12)                  # sqrt(1250) = 35.36
    centred = np.sqrt(12 * 5 ** 2 / 11)                                # the ordinary sample SD, 5.22
    row = models.seasonal_naive(y).table.iloc[0]
    used = (row["hi95"] - row["point"]) / norm.ppf(0.975)
    assert used == pytest.approx(sigma) == pytest.approx(35.3553, abs=1e-4)
    assert abs(used - centred) > 30


# ---------------------------------------------------------------- metrics

def test_metrics_by_hand():
    actual, forecast = [100, 200, 400], [110, 180, 400]
    assert models.mae(actual, forecast) == pytest.approx(10)
    assert models.rmse(actual, forecast) == pytest.approx(np.sqrt(500 / 3))
    assert models.mape(actual, forecast) == pytest.approx(20 / 3)
    with pytest.raises(ValueError, match="above 0"):
        models.mape([0, 1], [1, 1])


def test_mase_by_hand():
    y = [10] * 12 + [14] * 6 + [8] * 6                                 # seasonal differences: six of +4, six of -2
    scale = models.seasonal_naive_mae(y)
    assert scale == pytest.approx(3)
    assert models.mase([3, -6, 0], scale) == pytest.approx(1)          # MAE 3 / scale 3
    with pytest.raises(ValueError, match="scale"):
        models.mase([1], 0)


# ---------------------------------------------------------------- SARIMA

@pytest.mark.parametrize("d, D, n", [(0, 1, 48), (1, 0, 48), (0, 0, 48), (1, 1, 24)])
def test_sarima_grid_limits(d, D, n):
    grid = models.sarima_grid(d, D)
    assert len(grid) == n
    for (p, d_, q), (P, D_, Q, s), trend in grid:
        assert (d_, D_, s) == (d, D, 12)
        assert p <= 2 and q <= 2 and p + q <= 3 and P + Q <= 1
        assert trend in (("n", "c") if d + D <= 1 else ("n",))


def small_grid(d, D):
    return [((0, d, 1), (0, D, 0, 12), "n"), ((1, d, 0), (0, D, 0, 12), "n")]


def test_sarima_back_transform(train, monkeypatch):
    monkeypatch.setattr(models, "sarima_grid", small_grid)
    f = models.sarima(train, d=0, D=1, h=3)
    assert not f.info["fallback"]
    np.testing.assert_allclose(f.table["point"], np.exp(f.info["log_mean"]))
    for lo, hi in (("lo80", "hi80"), ("lo95", "hi95")):                # symmetric on the log scale
        np.testing.assert_allclose(np.sqrt(f.table[lo] * f.table[hi]), f.table["point"])


def test_sarima_picks_lowest_aicc(train, monkeypatch):
    chosen = models.sarima(train, 0, 1).info
    singles = []
    for spec in models.sarima_grid(0, 1):
        monkeypatch.setattr(models, "sarima_grid", lambda d, D, spec=spec: [spec])
        info = models.sarima(train, 0, 1).info
        singles.append(np.inf if info["fallback"] else info["aicc"])
    assert chosen["aicc"] == pytest.approx(min(singles))


@pytest.mark.parametrize("d, D", [(0, 1), (1, 1), (0, 0)])
def test_sarima_working_scale_is_the_same_model(train, d, D):
    """Same parameters on both scales: same AICc and same forecast."""
    y_log = np.log(train)
    work, centre = models.to_working_scale(y_log, d, D)
    spec = ((0, d, 1), (0, D, 1, 12), "n")
    scaled = models.fit_sarima(work, *spec)
    params = scaled.params.copy()
    params["sigma2"] /= models.SARIMA_SCALE ** 2
    plain = models.SARIMAX(y_log, order=spec[0], seasonal_order=spec[1], trend="n").smooth(params)
    assert models.log_scale_aicc(scaled, len(train), d, D) == pytest.approx(plain.aicc, abs=1e-3)
    np.testing.assert_allclose(scaled.forecast(3) / models.SARIMA_SCALE + centre, plain.forecast(3), rtol=1e-5)


def test_smallest_root():
    class Result:
        params = pd.Series({"ar.L1": 0.5, "ma.L1": -0.8, "ma.S.L12": -0.9, "sigma2": 1.0})

    assert models.smallest_root(Result) == pytest.approx(1 / 0.9)


def test_sarima_drops_models_on_the_unit_circle(train, monkeypatch):
    monkeypatch.setattr(models, "sarima_grid", small_grid)
    monkeypatch.setattr(models, "smallest_root", lambda res: 1.0)
    f = models.sarima(train, 0, 1)
    assert f.info["fallback"]
    assert [kind for kind, _ in f.info["warnings"]].count("non-stationary or non-invertible") == 2


def test_sarima_exog_none_changes_nothing(train, monkeypatch):
    monkeypatch.setattr(models, "sarima_grid", small_grid)
    before, after = models.sarima(train, 0, 1, h=3), models.sarima(train, 0, 1, h=3, exog=None)
    pd.testing.assert_frame_equal(before.table, after.table)
    assert before.info["choice"] == after.info["choice"] and before.info["aicc"] == after.info["aicc"]


def festival_dummy(index):
    return pd.Series(index.month.isin([4, 12]).astype(float), index=index, name="festival")


def test_sarima_exog_finds_a_known_effect(monkeypatch):
    """White noise on the log scale with +0.30 in April and December: the dummy must be estimated and used in the forecast."""
    index = pd.date_range("2020-01-01", periods=48, freq="MS")
    dummy = festival_dummy(index)
    y = pd.Series(np.exp(6 + 0.30 * dummy + np.random.default_rng(5).normal(0, 0.02, 48)), index=index)
    train = y.iloc[:39]                                                # to March: the next month is April
    grid = [((0, 0, 0), (0, 0, 0, 12), "c")]
    monkeypatch.setattr(models, "sarima_grid", lambda d, D: grid)
    work, _ = models.to_working_scale(np.log(train), 0, 0)
    fit = models.fit_sarima(work, *grid[0], exog=dummy.loc[train.index])
    assert fit.params["festival"] / models.SARIMA_SCALE == pytest.approx(0.30, abs=0.03)
    with_dummy, without = models.sarima(train, 0, 0, exog=dummy), models.sarima(train, 0, 0)
    assert with_dummy.info["aicc"] < without.info["aicc"]
    assert with_dummy.table["point"].iloc[0] == pytest.approx(np.exp(6.30), rel=0.03)
    assert without.table["point"].iloc[0] < np.exp(6.15)


def test_sarima_exog_must_cover_the_forecast_months(train):
    with pytest.raises(ValueError, match="cover"):
        models.sarima(train, 0, 0, h=2, exog=festival_dummy(train.index))


def test_sarima_exog_failure_falls_back(train, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("forced failure")

    monkeypatch.setattr(models, "fit_sarima", fail)
    index = train.index.append(models.future_index(train, 1))
    assert models.sarima(train, 0, 0, exog=festival_dummy(index)).info["fallback"] is True


# ---------------------------------------------------------------- every model

@pytest.fixture(scope="module")
def all_forecasts(train):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(models, "sarima_grid", small_grid)
        return models.forecast_all(train, d=0, D=1, h=3)


def test_every_model_is_returned(all_forecasts):
    assert list(all_forecasts) == ["seasonal naive", "SARIMA", "HW-additive", "HW-multiplicative", "HW-selected", "Prophet"]
    assert not any(f.info["fallback"] for f in all_forecasts.values())


def test_interval_order(all_forecasts, train):
    for name, f in all_forecasts.items():
        t = f.table
        assert t.index.equals(pd.date_range("2023-01-01", periods=3, freq="MS")), name
        assert ((t["lo95"] <= t["lo80"]) & (t["lo80"] <= t["point"]) & (t["point"] <= t["hi80"])
                & (t["hi80"] <= t["hi95"])).all(), name


def test_hw_selected_has_lowest_aicc(all_forecasts):
    best = min(("HW-additive", "HW-multiplicative"), key=lambda m: all_forecasts[m].info["aicc"])
    pd.testing.assert_frame_equal(all_forecasts["HW-selected"].table, all_forecasts[best].table)


def test_simulated_models_are_reproducible(all_forecasts, train):
    np.random.seed(1)                                                  # a different global state must not matter
    pd.testing.assert_frame_equal(models.prophet_forecast(train, h=3).table, all_forecasts["Prophet"].table)
    pd.testing.assert_frame_equal(models.holt_winters(train, h=3)["HW-multiplicative"].table,
                                  all_forecasts["HW-multiplicative"].table)


def test_prophet_regressor(train):
    index = train.index.append(models.future_index(train, 1))
    festival = pd.Series(index.month.isin([4, 12]).astype(float), index=index, name="festival")
    f = models.prophet_forecast(train, regressor=festival)
    assert not f.info["fallback"] and "festival" in f.info["choice"]


# ---------------------------------------------------------------- Holt-Winters scaling

def large_series():
    """A product-sized series: about 150,000 units a month."""
    return make_series(n=24, seed=3) * 300


@pytest.mark.parametrize("kind", ["add", "mul"])
def test_hw_rescaled_fit_is_the_same_model(kind):
    """The rescaled fit's parameters, converted to raw units, give the same AICc and forecasts on the raw data."""
    y = large_series()
    res, unit, aicc = models.best_ets(y, kind, False)
    params = np.array(res.params, dtype=float)
    for i, name in enumerate(res.model.param_names):
        if name in ("initial_level", "initial_trend") or (kind == "add" and name.startswith("initial_seasonal")):
            params[i] *= unit
    raw = models.ETSModel(y, error=kind, trend="add", seasonal=kind, seasonal_periods=12).smooth(params)
    assert aicc == pytest.approx(raw.aicc, abs=1e-3)
    np.testing.assert_allclose(res.forecast(3) * unit, raw.forecast(3), rtol=1e-6)


def test_hw_fit_is_not_stuck_far_from_the_maximum():
    """On raw units the additive fit of a large series stops early; the rescaled fit must do much better."""
    y = large_series()
    raw = models.fit_ets(y, "add", False)
    _, _, aicc = models.best_ets(y, "add", False)
    assert raw.mle_retvals["converged"]                                # it claimed success, which hid the problem
    assert aicc < raw.aicc - 10


def test_hw_forecasts_do_not_depend_on_the_units(train):
    small, large = models.holt_winters(train, h=3), models.holt_winters(train * 1000, h=3)
    for name in small:
        np.testing.assert_allclose(large[name].table, small[name].table * 1000, rtol=1e-4)
        assert large[name].info["choice"] == small[name].info["choice"]


# ---------------------------------------------------------------- fallback

def broken(*args, **kwargs):
    raise RuntimeError("forced failure")


@pytest.mark.parametrize("patched, run", [
    ("fit_sarima", lambda y: models.sarima(y, 0, 1, h=2)),
    ("fit_ets", lambda y: models.holt_winters(y, h=2)["HW-additive"]),
    ("fit_ets", lambda y: models.holt_winters(y, h=2)["HW-selected"]),
])
def test_failure_falls_back_to_seasonal_naive(train, monkeypatch, patched, run):
    monkeypatch.setattr(models, patched, broken)
    f = run(train)
    assert f.info["fallback"] is True
    assert f.info["warnings"][-1][0] == "fallback"
    pd.testing.assert_frame_equal(f.table, models.seasonal_naive(train, h=2).table)


def test_prophet_failure_falls_back(train, monkeypatch):
    import prophet
    monkeypatch.setattr(prophet.Prophet, "fit", broken)
    f = models.prophet_forecast(train, h=2)
    assert f.info["fallback"] is True
    pd.testing.assert_frame_equal(f.table, models.seasonal_naive(train, h=2).table)


def test_bad_training_data_is_rejected(train):
    with pytest.raises(ValueError, match="consecutive"):
        models.seasonal_naive(train.drop(train.index[5]))
    with pytest.raises(ValueError, match="above 0"):
        models.seasonal_naive(train.where(train.index != train.index[3], 0))
