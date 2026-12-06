"""Sagittal joint angles (hip / knee / ankle) from a 3-D skeleton.

Angles are computed from vectors between joint centres, so they are invariant
to the coordinate frame -- which is what makes them directly comparable across
a camera-mounted rig, an IMU suit, and MediaPipe output.

Conventions
-----------
knee flexion   = 180 - interior(thigh, shank)      0 = straight leg, + = flexed
hip  flexion   = 180 - interior(trunk, thigh)      + = thigh swung forward
ankle dorsi    = 90  - interior(shank, foot)       + = dorsiflexion (toes up)

Segment chain (Xsens / multi-gait-posture naming):
    pelvis -> <side>_upper_leg (hip) -> <side>_lower_leg (knee)
           -> <side>_foot (ankle)    -> <side>_toe
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CYCLE_POINTS = 101   # 0-100% of the gait cycle, 1% steps


def angle_between(v1, v2) -> float:
    """Angle between two vectors, in degrees. NaN if either has zero length.

    The norms are checked rather than softened with an epsilon: adding a
    fudge factor to the denominator biases cos below 1 and makes genuinely
    parallel vectors report a small non-zero angle.
    """
    v1, v2 = np.asarray(v1, float), np.asarray(v2, float)
    if not (np.isfinite(v1).all() and np.isfinite(v2).all()):
        return float("nan")          # missing landmarks must stay missing
    n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if n1 == 0.0 or n2 == 0.0:
        return float("nan")
    cos = float(np.dot(v1, v2) / (n1 * n2))
    # np.clip, not min/max: Python's min/max silently return the bound for NaN
    return float(np.degrees(np.arccos(np.clip(cos, -1.0, 1.0))))


def joint_angle(a, b, c) -> float:
    """Interior angle at b formed by segments b->a and b->c, in degrees."""
    return angle_between(np.asarray(a) - np.asarray(b),
                         np.asarray(c) - np.asarray(b))


def _pt(skeleton, joint: str) -> np.ndarray:
    cols = [f"{joint}_{ax}" for ax in ("x", "y", "z") if f"{joint}_{ax}" in skeleton.columns]
    return skeleton[cols].to_numpy(dtype=float)


def compute_angles(skeleton, sides=("left", "right"), trunk_top: str = "t8") -> pd.DataFrame:
    """Per-frame hip/knee/ankle flexion for each side. Returns a DataFrame."""
    out = {}
    trunk = _pt(skeleton, trunk_top)
    pelvis = _pt(skeleton, "pelvis")
    for s in sides:
        hip = _pt(skeleton, f"{s}_upper_leg")
        knee = _pt(skeleton, f"{s}_lower_leg")
        ankle = _pt(skeleton, f"{s}_foot")
        toe = _pt(skeleton, f"{s}_toe")
        n = len(skeleton)
        hipa = np.empty(n); knea = np.empty(n); anka = np.empty(n)
        for i in range(n):
            # hip flexion: trunk axis (pelvis->t8, up) vs thigh (hip->knee, down).
            # Anti-parallel when standing, so flexion = 180 - angle.
            hipa[i] = 180.0 - angle_between(trunk[i] - pelvis[i], knee[i] - hip[i])
            knea[i] = 180.0 - joint_angle(hip[i], knee[i], ankle[i])
            anka[i] = 90.0 - joint_angle(knee[i], ankle[i], toe[i])
        out[f"{s}_hip_flex"] = hipa
        out[f"{s}_knee_flex"] = knea
        out[f"{s}_ankle_dorsi"] = anka
    return pd.DataFrame(out, index=skeleton.index)


def normalize_cycles(signal: np.ndarray, hs: np.ndarray, points: int = CYCLE_POINTS) -> np.ndarray:
    """Resample each stride (heel-strike to next heel-strike) onto 0-100%.

    Returns an (n_strides, points) array.
    """
    hs = np.asarray(hs, dtype=int)
    sig = np.asarray(signal, dtype=float)
    cycles = []
    grid = np.linspace(0.0, 1.0, points)
    for i in range(len(hs) - 1):
        a, b = hs[i], hs[i + 1]
        if b <= a + 2 or b > len(sig):
            continue
        seg = sig[a:b]
        t = np.linspace(0.0, 1.0, len(seg))
        cycles.append(np.interp(grid, t, seg))
    return np.asarray(cycles) if cycles else np.empty((0, points))


def cycle_summary(angles: pd.DataFrame, events, sides=("left", "right")) -> dict:
    """Mean +- SD cycle curves and scalar peaks per joint/side."""
    res = {}
    for s in sides:
        hs = events[s].hs
        for joint in ("hip_flex", "knee_flex", "ankle_dorsi"):
            col = f"{s}_{joint}"
            cyc = normalize_cycles(angles[col].to_numpy(), hs)
            if cyc.size == 0:
                continue
            res[col] = {
                "n_cycles": int(cyc.shape[0]),
                "mean_curve": cyc.mean(axis=0),
                "sd_curve": cyc.std(axis=0),
                "peak": float(np.nanmax(cyc.mean(axis=0))),
                "trough": float(np.nanmin(cyc.mean(axis=0))),
                "rom": float(np.nanmax(cyc.mean(axis=0)) - np.nanmin(cyc.mean(axis=0))),
            }
    return res
