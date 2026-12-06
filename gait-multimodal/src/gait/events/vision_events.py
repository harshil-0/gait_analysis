"""Heel-strike / toe-off detection from a 3-D skeleton (Zeni coordinate method).

Zeni et al. (2008): using the pelvis/sacrum as a moving reference,
  * heel strike (HS) = the instant the heel is at its MAXIMUM FORWARD distance
    from the pelvis,
  * toe off  (TO)    = the instant the toe is at its MAXIMUM BACKWARD distance
    from the pelvis.

Because both quantities are measured *relative to the pelvis*, the method works
in any coordinate frame -- including a camera that travels with the subject
(e.g. the walker-mounted cameras in multi-gait-posture), where the body does not
translate in the image at all.

Which sign of the forward axis counts as "forward" depends on the capture rig,
so `detect` determines the polarity automatically: it tries both assignments and
keeps the one whose stance phase lands closest to the physiological ~60% of the
gait cycle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np
from scipy.signal import find_peaks, savgol_filter

STANCE_FRACTION_REF = 0.60   # healthy stance ~60% of the gait cycle


@dataclass
class SideEvents:
    side: str
    hs: np.ndarray                      # heel-strike frame indices
    to: np.ndarray                      # toe-off frame indices
    polarity: int                       # +1 or -1 (sign of "forward")
    stance_fraction: float = np.nan     # mean stance / stride


@dataclass
class EventResult:
    fps: float
    sides: dict = field(default_factory=dict)   # 'left'/'right' -> SideEvents

    def __getitem__(self, k):
        return self.sides[k]


def _smooth(x: np.ndarray, window: int = 9, order: int = 3) -> np.ndarray:
    n = len(x)
    if n < 5:
        return x
    w = min(window, n if n % 2 else n - 1)
    if w % 2 == 0:
        w -= 1
    if w <= order:
        return x
    return savgol_filter(x, w, order)


def _rel(df, joint: str, pelvis: str, axis: str) -> np.ndarray:
    return (df[f"{joint}_{axis}"] - df[f"{pelvis}_{axis}"]).to_numpy(dtype=float)


def _extrema(x: np.ndarray, min_dist: int, maxima: bool) -> np.ndarray:
    sig = x if maxima else -x
    span = np.nanmax(sig) - np.nanmin(sig)
    idx, _ = find_peaks(sig, distance=max(1, min_dist), prominence=0.15 * span if span > 0 else None)
    return idx


def _stance_fraction(hs: np.ndarray, to: np.ndarray) -> float:
    """Mean (TO - HS) / (next HS - HS); NaN when there are too few events."""
    if len(hs) < 2 or len(to) == 0:
        return np.nan
    fracs = []
    for i in range(len(hs) - 1):
        nxt = to[(to > hs[i]) & (to < hs[i + 1])]
        if nxt.size:
            fracs.append((nxt[0] - hs[i]) / (hs[i + 1] - hs[i]))
    return float(np.mean(fracs)) if fracs else np.nan


def detect(
    skeleton,
    fps: float = 30.0,
    forward_axis: str | None = None,
    pelvis: str = "pelvis",
    sides=(("left", "left_foot", "left_toe"), ("right", "right_foot", "right_toe")),
    min_cycle_s: float = 0.6,
    smooth: bool = True,
) -> EventResult:
    """Detect HS/TO per side from a skeleton DataFrame.

    `skeleton` columns must be named '<joint>_<axis>' (e.g. 'left_foot_z').
    `forward_axis=None` (default) auto-detects the capture system's convention.
    Returns an EventResult; frame indices are rows of `skeleton`.
    """
    if forward_axis is None:
        from gait.pose.frames import detect_axes
        forward_axis = detect_axes(skeleton)["forward"]

    min_dist = int(round(min_cycle_s * fps))
    res = EventResult(fps=fps)

    for side, foot, toe in sides:
        f = _rel(skeleton, foot, pelvis, forward_axis)
        t = _rel(skeleton, toe, pelvis, forward_axis)
        if smooth:
            f, t = _smooth(f), _smooth(t)

        best = None
        for pol in (+1, -1):
            # polarity +1: forward = +axis  -> HS at maxima of foot, TO at minima of toe
            hs = _extrema(f, min_dist, maxima=(pol > 0))
            to = _extrema(t, min_dist, maxima=(pol < 0))
            sf = _stance_fraction(hs, to)
            score = abs(sf - STANCE_FRACTION_REF) if np.isfinite(sf) else np.inf
            if best is None or score < best[0]:
                best = (score, pol, hs, to, sf)

        _, pol, hs, to, sf = best
        if not np.isfinite(sf):
            pelvis_col = skeleton[f"{pelvis}_{forward_axis}"].dropna()
            if len(pelvis_col) >= 2:
                delta = pelvis_col.iloc[-1] - pelvis_col.iloc[0]
                if abs(delta) > 1e-3:
                    pol = 1 if delta >= 0 else -1
                    hs = _extrema(f, min_dist, maxima=(pol > 0))
                    to = _extrema(t, min_dist, maxima=(pol < 0))

        res.sides[side] = SideEvents(side=side, hs=hs, to=to, polarity=pol, stance_fraction=sf)

    return res
