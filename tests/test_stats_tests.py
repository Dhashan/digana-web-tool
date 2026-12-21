"""Tests for src/stats_tests.py."""

import numpy as np
import pytest
from scipy.stats import t, ttest_rel

from src.stats_tests import dm_test, hln_factor


@pytest.fixture
def losses():
    rng = np.random.default_rng(3)
    return rng.gamma(2, 0.3, 12), rng.gamma(2, 0.4, 12)


def test_hand_worked_example():
    """d = 1..6 twice: mean 3.5, squared deviations sum to 35, so DM = 3.5 / sqrt((35/12) / 12) = 42 / sqrt(35)."""
    d = np.array([1, 2, 3, 4, 5, 6] * 2, dtype=float)
    r = dm_test(d + 10, np.full(12, 10.0), h=1)
    expected = 42 / np.sqrt(35) * np.sqrt(11 / 12)
    assert r.statistic == pytest.approx(expected, abs=1e-10)
    assert r.pvalue == pytest.approx(2 * (1 - t.cdf(expected, 11)), abs=1e-10)
    assert (r.n, r.mean_differential, r.variance_fallback) == (12, 3.5, False)


def test_long_run_variance_by_hand():
    """h = 3 with d = 1, 2, 3, 4, 5, 6: autocovariances (17.5, 8.75, 1) / 6, so the variance is 37 / 6."""
    r = dm_test([1, 2, 3, 4, 5, 6], [0] * 6, h=3)
    factor = np.sqrt((6 + 1 - 6 + 3 * 2 / 6) / 6)
    assert r.statistic == pytest.approx(3.5 / np.sqrt(37 / 6 / 6) * factor, abs=1e-10)
    assert not r.variance_fallback


def test_h1_equals_the_paired_t_test(losses):
    r, reference = dm_test(*losses, h=1), ttest_rel(*losses)
    assert r.statistic == pytest.approx(reference.statistic, abs=1e-10)
    assert r.pvalue == pytest.approx(reference.pvalue, abs=1e-10)


@pytest.mark.parametrize("h", [1, 3])
def test_identical_losses(losses, h):
    r = dm_test(losses[0], losses[0], h=h)
    assert (r.statistic, r.pvalue, r.mean_differential) == (0, 1, 0)


@pytest.mark.parametrize("h", [1, 3])
def test_antisymmetry(losses, h):
    ab, ba = dm_test(*losses, h=h), dm_test(*losses[::-1], h=h)
    assert ab.statistic == pytest.approx(-ba.statistic, abs=1e-12)
    assert ab.pvalue == pytest.approx(ba.pvalue, abs=1e-12)


@pytest.mark.parametrize("n", [10, 12, 288])
def test_hln_factor_at_h1(n):
    assert hln_factor(n, 1) == pytest.approx(np.sqrt((n - 1) / n), abs=1e-15)


def test_variance_fallback():
    """d repeats 3, 0, 0, so lags 1 and 2 are strongly negative and the long-run variance is below zero."""
    d = np.array([3, 0, 0] * 4, dtype=float)
    r = dm_test(d, np.zeros(12), h=3)
    assert r.variance_fallback
    assert r.statistic == pytest.approx(1 / np.sqrt(2 / 12) * hln_factor(12, 3), abs=1e-10)
    assert not dm_test(d, np.zeros(12), h=1).variance_fallback


def test_one_sided_alternatives(losses):
    two, less, greater = (dm_test(*losses, h=1, alternative=a) for a in ("two-sided", "less", "greater"))
    assert less.pvalue + greater.pvalue == pytest.approx(1)
    assert min(less.pvalue, greater.pvalue) == pytest.approx(two.pvalue / 2)


def test_bad_input_is_rejected():
    with pytest.raises(ValueError, match="same length"):
        dm_test([1, 2, 3], [1, 2], h=1)
    with pytest.raises(ValueError, match="missing"):
        dm_test([1, np.nan, 3], [1, 2, 3], h=1)
    with pytest.raises(ValueError, match="constant"):
        dm_test([2, 3, 4], [1, 2, 3], h=1)
    with pytest.raises(ValueError, match="h must"):
        dm_test([1, 2, 3], [3, 2, 1], h=3)
