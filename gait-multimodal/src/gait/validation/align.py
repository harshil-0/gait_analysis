"""Time-align and compare two angle waveforms from different sensors.

MediaPipe (video rate, ~26-30 Hz) and the Xsens reference (100 Hz) are recorded
on independent clocks with different start times and durations, so before any
error metric is meaningful the two series must be put on a common time base and
the unknown offset removed.

Strategy
--------
1. Resample both onto a common grid (linear interpolation over valid samples).
2. Estimate the constant lag by normalised cross-correlation of the two
   (mean-removed) signals, searching +-`max_lag_s`.
3. Shift, keep the overlap, and report RMSE / Pearson r / MAE.

Comparing JOINT ANGLES rather than 3-D positions is deliberate: an angle is
invariant to the coordinate frame, so no spatial registration between the
camera and the IMU suit is required.
"""
from __future__ import annotations

import numpy as np


def resample(t, y, fps: float, t0: float | None = None, t1: float | None = None):
    """Linear-interpolate (t, y) onto a uniform grid at `fps`. NaNs are dropped."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(t) & np.isfinite(y)
    if ok.sum() < 2:
        return np.array([]), np.array([])
    t, y = t[ok], y[ok]
    t0 = float(t[0]) if t0 is None else t0
    t1 = float(t[-1]) if t1 is None else t1
    if t1 <= t0:
        return np.array([]), np.array([])
    grid = np.arange(t0, t1, 1.0 / fps)
    return grid, np.interp(grid, t, y)


def best_lag(a, b, fps: float, max_lag_s: float = 10.0):
    """Lag (seconds) to apply to `b` so it best matches `a`, by cross-correlation.

    Returns (lag_seconds, peak_normalised_correlation).
    """
    a = np.asarray(a, float); b = np.asarray(b, float)
    a = a - np.nanmean(a); b = b - np.nanmean(b)
    a = np.nan_to_num(a); b = np.nan_to_num(b)
    if a.size < 4 or b.size < 4:
        return 0.0, np.nan
    n = int(round(max_lag_s * fps))
    corr = np.correlate(a, b, mode="full")
    denom = np.sqrt(np.sum(a ** 2) * np.sum(b ** 2))
    corr = corr / denom if denom > 0 else corr
    lags = np.arange(-(len(b) - 1), len(a))
    keep = np.abs(lags) <= n
    corr, lags = corr[keep], lags[keep]
    k = int(np.argmax(corr))
    return float(lags[k] / fps), float(corr[k])


def _shift_overlap(a, b, lag_samples: int):
    """Align b to a by an integer sample shift; return the overlapping pair."""
    if lag_samples > 0:
        a2, b2 = a[lag_samples:], b[: len(b) - lag_samples]
    elif lag_samples < 0:
        k = -lag_samples
        a2, b2 = a[: len(a) - k], b[k:]
    else:
        a2, b2 = a, b
    m = min(len(a2), len(b2))
    return a2[:m], b2[:m]


def compare(t_a, y_a, t_b, y_b, fps: float = 50.0, max_lag_s: float = 10.0) -> dict:
    """Align two waveforms and report agreement metrics.

    `a` is the reference (e.g. Xsens), `b` the estimate (e.g. MediaPipe).
    """
    ga, ya = resample(t_a, y_a, fps)
    gb, yb = resample(t_b, y_b, fps)
    if ya.size < 8 or yb.size < 8:
        return {"n": 0, "rmse": np.nan, "r": np.nan, "mae": np.nan, "lag_s": np.nan}

    # Each series is resampled onto a grid starting at its OWN first timestamp,
    # so the difference of grid origins carries part of the true offset. The
    # cross-correlation only recovers the remaining index-space lag; the total
    # clock offset is the sum of the two. (For our data both streams start at
    # t=0, so origin_offset is 0 and this reduces to the correlation lag.)
    origin_offset = float(ga[0] - gb[0])

    lag_idx_s, peak = best_lag(ya, yb, fps, max_lag_s)
    A, B = _shift_overlap(ya, yb, int(round(lag_idx_s * fps)))
    lag_s = lag_idx_s - origin_offset
    if len(A) < 8:
        return {"n": len(A), "rmse": np.nan, "r": np.nan, "mae": np.nan, "lag_s": lag_s}

    diff = A - B
    r = float(np.corrcoef(A, B)[0, 1]) if np.std(A) > 0 and np.std(B) > 0 else np.nan
    return {
        "n": int(len(A)),
        "rmse": float(np.sqrt(np.mean(diff ** 2))),
        "mae": float(np.mean(np.abs(diff))),
        "bias": float(np.mean(diff)),
        "r": r,
        "lag_s": float(lag_s),
        "lag_index_s": float(lag_idx_s),
        "xcorr_peak": float(peak),
        "ref": A, "est": B,
    }
