"""Tests for waveform alignment/comparison using signals with a KNOWN lag."""
import numpy as np
import pytest

from gait.validation import align

FPS = 100.0
TRUE_LAG = 0.37          # < PERIOD, so the lag is unambiguous (see note below)
PERIOD = 1.1             # gait-like period


def _gait_like(t, phase=0.0):
    """Harmonic-rich, amplitude-modulated gait-like signal.

    Two properties matter for these tests:
      * the lag under test is smaller than one PERIOD, otherwise cross-
        correlation could legitimately return an equally-valid alignment one
        period away and the "expected" value would be arbitrary;
      * a slow amplitude envelope breaks exact periodicity, giving the
        correlation a unique global peak (as a real walking bout does).
    """
    w = 2 * np.pi / PERIOD
    base = (30 * np.sin(w * t + phase)
            + 8 * np.sin(2 * w * t + 0.7 + phase)
            + 3 * np.sin(3 * w * t + 1.9 + phase))
    env = 1.0 + 0.5 * np.exp(-((t - 18.0) ** 2) / (2 * 7.0 ** 2))
    return base * env


def test_resample_grid_rate():
    t = np.linspace(0, 10, 137)
    g, y = align.resample(t, np.sin(t), fps=50.0)
    dt = np.diff(g)
    assert np.allclose(dt, 1 / 50.0, atol=1e-9)
    assert len(g) == len(y)


def test_resample_drops_nans():
    t = np.linspace(0, 5, 100)
    y = np.sin(t); y[10:20] = np.nan
    g, r = align.resample(t, y, fps=50.0)
    assert np.isfinite(r).all()


def test_best_lag_recovers_known_offset():
    t = np.arange(0, 40, 1 / FPS)
    ref = _gait_like(t)
    est = _gait_like(t - TRUE_LAG)          # estimate trails by TRUE_LAG
    lag, peak = align.best_lag(ref, est, FPS, max_lag_s=5.0)
    assert lag == pytest.approx(-TRUE_LAG, abs=0.05)
    assert peak > 0.9


def test_compare_after_alignment_is_near_perfect():
    t = np.arange(0, 40, 1 / FPS)
    ref = _gait_like(t)
    tb = t + TRUE_LAG                        # b's clock starts later
    est = _gait_like(t)
    res = align.compare(t, ref, tb, est, fps=FPS, max_lag_s=5.0)
    assert res["r"] > 0.99
    assert res["rmse"] < 1.5                 # degrees, on a ~60 deg swing
    assert abs(res["lag_s"]) == pytest.approx(TRUE_LAG, abs=0.1)


def test_compare_detects_poor_match():
    t = np.arange(0, 30, 1 / FPS)
    ref = _gait_like(t)
    est = np.random.default_rng(0).normal(0, 20, len(t))
    res = align.compare(t, ref, t, est, fps=FPS)
    assert res["r"] < 0.5


def test_compare_handles_different_rates():
    t_ref = np.arange(0, 30, 1 / 100.0)
    t_est = np.arange(0, 30, 1 / 29.0)       # video-like rate
    res = align.compare(t_ref, _gait_like(t_ref), t_est, _gait_like(t_est), fps=50.0)
    assert res["r"] > 0.98


def test_compare_returns_empty_on_tiny_input():
    # a single sample cannot be interpolated onto a grid
    res = align.compare([0.0], [0.0], [0.0], [0.0], fps=50.0)
    assert res["n"] == 0
