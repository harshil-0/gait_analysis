"""Temporal smoothing for landmark trajectories (One-Euro / Savitzky-Golay)."""
from __future__ import annotations
import numpy as np


class OneEuroFilter:
    """Speed-adaptive low-pass filter, good for pose jitter. TODO implement."""

    def __init__(self, freq, mincutoff=1.0, beta=0.0, dcutoff=1.0):
        self.freq = freq
        self.mincutoff = mincutoff
        self.beta = beta
        self.dcutoff = dcutoff

    def __call__(self, x, t=None):
        raise NotImplementedError


def savgol_smooth(x: np.ndarray, window: int = 7, order: int = 3) -> np.ndarray:
    from scipy.signal import savgol_filter
    return savgol_filter(x, window, order, axis=0)
