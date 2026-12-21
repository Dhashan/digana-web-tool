"""Diebold-Mariano test of equal forecast accuracy, with the small-sample correction.

Diebold, F. X. and Mariano, R. S. (1995); Harvey, D., Leybourne, S. and Newbold, P. (1997).
The test compares two sets of forecasts, not the models behind them (Diebold, 2015).
"""

from dataclasses import dataclass

import numpy as np
from scipy.stats import t as student_t

ALTERNATIVES = ("two-sided", "less", "greater")


@dataclass(frozen=True)
class DMResult:
    statistic: float            # with the Harvey-Leybourne-Newbold correction
    pvalue: float               # Student's t with n - 1 degrees of freedom
    n: int
    mean_differential: float    # mean of loss_a - loss_b; negative means A is more accurate
    variance_fallback: bool     # True if the long-run variance was <= 0 and the lag-0 variance was used


def hln_factor(n, h):
    """Harvey-Leybourne-Newbold factor for n forecasts h steps ahead."""
    inside = (n + 1 - 2 * h + h * (h - 1) / n) / n
    if inside <= 0:
        raise ValueError(f"{n} forecasts are too few for a horizon of {h}")
    return float(np.sqrt(inside))


def dm_test(loss_a, loss_b, h, alternative="two-sided"):
    """Test whether forecasts A and B have the same expected loss, from paired losses in time order.

    alternative "less" tests whether A has the lower loss, "greater" whether A has the higher loss.
    """
    a, b = np.asarray(loss_a, dtype=float), np.asarray(loss_b, dtype=float)
    if a.ndim != 1 or a.shape != b.shape:
        raise ValueError("loss_a and loss_b must be one-dimensional and have the same length")
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("the losses must not contain missing or infinite values")
    if alternative not in ALTERNATIVES:
        raise ValueError(f"alternative must be one of {ALTERNATIVES}")
    n = len(a)
    if h < 1 or int(h) != h or n <= h:
        raise ValueError("h must be a whole number of at least 1 and smaller than the number of losses")
    d = a - b
    mean = float(d.mean())
    if not d.any():                                     # identical losses
        return DMResult(0.0, 1.0, n, 0.0, False)
    deviation = d - mean
    autocovariance = [float(deviation[k:] @ deviation[:n - k]) / n for k in range(int(h))]
    variance = autocovariance[0] + 2 * sum(autocovariance[1:])
    fallback = variance <= 0
    if fallback:
        variance = autocovariance[0]
    if variance <= 0:
        raise ValueError("the loss differential is constant, so its variance is zero")
    statistic = float(mean / np.sqrt(variance / n) * hln_factor(n, h))
    pvalue = {"two-sided": 2 * student_t.sf(abs(statistic), n - 1), "less": student_t.cdf(statistic, n - 1),
              "greater": student_t.sf(statistic, n - 1)}[alternative]
    return DMResult(statistic, float(pvalue), n, mean, fallback)
