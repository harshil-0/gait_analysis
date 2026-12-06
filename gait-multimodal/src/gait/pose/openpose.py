"""OpenPose BODY_25 keypoints: walker tracking and canonical joint names.

OpenPose (Cao et al. 2021) returns, per frame, every person it finds as 25
keypoints (x, y, confidence) in IMAGE pixels, with y pointing DOWN. The Kuopio
clips contain several people per frame (the walker plus bystanders), in no fixed
order, so the walker must be picked out before any gait analysis.

Tracking is deliberately simple and auditable:
  1. link detections frame to frame by nearest centroid of their confident
     keypoints (a person cannot jump far in 10 ms);
  2. the walker is the track that travels furthest across the image -- in a
     sagittal view a walker crosses the frame while bystanders stand still.

BODY_25 indices used here:
  1 neck, 8 mid-hip, 9/12 right/left hip, 10/13 right/left knee,
  11/14 right/left ankle, 19/22 left/right big toe, 21/24 left/right heel.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NECK, MID_HIP = 1, 8
R_HIP, R_KNEE, R_ANKLE = 9, 10, 11
L_HIP, L_KNEE, L_ANKLE = 12, 13, 14
L_BIG_TOE, R_BIG_TOE = 19, 22
L_HEEL, R_HEEL = 21, 24

# canonical joint name -> BODY_25 index (same naming as the other skeletons)
JOINT_MAP = {
    "pelvis": MID_HIP, "t8": NECK,
    "right_upper_leg": R_HIP, "left_upper_leg": L_HIP,
    "right_lower_leg": R_KNEE, "left_lower_leg": L_KNEE,
    "right_foot": R_ANKLE, "left_foot": L_ANKLE,
    "right_toe": R_BIG_TOE, "left_toe": L_BIG_TOE,
    "right_heel": R_HEEL, "left_heel": L_HEEL,
}


def _centroid(person: np.ndarray, conf_min: float) -> np.ndarray | None:
    ok = person[:, 2] >= conf_min
    return person[ok, :2].mean(axis=0) if ok.sum() >= 4 else None


def track_walker(frames, conf_min: float = 0.1, max_jump_px: float = 150.0):
    """Pick the walker out of multi-person frames. Returns (n_frames, 25, 3), NaN where lost.

    `frames` is a list of (n_people, 25, 3) arrays (see io.kuopio.load_openpose).
    """
    n = len(frames)
    tracks: list[dict] = []                     # each: {'idx': {frame: person_index}, 'last': centroid}
    for f, people in enumerate(frames):
        used = set()
        cents = [(_centroid(p, conf_min), i) for i, p in enumerate(people)]
        cents = [(c, i) for c, i in cents if c is not None]
        # extend existing tracks with the nearest unused detection
        for tr in sorted(tracks, key=lambda t: -len(t["idx"])):
            if f - 1 not in tr["idx"] and f - 2 not in tr["idx"]:
                continue
            best = None
            for c, i in cents:
                if i in used:
                    continue
                d = float(np.linalg.norm(c - tr["last"]))
                if d <= max_jump_px and (best is None or d < best[0]):
                    best = (d, i, c)
            if best:
                tr["idx"][f] = best[1]
                tr["last"] = best[2]
                used.add(best[1])
        for c, i in cents:                       # unmatched detections start new tracks
            if i not in used:
                tracks.append({"idx": {f: i}, "last": c})
    if not tracks:
        return np.full((n, 25, 3), np.nan)

    def travel(tr):
        xs = [_centroid(frames[f][i], conf_min)[0] for f, i in sorted(tr["idx"].items())]
        return (max(xs) - min(xs)) if len(xs) > 3 else 0.0

    walker = max(tracks, key=travel)
    out = np.full((n, 25, 3), np.nan)
    for f, i in walker["idx"].items():
        out[f] = frames[f][i]
    return out


def to_canonical(kp: np.ndarray, conf_min: float = 0.1) -> pd.DataFrame:
    """(n,25,3) keypoints -> DataFrame '<joint>_x', '<joint>_y' (pixels; y down). Low confidence -> NaN."""
    cols = {}
    for name, idx in JOINT_MAP.items():
        ok = kp[:, idx, 2] >= conf_min
        cols[f"{name}_x"] = np.where(ok, kp[:, idx, 0], np.nan)
        cols[f"{name}_y"] = np.where(ok, kp[:, idx, 1], np.nan)
    return pd.DataFrame(cols)
