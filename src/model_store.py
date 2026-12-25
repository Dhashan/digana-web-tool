"""Final models: refit on the whole series with the protocol v1.0 settings of RUN-014, save, load and forecast.

fit_final() repeats the model choice of src/models.py step by step (same helpers, same order of candidates,
same AICc rules, same seeds), but keeps the fitted object so that it can be saved. src/models.py itself is
not changed: notebook 13 checks that it is the version of commit 430559c. tests/test_model_store.py proves
that fit_final() + forecast() give exactly the forecasts of src/models.py and of RUN-014.

A saved model is ONE joblib file holding a plain dict (see save_model). How the fitted model is stored:
  - SARIMA and Holt-Winters: the statsmodels results object itself;
  - Prophet: prophet.serialize.model_to_json(model), a string, not the Prophet object;
  - seasonal naive: the last 12 values and the residual SD (FPP3 Eq. 5.1, as in models.seasonal_naive).

Only load files from this project's models/ folder; joblib can run code on load.
"""

import logging
import platform
import warnings
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import norm

from src import models

ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = ROOT / "models"
PROTOCOL = "v1.0"
MAIN_MODELS = ("seasonal naive", "SARIMA", "HW-selected", "Prophet")
FESTIVAL_MONTHS = (4, 12)                    # protocol 8.2: festival = 1 in April and December
PROPHET_SETTINGS = dict(yearly_seasonality=3, weekly_seasonality=False, daily_seasonality=False,
                        seasonality_mode="multiplicative", changepoint_prior_scale=0.05, n_changepoints=5,
                        uncertainty_samples=models.N_PATHS)
METADATA_KEYS = ("model_name", "product_key", "train_start", "train_end", "n_obs", "choice", "aicc", "settings",
                 "protocol", "run_id", "data_sha256", "git_commit", "versions", "fallback", "warnings", "fitted")
VERSION_PACKAGES = ("statsmodels", "prophet", "pandas", "numpy", "joblib")


def festival(index):
    """The festival regressor of protocol 8.2 for the given months."""
    index = pd.DatetimeIndex(index)
    return pd.Series(index.month.isin(FESTIVAL_MONTHS).astype(float), index=index, name="festival")


def settings_of(model_name, d=None, D=None):
    """The protocol v1.0 settings used for this model in RUN-014 (recorded in every saved file)."""
    common = {"levels": list(models.LEVELS), "seasonal_period": models.M, "seed": models.SEED}
    if model_name == "seasonal naive":
        return common | {"point": "value 12 months earlier", "sigma": "sqrt(mean(seasonal differences²)), FPP3 Eq. 5.1, uncentred"}
    if model_name == "SARIMA":
        return common | {"d": d, "D": D, "series": "log(units), fitted ×100 and centred when differenced",
                         "grid": "models.sarima_grid: p, q ≤ 2, p + q ≤ 3, P, Q ≤ 1, P + Q ≤ 1; constant only if d + D ≤ 1",
                         "n_candidates": len(models.sarima_grid(d, D)), "selection": "lowest log-scale AICc",
                         "maxiter": models.SARIMA_MAXITER, "root_limit": models.ROOT_LIMIT,
                         "enforce_stationarity": True, "enforce_invertibility": True}
    if model_name == "HW-selected":
        return common | {"model": "ETSModel, additive trend, seasonal period 12", "variants": dict(models.HW_VARIANTS),
                         "damped": "chosen by AICc within each variant", "selection": "variant with the lower AICc",
                         "fit_scales": list(models.HW_SCALES), "interval": "exact (additive), 1,000 simulated paths, seed 2026 (multiplicative)"}
    if model_name == "Prophet":
        return common | PROPHET_SETTINGS | {"regressor": "festival", "regressor_months": list(FESTIVAL_MONTHS),
                                            "regressor_mode": "multiplicative", "interval": "quantiles of 1,000 predictive samples"}
    raise ValueError(f"unknown model {model_name!r}; expected one of {MAIN_MODELS}")


# ---------------------------------------------------------------- fitting

def _fit(model_name, y, choice, aicc, fitted, events, fallback=False):
    return {"model_name": model_name, "choice": choice, "aicc": aicc, "fitted": fitted, "warnings": list(events),
            "fallback": fallback, "train_start": y.index[0], "train_end": y.index[-1], "n_obs": len(y)}


def _naive_state(y):
    values = y.to_numpy()
    differences = values[models.M:] - values[:-models.M]
    return {"kind": "seasonal naive", "last_12": values[-models.M:].copy(), "sigma": float(np.sqrt(np.mean(differences ** 2))),
            "train_end": y.index[-1]}


