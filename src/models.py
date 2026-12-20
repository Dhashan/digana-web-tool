"""Forecasting models and error metrics, following docs/evaluation_protocol.md (sections 3-8).

Every model takes a monthly training Series (freq "MS") and returns a Forecast: a table
with one row per month ahead (point, lo80, hi80, lo95, hi95) and a fit-info dict. If a model
fails, it returns the seasonal naive forecast with info["fallback"] = True.
"""

import logging
import warnings
from dataclasses import dataclass
from itertools import product

import numpy as np
import pandas as pd
from scipy.stats import norm
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.statespace.sarimax import SARIMAX

M = 12                      # months in a season
LEVELS = (0.80, 0.95)
SEED = 2026
N_PATHS = 1000              # simulated paths (ETS) and uncertainty samples (Prophet)
SARIMA_MAXITER = 200
SARIMA_SCALE = 100          # log values are fitted in units of 0.01 (see to_working_scale)
ROOT_LIMIT = 1.001          # a root this close to the unit circle counts as non-stationary/non-invertible
HW_SCALES = (1, 100)         # mean level of the series during fitting (see best_ets)
HW_VARIANTS = {"HW-additive": "add", "HW-multiplicative": "mul"}


@dataclass
class Forecast:
    table: pd.DataFrame
    info: dict


# ---------------------------------------------------------------- helpers

def check_train(train):
    """Return the training data as floats, or raise if it isn't a clean monthly series."""
    if not isinstance(train.index, pd.DatetimeIndex) or len(train) <= M:
        raise ValueError(f"train needs a DatetimeIndex and more than {M} months")
    if not train.index.equals(pd.date_range(train.index[0], periods=len(train), freq="MS")):
        raise ValueError("train must be consecutive months starting on the 1st (freq 'MS')")
    values = train.astype(float)
    if not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError("train must be finite and above 0")
    return values.asfreq("MS")


def future_index(train, h):
    return pd.date_range(train.index[-1] + pd.DateOffset(months=1), periods=h, freq="MS")


def level_name(level):
    return f"{level * 100:g}"


def forecast_table(index, point, bounds):
    """bounds maps each level to its (lower, upper) arrays."""
    table = pd.DataFrame({"point": np.asarray(point, dtype=float)}, index=index)
    for level, (lower, upper) in bounds.items():
        table[f"lo{level_name(level)}"] = np.asarray(lower, dtype=float)
        table[f"hi{level_name(level)}"] = np.asarray(upper, dtype=float)
    if not np.isfinite(table.to_numpy()).all():
        raise ValueError("forecast isn't finite")
    return table


def make_info(model, choice="", aicc=None, events=None, fallback=False):
    """events is a list of (type, detail): every failure, convergence warning and fallback."""
    return {"model": model, "choice": choice, "aicc": aicc, "warnings": list(events or []), "fallback": fallback}


def fall_back(model, train, h, levels, events, reason):
    """Seasonal naive forecast, flagged as a fallback (protocol 5.1)."""
    f = seasonal_naive(train, h, levels)
    f.info = make_info(model, "seasonal naive (fallback)", None, [*events, ("fallback", reason)], True)
    return f


# ---------------------------------------------------------------- 5. seasonal naive

def seasonal_naive(train, h=1, levels=LEVELS):
    """The value 12 months earlier; intervals from the residual SD of the training seasonal differences.

    The residual SD follows FPP3 Eq. 5.1, sqrt(sum(e²) / (T - K - M)) with K = 0 and M = 12: the
    differences are not centred on their mean, so a trend widens the intervals.
    """
    y = check_train(train)
    last = y.to_numpy()[-M:]
    steps = np.arange(h)
    k = steps // M                                   # floor((h - 1) / 12) for h = 1, 2, ...
    differences = y.to_numpy()[M:] - y.to_numpy()[:-M]
    sigma = np.sqrt(np.mean(differences ** 2))
    point, se = last[steps % M], sigma * np.sqrt(k + 1)
    bounds = {lv: (point - norm.ppf((1 + lv) / 2) * se, point + norm.ppf((1 + lv) / 2) * se) for lv in levels}
    return Forecast(forecast_table(future_index(y, h), point, bounds), make_info("seasonal naive", "m = 12"))


