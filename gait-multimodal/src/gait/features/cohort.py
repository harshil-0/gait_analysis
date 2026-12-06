"""Features for the provider-segmented healthy and stroke gait recordings."""
from __future__ import annotations

import numpy as np
from scipy.integrate import trapezoid

from gait.io import stroke_gait as sg

PHASE = np.linspace(0.0, 100.0, sg.NORM_POINTS)


def stride_timing(start, stop, toe_frame, toe_normalized, fps):
    """Return duration, provider stance phase and a cross-check in percentage points."""
    start, stop, toe_frame, toe_normalized = (
        np.asarray(column, dtype=float).ravel()
        for column in (start, stop, toe_frame, toe_normalized)
    )
    if len({len(start), len(stop), len(toe_frame), len(toe_normalized)}) != 1:
        raise ValueError("Contact and toe-off columns must have the same row count")
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("Video rate must be finite and positive")
    frames = stop - start
    stance = toe_normalized / 10
    valid = (np.isfinite(start) & np.isfinite(stop) & (frames > 0)
             & (toe_frame > start) & (toe_frame < stop) & (stance > 0) & (stance < 100))
    frame_phase = np.divide(100 * (toe_frame - start), frames, where=valid,
                            out=np.full(len(start), np.nan))
    return (np.where(valid, frames / fps, np.nan), np.where(valid, stance, np.nan),
            np.abs(frame_phase - stance), valid)


def signal_rows(values, n_strides, *, envelope=False):
    """Return a checked waveform array and a per-stride usability mask."""
    y = np.asarray(values, dtype=float)
    if y.shape != (n_strides, sg.NORM_POINTS):
        return np.full((n_strides, sg.NORM_POINTS), np.nan), np.zeros(n_strides, dtype=bool)
    good = np.isfinite(y).all(axis=1) & (np.ptp(y, axis=1) > 0)
    if envelope:
        good &= (y >= 0).all(axis=1)
    return y, good


def swing_knee_peak(knee, stance_pct):
    """Maximum knee flexion from each stride's toe-off through the next contact."""
    return float(max(np.interp(stance_pct, PHASE, knee), np.max(knee[PHASE >= stance_pct])))


def envelope_area(values):
    """Mean over 0–100% phase in the provider's relative-amplitude units."""
    return trapezoid(values, x=PHASE / 100, axis=-1)