def _fall_back(model_name, y, events, reason):
    """As models.fall_back: the seasonal naive forecast, flagged (protocol 5.1)."""
    return _fit(model_name, y, "seasonal naive (fallback)", None, _naive_state(y), [*events, ("fallback", reason)], True)


def _fit_sarima(y, d, D):
    work, centre = models.to_working_scale(np.log(y), d, D)
    events, best = [], None
    for spec in models.sarima_grid(d, D):
        label = models.sarima_label(*spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                res = models.fit_sarima(work, *spec)
                converged, root, aicc = bool(res.mle_retvals["converged"]), models.smallest_root(res), models.log_scale_aicc(res, len(y), d, D)
            except Exception as error:
                events.append(("failure", f"{label}: {type(error).__name__}: {error}"))
                continue
        if not converged:
            events.append(("not converged", label))
        elif not root > models.ROOT_LIMIT:
            events.append(("non-stationary or non-invertible", f"{label}: smallest root {root:.5f}"))
        elif not np.isfinite(aicc):
            events.append(("failure", f"{label}: AICc isn't finite"))
        elif best is None or aicc < best[0]:
            best = (aicc, label, res)
    if best is None:
        return _fall_back("SARIMA", y, events, "no usable model in the order search")
    aicc, label, res = best
    fitted = {"kind": "SARIMA", "results": res, "centre": centre, "d": d, "D": D, "train_end": y.index[-1]}
    try:
        _forecast_sarima(fitted, 1)
    except Exception as error:                   # models.sarima falls back if the forecast fails
        return _fall_back("SARIMA", y, events, f"{label}: {type(error).__name__}: {error}")
    return _fit("SARIMA", y, label, aicc, fitted, events)


def _fit_hw(y):
    variants = {}
    for name, kind in models.HW_VARIANTS.items():
        events, fits = [], []
        for damped in (False, True):
            label = "damped" if damped else "undamped"
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    res, unit, aicc = models.best_ets(y, kind, damped)
                    if not np.isfinite(aicc):
                        raise ValueError("AICc isn't finite")
                    models.ets_table(res, unit, y, kind, 1, models.LEVELS)   # a failing forecast drops the fit, as in models
                except Exception as error:
                    events.append(("failure", f"{label}: {type(error).__name__}: {error}"))
                    continue
            if not res.mle_retvals["converged"]:
                events.append(("convergence warning", label))
            fits.append((aicc, label, res, unit))
        if fits:
            aicc, label, res, unit = min(fits, key=lambda f: f[0])
            variants[name] = (aicc, label, res, unit, kind, events)
    if not variants:
        return _fall_back("HW-selected", y, [], "both variants failed")
    name, (aicc, label, res, unit, kind, events) = min(variants.items(), key=lambda v: v[1][0])
    fitted = {"kind": "HW", "results": res, "unit": unit, "ets_kind": kind, "variant": name, "train": y.copy()}
    return _fit("HW-selected", y, f"{name}, {label}", aicc, fitted, events)


def _quiet_prophet():
    for name in ("cmdstanpy", "prophet"):
        logging.getLogger(name).setLevel(logging.CRITICAL)


def _fit_prophet(y):
    from prophet import Prophet
    from prophet.serialize import model_to_json

    _quiet_prophet()
    events = []
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model = Prophet(**PROPHET_SETTINGS)
            model.add_regressor("festival", mode="multiplicative")
            history = pd.DataFrame({"ds": y.index, "y": y.to_numpy(), "festival": festival(y.index).to_numpy()})
            model.fit(history, seed=models.SEED)
            fitted = {"kind": "Prophet", "json": model_to_json(model), "train_end": y.index[-1]}
            _forecast_prophet(fitted, 1)
        events += [("convergence warning", str(w.message)) for w in caught if "converge" in str(w.message).lower()]
    except Exception as error:
        return _fall_back("Prophet", y, events, f"{type(error).__name__}: {error}")
    return _fit("Prophet", y, "regressor: festival", None, fitted, events)


def fit_final(product_series, model_name, d=None, D=None):
    """Fit one main model on the whole training series with the protocol v1.0 settings of RUN-014.

    product_series: monthly units sold (freq "MS"), e.g. Jan 2023 – Dec 2025. d and D: the product's first
    candidate differencing order (recommended_differencing.csv), needed for SARIMA only. Returns a dict with
    the fitted model and its choice; pass it to save_model().
    """
    y = models.check_train(product_series)
    if model_name == "seasonal naive":
        fit = _fit("seasonal naive", y, "m = 12", None, _naive_state(y), [])
    elif model_name == "SARIMA":
        if d is None or D is None:
            raise ValueError("SARIMA needs the product's d and D")
        fit = _fit_sarima(y, d, D)
    elif model_name == "HW-selected":
        fit = _fit_hw(y)
    elif model_name == "Prophet":
        fit = _fit_prophet(y)
    else:
        raise ValueError(f"unknown model {model_name!r}; expected one of {MAIN_MODELS}")
    fit["settings"] = settings_of(model_name, d, D)
    return fit


# ---------------------------------------------------------------- forecasting

def _index(train_end, h):
    return pd.date_range(pd.Timestamp(train_end) + pd.DateOffset(months=1), periods=h, freq="MS")


def _z(level):
    return norm.ppf((1 + level) / 2)


def _forecast_naive(fitted, h):
    """As models.seasonal_naive, from the stored last 12 values and residual SD."""
    steps = np.arange(h)
    k = steps // models.M
    point, se = fitted["last_12"][steps % models.M], fitted["sigma"] * np.sqrt(k + 1)
    bounds = {lv: (point - _z(lv) * se, point + _z(lv) * se) for lv in models.LEVELS}
    return models.forecast_table(_index(fitted["train_end"], h), point, bounds)


def _forecast_sarima(fitted, h):
    """As models.sarima: forecast on the working scale, then back to units."""
    prediction = fitted["results"].get_forecast(h)
    centre = fitted["centre"]
    log_mean = np.asarray(prediction.predicted_mean) / models.SARIMA_SCALE + centre
    bounds = {lv: tuple(np.exp(np.asarray(prediction.conf_int(alpha=1 - lv)) / models.SARIMA_SCALE + centre).T) for lv in models.LEVELS}
    return models.forecast_table(_index(fitted["train_end"], h), np.exp(log_mean), bounds)


def _forecast_hw(fitted, h):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")              # as in models.holt_winters (statsmodels' notice about integer seeds)
        return models.ets_table(fitted["results"], fitted["unit"], fitted["train"], fitted["ets_kind"], h, models.LEVELS)


def _forecast_prophet(fitted, h):
    """As models.prophet_forecast, after rebuilding the model with model_from_json."""
    from prophet.serialize import model_from_json

    _quiet_prophet()
    model = model_from_json(fitted["json"])
    index = _index(fitted["train_end"], h)
    future = pd.DataFrame({"ds": index, "festival": festival(index).to_numpy()})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        np.random.seed(models.SEED)
        samples = model.predictive_samples(future)["yhat"]
        point = model.predict(future)["yhat"]
    bounds = {lv: np.quantile(samples, [(1 - lv) / 2, (1 + lv) / 2], axis=1) for lv in models.LEVELS}
    return models.forecast_table(index, point, bounds)


FORECASTERS = {"seasonal naive": _forecast_naive, "SARIMA": _forecast_sarima, "HW": _forecast_hw, "Prophet": _forecast_prophet}


def forecast(bundle, h):
    """Point forecast and 80% and 95% intervals (point, lo80, hi80, lo95, hi95) for the h months after train_end."""
    if h < 1:
        raise ValueError("h must be at least 1")
    fitted = bundle["fitted"]
    return FORECASTERS[fitted["kind"]](fitted, h)


# ---------------------------------------------------------------- saving and loading

def library_versions():
    return {"python": platform.python_version(), **{p: version(p) for p in VERSION_PACKAGES}}


def save_model(path, fit, product_key, data_sha256, git_commit, run_id="RUN-022"):
    """Write ONE joblib file holding a plain dict: the fit from fit_final() plus the run's metadata. Returns the dict."""
    bundle = {"model_name": fit["model_name"], "product_key": product_key,
              "train_start": pd.Timestamp(fit["train_start"]).strftime("%Y-%m-%d"),
              "train_end": pd.Timestamp(fit["train_end"]).strftime("%Y-%m-%d"), "n_obs": int(fit["n_obs"]),
              "choice": fit["choice"], "aicc": None if fit["aicc"] is None else float(fit["aicc"]),
              "settings": fit["settings"], "protocol": PROTOCOL, "run_id": run_id, "data_sha256": data_sha256,
              "git_commit": git_commit, "versions": library_versions(), "fallback": bool(fit["fallback"]),
              "warnings": fit["warnings"], "fitted": fit["fitted"]}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path)
    return bundle


def load_model(path, trusted_dir=MODELS_DIR):
    """Load a saved model. Only load files from this project's models/ folder; joblib can run code on load.

    trusted_dir: the folder the file must be in (default: the project's models/ folder).
    """
    path, trusted = Path(path).resolve(), Path(trusted_dir).resolve()
    if not path.is_relative_to(trusted):
        raise ValueError(f"refusing to load {path}: it isn't inside {trusted}")
    bundle = joblib.load(path)
    missing = [k for k in METADATA_KEYS if k not in bundle]
    if not isinstance(bundle, dict) or missing:
        raise ValueError(f"{path.name} isn't a saved model (missing {missing})")
    return bundle
