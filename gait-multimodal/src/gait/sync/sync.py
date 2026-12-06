"""Align vision / IMU / sEMG onto one master timeline.

Strategy: host timestamps + a physical sync event (heel stomp) detected in
each stream, refined by cross-correlation; then resample to a common grid or
normalize to 0-100% gait cycle.
"""
from __future__ import annotations
import numpy as np


def detect_sync_event(signal: np.ndarray, t: np.ndarray) -> float:
    """Return the timestamp of the sharp stomp spike in a 1-D signal. TODO."""
    raise NotImplementedError


def align_streams(streams: dict) -> dict:
    """Given {name: (t, data)} return the same, shifted to a common origin. TODO."""
    raise NotImplementedError