# ---------------------------------------------------------------- 6. SARIMA

def sarima_grid(d, D):
    """(order, seasonal order, trend) for every model in the search (protocol 6.3)."""
    trends = ("n", "c") if d + D <= 1 else ("n",)
    return [((p, d, q), (P, D, Q, M), trend)
            for p, q, P, Q in product(range(3), range(3), range(2), range(2)) if p + q <= 3 and P + Q <= 1
            for trend in trends]


def sarima_label(order, seasonal, trend):
    return f"({','.join(map(str, order))})({','.join(map(str, seasonal[:3]))})12{' + constant' if trend == 'c' else ''}"


def smallest_root(res):
    """Smallest modulus among the AR, MA, seasonal AR and seasonal MA roots (seasonal ones in powers of L^12)."""
    moduli = []
    for prefix, sign in (("ar.L", -1), ("ma.L", 1), ("ar.S.L", -1), ("ma.S.L", 1)):
        coefs = [value for name, value in res.params.items() if name.startswith(prefix)]
        if np.any(coefs):
            moduli.extend(np.abs(np.roots(np.r_[1, sign * np.asarray(coefs)][::-1])))
    return min(moduli, default=np.inf)


def to_working_scale(y_log, d, D):
    """log(train) × 100, centred when the series is differenced: (working series, centre).

    The model is the same: scaling multiplies sigma by 100, and differencing removes a constant.
    On the plain log scale sigma² is so small that the optimiser's line search breaks down and
    reports good models as "not converged". The forecast and AICc are converted back.
    """
    centre = float(y_log.mean()) if d + D > 0 else 0.0
    return (y_log - centre) * SARIMA_SCALE, centre


def log_scale_aicc(res, n, d, D):
    """AICc of a working-scale fit, expressed on the log scale."""
    return float(res.aicc) - 2 * (n - d - D * M) * np.log(SARIMA_SCALE)


def fit_sarima(y_log, order, seasonal, trend, exog=None):
    model = SARIMAX(y_log, exog=exog, order=order, seasonal_order=seasonal, trend=trend,
                    enforce_stationarity=True, enforce_invertibility=True)
    return model.fit(disp=False, maxiter=SARIMA_MAXITER, cov_type="none")


