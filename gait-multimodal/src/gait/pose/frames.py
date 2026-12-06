"""Automatic detection of a skeleton's coordinate convention.

Different capture systems use different axis conventions -- multi-gait-posture
is Y-up with Z fore-aft, Toronto's Xsens export is Z-up. Rather than hard-code
either, infer the axes from the geometry itself:

  vertical : the axis with the largest pelvis-to-foot separation (body height)
  forward  : of the remaining two, the axis in which the feet swing most
             relative to the pelvis (fore-aft excursion dominates gait)
  lateral  : whatever is left
"""
from __future__ import annotations

import numpy as np

AXES = ("x", "y", "z")


def _col(skeleton, joint, ax):
    return skeleton[f"{joint}_{ax}"].to_numpy(dtype=float)


def detect_axes(skeleton, pelvis: str = "pelvis",
                feet=("left_foot", "right_foot")) -> dict:
    """Return {'vertical': ax, 'forward': ax, 'lateral': ax}."""
    present_axes = tuple(a for a in AXES if f"{pelvis}_{a}" in skeleton.columns)
    if not present_axes:
        present_axes = AXES

    # 1) vertical = biggest pelvis->foot offset
    # NaN-safe throughout: pose estimators leave gaps on undetected frames, and
    # a plain mean would make every axis NaN and silently pick the first key.
    sep = {}
    for ax in present_axes:
        p = np.nanmean(_col(skeleton, pelvis, ax))
        f = np.nanmean([np.nanmean(_col(skeleton, ft, ax)) for ft in feet])
        sep[ax] = abs(p - f)
    if not np.isfinite(list(sep.values())).any():
        raise ValueError("detect_axes: no finite samples in skeleton")
    vertical = max(sep, key=lambda k: (np.isfinite(sep[k]), sep[k]))

    # 2) forward = largest foot-relative-to-pelvis excursion among the rest
    exc = {}
    for ax in present_axes:
        if ax == vertical:
            continue
        rng = []
        for ft in feet:
            rel = _col(skeleton, ft, ax) - _col(skeleton, pelvis, ax)
            if np.isfinite(rel).any():
                rng.append(np.nanmax(rel) - np.nanmin(rel))
        exc[ax] = float(np.nanmean(rng)) if rng else np.nan
    forward = max(exc, key=lambda k: (np.isfinite(exc[k]), exc[k]))
    lateral = next((a for a in present_axes if a not in (vertical, forward)), None)
    return {"vertical": vertical, "forward": forward, "lateral": lateral,
            "vertical_sep_m": float(sep[vertical]), "forward_excursion_m": float(exc[forward])}
