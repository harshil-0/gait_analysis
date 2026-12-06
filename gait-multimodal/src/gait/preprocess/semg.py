"""Utilities for raw sEMG and already processed activation envelopes."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt, iirnotch


def bandpass(x, fs, lo=20.0, hi=450.0, order=4):
    b, a = butter(order, [lo, hi], btype="band", fs=fs)
    return filtfilt(b, a, x)


def notch(x, fs, f0=50.0, q=30.0):
    b, a = iirnotch(f0, q, fs)
    return filtfilt(b, a, x)


def linear_envelope(x, fs, cutoff=6.0, order=4):
    b, a = butter(order, cutoff, btype="low", fs=fs)
    return filtfilt(b, a, np.abs(x))


def normalize_mvc(env, mvc_peak):
    return 100.0 * env / mvc_peak


def prepare_mav(mav_v: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Mask unusable MAV samples and estimate a within-trial scale per channel.

    Simultaneous zero in every channel is treated as missing. Isolated zeros
    within a channel are retained. A constant or nonpositive channel has no
    usable scale. The positive-sample 95th percentile is in volts.
    """
    valid = np.isfinite(mav_v) & (mav_v >= 0)
    valid.loc[mav_v.eq(0).all(axis=1), :] = False
    clean = mav_v.where(valid, np.nan)
    scale = clean.where(clean > 0).quantile(0.95)
    scale = scale.where(clean.max() > clean.min())
    return clean, scale
