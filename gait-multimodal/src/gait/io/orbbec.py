"""Read Orbbec RGB-D recordings (RGB frames + aligned depth) into arrays.

Backend: pyorbbecsdk (live) or a saved recording (.mkv/.bag + .npy depth).
Returns frames with host timestamps for synchronization.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class RGBDFrame:
    timestamp: float          # host monotonic seconds
    rgb: np.ndarray           # (H, W, 3) uint8
    depth: np.ndarray         # (H, W) uint16, millimetres
    intrinsics: dict          # fx, fy, cx, cy for the depth/aligned stream


def read_recording(path: str):
    """Yield RGBDFrame objects from a saved Orbbec recording. TODO."""
    raise NotImplementedError
