"""Spatiotemporal gait parameters from a 3-D skeleton + detected events.

All spatial quantities are computed as distances BETWEEN BODY LANDMARKS
(e.g. the fore-aft separation of the two feet at heel strike), never as
displacement through the world. That keeps them valid when the camera travels
with the subject -- as with the walker-mounted rig in multi-gait-posture, where
the body never translates in the camera frame.

  step length   : |fore-aft distance between the two feet| at a heel strike
  stride length : consecutive left + right step lengths
  stride time   : time between successive heel strikes of the SAME foot
  gait speed    : stride length / stride time
"""
from __future__ import annotations

import numpy as np


def _axis(skeleton, joint: str, axis: str) -> np.ndarray:
    return skeleton[f"{joint}_{axis}"].to_numpy(dtype=float)


def _step_lengths(skeleton, hs, ipsi_foot, contra_foot, axis, polarity):
    """Fore-aft separation of the feet at each heel strike of the ipsilateral foot."""
    ip = _axis(skeleton, ipsi_foot, axis)
    ct = _axis(skeleton, contra_foot, axis)
    out = []
    for i in hs:
        if 0 <= i < len(ip):
            out.append(polarity * (ip[i] - ct[i]))
    return np.asarray(out, dtype=float)


def compute(skeleton, events, fps: float = 30.0, forward_axis: str | None = None,
            feet=("left_foot", "right_foot")) -> dict:
    """Return a dict of spatiotemporal parameters for one trial."""
    if forward_axis is None:
        from gait.pose.frames import detect_axes
        forward_axis = detect_axes(skeleton)["forward"]

    left_foot, right_foot = feet
    out: dict = {"fps": fps, "n_frames": len(skeleton),
                 "duration_s": len(skeleton) / fps}

    per_side = {}
    for side, ipsi, contra in (("left", left_foot, right_foot),
                               ("right", right_foot, left_foot)):
        ev = events[side]
        hs, to = np.asarray(ev.hs), np.asarray(ev.to)

        stride_frames = np.diff(hs) if len(hs) > 1 else np.array([])
        stride_time = stride_frames / fps

        steps = _step_lengths(skeleton, hs, ipsi, contra, forward_axis, ev.polarity)
        steps = steps[np.isfinite(steps)]
        # a heel strike should place the ipsilateral foot IN FRONT -> positive
        step_len = np.abs(steps)

        # stance/swing from HS -> next TO -> next HS
        stance, swing = [], []
        for i in range(len(hs) - 1):
            nxt = to[(to > hs[i]) & (to < hs[i + 1])]
            if nxt.size:
                stance.append((nxt[0] - hs[i]) / fps)
                swing.append((hs[i + 1] - nxt[0]) / fps)

        per_side[side] = {
            "n_strides": int(len(stride_time)),
            "stride_time_s": float(np.mean(stride_time)) if stride_time.size else np.nan,
            "stride_time_cv": float(np.std(stride_time) / np.mean(stride_time)) if stride_time.size and np.mean(stride_time) else np.nan,
            "step_length_m": float(np.mean(step_len)) if step_len.size else np.nan,
            "stance_time_s": float(np.mean(stance)) if stance else np.nan,
            "swing_time_s": float(np.mean(swing)) if swing else np.nan,
            "stance_pct": float(ev.stance_fraction * 100) if np.isfinite(ev.stance_fraction) else np.nan,
        }

    out["left"], out["right"] = per_side["left"], per_side["right"]

    sl_l, sl_r = per_side["left"]["step_length_m"], per_side["right"]["step_length_m"]
    st_l, st_r = per_side["left"]["stride_time_s"], per_side["right"]["stride_time_s"]

    stride_length = np.nansum([sl_l, sl_r]) if np.isfinite([sl_l, sl_r]).any() else np.nan
    stride_time = np.nanmean([st_l, st_r])

    out["stride_length_m"] = float(stride_length)
    out["stride_time_s"] = float(stride_time)
    out["gait_speed_mps"] = float(stride_length / stride_time) if stride_time and np.isfinite(stride_time) else np.nan
    out["cadence_steps_min"] = float(120.0 / stride_time) if stride_time and np.isfinite(stride_time) else np.nan

    # symmetry index: 2|L-R| / (L+R) * 100
    def _si(a, b):
        return float(200.0 * abs(a - b) / (a + b)) if np.isfinite([a, b]).all() and (a + b) else np.nan
    out["step_length_symmetry_pct"] = _si(sl_l, sl_r)
    out["stride_time_symmetry_pct"] = _si(st_l, st_r)
    return out