def sarima(train, d, D, h=1, levels=LEVELS, exog=None):
    """SARIMA on log(train) with fixed d and D; the other orders and the constant are chosen by AICc.

    exog: an optional Series covering the training and forecast months. The model is then a
    regression on it with SARIMA errors (protocol 13.3).
    """
    y = check_train(train)
    past = future = None
    if exog is not None:
        missing = y.index.union(future_index(y, h)).difference(exog.index)
        if len(missing):
            raise ValueError(f"exog doesn't cover {len(missing)} of the training and forecast months")
        past, future = exog.loc[y.index].astype(float), exog.loc[future_index(y, h)].astype(float)
    work, centre = to_working_scale(np.log(y), d, D)
    events, best = [], None
    for spec in sarima_grid(d, D):
        label = sarima_label(*spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")          # convergence is read from mle_retvals and logged below
            try:
                res = fit_sarima(work, *spec, exog=past)
                converged, root, aicc = bool(res.mle_retvals["converged"]), smallest_root(res), log_scale_aicc(res, len(y), d, D)
            except Exception as error:               # any failed fit is logged and dropped
                events.append(("failure", f"{label}: {type(error).__name__}: {error}"))
                continue
        if not converged:
            events.append(("not converged", label))
        elif not root > ROOT_LIMIT:
            events.append(("non-stationary or non-invertible", f"{label}: smallest root {root:.5f}"))
        elif not np.isfinite(aicc):
            events.append(("failure", f"{label}: AICc isn't finite"))
        elif best is None or aicc < best[0]:
            best = (aicc, label, res)
    if best is None:
        return fall_back("SARIMA", y, h, levels, events, "no usable model in the order search")
    aicc, label, res = best
    try:
        prediction = res.get_forecast(h, exog=future)
        log_mean = np.asarray(prediction.predicted_mean) / SARIMA_SCALE + centre
        bounds = {lv: tuple(np.exp(np.asarray(prediction.conf_int(alpha=1 - lv)) / SARIMA_SCALE + centre).T) for lv in levels}
        table = forecast_table(future_index(y, h), np.exp(log_mean), bounds)
    except Exception as error:
        return fall_back("SARIMA", y, h, levels, events, f"{label}: {type(error).__name__}: {error}")
    info = make_info("SARIMA", label, aicc, events)
    info["log_mean"] = log_mean
    return Forecast(table, info)


# ---------------------------------------------------------------- 7. Holt-Winters

def fit_ets(y, kind, damped):
    return ETSModel(y, error=kind, trend="add", damped_trend=damped, seasonal=kind, seasonal_periods=M).fit(disp=False)


def best_ets(y, kind, damped):
    """Fit y rescaled to each mean level in HW_SCALES; return (fit with the highest likelihood, unit, AICc in units of y).

    Rescaling doesn't change the model. On raw units the optimiser could stop after a few steps for products
    with large volumes, far from the maximum likelihood, and still report convergence.
    """
    fits, errors = [], []
    for level in HW_SCALES:
        unit = float(y.mean()) / level
        try:
            res = fit_ets(y / unit, kind, damped)
            if not np.isfinite(res.llf):
                raise ValueError("the likelihood isn't finite")
        except Exception as error:
            errors.append(error)
            continue
        fits.append((float(res.llf) - len(y) * np.log(unit), res, unit))
    if not fits:
        raise errors[0]
    _, res, unit = max(fits, key=lambda f: f[0])
    return res, unit, float(res.aicc) + 2 * len(y) * np.log(unit)


def ets_table(res, unit, y, kind, h, levels):
    """Exact intervals for the additive model, simulated ones for the multiplicative model, in units of y."""
    options = ({"method": "exact"} if kind == "add" else
               {"method": "simulated", "simulate_repetitions": N_PATHS, "rng": SEED})
    prediction = res.get_prediction(start=len(y), end=len(y) + h - 1, **options)
    frames = {lv: prediction.summary_frame(alpha=1 - lv) for lv in levels}
    bounds = {lv: (f["pi_lower"], f["pi_upper"]) for lv, f in frames.items()}
    return forecast_table(future_index(y, h), next(iter(frames.values()))["mean"], bounds) * unit


def holt_winters(train, h=1, levels=LEVELS):
    """Forecasts for HW-additive, HW-multiplicative and HW-selected (the one with the lower AICc)."""
    y = check_train(train)
    out = {}
    for name, kind in HW_VARIANTS.items():
        events, fits = [], []
        for damped in (False, True):
            label = f"{'damped' if damped else 'undamped'}"
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    res, unit, aicc = best_ets(y, kind, damped)
                    if not np.isfinite(aicc):
                        raise ValueError("AICc isn't finite")
                    table = ets_table(res, unit, y, kind, h, levels)
                except Exception as error:
                    events.append(("failure", f"{label}: {type(error).__name__}: {error}"))
                    continue
            if not res.mle_retvals["converged"]:
                events.append(("convergence warning", label))
            fits.append((aicc, label, table))
        if fits:
            aicc, label, table = min(fits, key=lambda f: f[0])
            out[name] = Forecast(table, make_info(name, label, aicc, events))
        else:
            out[name] = fall_back(name, y, h, levels, events, "both damping options failed")
    usable = [f for f in out.values() if not f.info["fallback"]]
    if usable:
        best = min(usable, key=lambda f: f.info["aicc"])
        out["HW-selected"] = Forecast(best.table.copy(), make_info(
            "HW-selected", f"{best.info['model']}, {best.info['choice']}", best.info["aicc"]))
    else:
        out["HW-selected"] = fall_back("HW-selected", y, h, levels, [], "both variants failed")
    return out


# ---------------------------------------------------------------- 8. Prophet

def prophet_forecast(train, regressor=None, h=1, levels=LEVELS):
    """Prophet with the protocol's settings. regressor: a Series covering the training and forecast months."""
    from prophet import Prophet                      # imported here because it is slow to load

    for name in ("cmdstanpy", "prophet"):
        logging.getLogger(name).setLevel(logging.CRITICAL)
    y = check_train(train)
    index = future_index(y, h)
    events = []
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model = Prophet(yearly_seasonality=3, weekly_seasonality=False, daily_seasonality=False,
                            seasonality_mode="multiplicative", changepoint_prior_scale=0.05, n_changepoints=5,
                            uncertainty_samples=N_PATHS)
            history, future = pd.DataFrame({"ds": y.index, "y": y.to_numpy()}), pd.DataFrame({"ds": index})
            if regressor is not None:
                name = regressor.name or "regressor"
                model.add_regressor(name, mode="multiplicative")
                history[name], future[name] = regressor.loc[y.index].to_numpy(), regressor.loc[index].to_numpy()
            model.fit(history, seed=SEED)
            np.random.seed(SEED)
            samples = model.predictive_samples(future)["yhat"]
            point = model.predict(future)["yhat"]
            bounds = {lv: np.quantile(samples, [(1 - lv) / 2, (1 + lv) / 2], axis=1) for lv in levels}
            table = forecast_table(index, point, bounds)
        events += [("convergence warning", str(w.message)) for w in caught if "converge" in str(w.message).lower()]
    except Exception as error:
        return fall_back("Prophet", y, h, levels, events, f"{type(error).__name__}: {error}")
    return Forecast(table, make_info("Prophet", "no regressor" if regressor is None else f"regressor: {name}", None, events))


# ---------------------------------------------------------------- all models, and metrics

def forecast_all(train, d, D, h=1, levels=LEVELS, regressor=None):
    """Every model on one training series: {model name: Forecast}."""
    return {"seasonal naive": seasonal_naive(train, h, levels), "SARIMA": sarima(train, d, D, h, levels),
            **holt_winters(train, h, levels), "Prophet": prophet_forecast(train, regressor, h, levels)}


def _errors(actual, forecast):
    return np.asarray(actual, dtype=float) - np.asarray(forecast, dtype=float)


def mae(actual, forecast):
    return float(np.mean(np.abs(_errors(actual, forecast))))


def rmse(actual, forecast):
    return float(np.sqrt(np.mean(_errors(actual, forecast) ** 2)))


def mape(actual, forecast):
    """In percent. Every actual value must be above 0."""
    actual = np.asarray(actual, dtype=float)
    if (actual <= 0).any():
        raise ValueError("MAPE needs every actual value to be above 0")
    return float(np.mean(np.abs(_errors(actual, forecast)) / actual) * 100)


def seasonal_naive_mae(train):
    """In-sample MAE of the seasonal naive method, the scale for MASE."""
    values = np.asarray(train, dtype=float)
    return float(np.mean(np.abs(values[M:] - values[:-M])))


def mase(errors, scale):
    """Mean absolute error divided by a scale that the caller fixes (protocol 3.4 and 12.5)."""
    if not scale > 0:
        raise ValueError("the MASE scale must be above 0")
    return float(np.mean(np.abs(np.asarray(errors, dtype=float))) / scale)
