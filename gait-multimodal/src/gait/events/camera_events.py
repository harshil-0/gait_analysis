"""View-independent gait events from the vertical motion of the ankle.

Why this exists: the Zeni method (events/vision_events.py) needs the foot's
FORE-AFT position, which a head-on camera cannot see (milestone 2). Vertical
position, however, lies in the image plane in any view, so it stays measurable.

Once per stride each ankle passes its LOWEST point while the foot is planted, and
rises during swing. The time of that lowest point is a well-defined landmark event
that a camera and an inertial suit can both measure, so their timings can be
compared like for like -- without having to agree on where "heel strike" is.

    height_j(t) = vertical position of ankle j relative to the pelvis/hips
    t_low       = local minimum of height_j(t), at least `min_stride_s` apart

Measuring relative to the pelvis cancels the slow drift caused by perspective and
by the walker approaching the camera. This is a simple design choice of this
project, not a published method; its agreement with the suit is what is tested.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import find_peaks

from gait.preprocess.imu import lowpass


def scale_normalise(height, fs: float, window_s: float = 3.0) -> np.ndarray:
    """Divide by the walker's apparent size so strides far and near are comparable.

    In pixel coordinates a person walking towards the camera grows steadily, so the
    ankle's excursion grows too and a fixed prominence threshold would reject the
    early, small strides. Dividing by a slow moving average of the absolute height
    removes that growth. Not needed for metric (MediaPipe world) coordinates.
    """
    h = np.asarray(height, dtype=float)
    w = max(3, int(round(window_s * fs)))
    ok = np.isfinite(h)
    filled = np.interp(np.arange(len(h)), np.flatnonzero(ok), h[ok]) if ok.sum() > 2 else h
    scale = np.convolve(np.abs(filled), np.ones(w) / w, mode="same")
    return h / np.where(scale > 0, scale, np.nan)


def ankle_height(foot, pelvis, vertical_points_down: bool | None = None) -> np.ndarray:
    """Ankle height above the pelvis-level reference: larger = higher up.

    `foot` and `pelvis` are 1-D coordinates along the vertical axis. If the axis
    points down (image y, MediaPipe world y) the sign is flipped; when
    `vertical_points_down` is None it is inferred, since the ankle must sit below
    the pelvis on average.
    """
    rel = np.asarray(foot, dtype=float) - np.asarray(pelvis, dtype=float)
    if vertical_points_down is None:
        vertical_points_down = np.nanmean(rel) > 0
    return -rel if vertical_points_down else rel


def lowest_point_events(t, height, min_stride_s: float = 0.6, prominence_frac: float = 0.15,
                        smooth_hz: float = 6.0, detrend_hz: float = 0.4) -> np.ndarray:
    """Times (s) at which the ankle is at its lowest point, once per stride.

    Gaps (NaN) are bridged by interpolation before smoothing; samples that were
    missing do not themselves become events. The slow trend (below `detrend_hz`)
    is removed first: a person walking towards a camera drifts steadily in the
    image, and that drift would otherwise swamp the stride-by-stride ripple.
    """
    t = np.asarray(t, dtype=float)
    h = np.asarray(height, dtype=float)
    ok = np.isfinite(t) & np.isfinite(h)
    if ok.sum() < 20:
        return np.array([])
    t, h = t[ok], h[ok]
    fs = 1.0 / float(np.median(np.diff(t)))
    h = lowpass(h, fs, fc=smooth_hz)
    if detrend_hz and detrend_hz > 0:
        h = h - lowpass(h, fs, fc=detrend_hz, order=2)
    span = np.nanmax(h) - np.nanmin(h)
    idx, _ = find_peaks(-h, distance=max(1, int(round(min_stride_s * fs))),
                        prominence=prominence_frac * span if span > 0 else None)
    return t[idx]
