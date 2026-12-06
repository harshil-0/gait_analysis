"""Loader for the Toronto Older Adults Gait Archive (Figshare, CC-BY/CC0).

The project's RGB source: 14 older adults walking, filmed at 1080p from two
heights, with Xsens IMU 3-D ground truth for 11 of them, pre-computed
OpenPose / AlphaPose / Detectron 2-D poses, and clinical scores
(POMA, Berg Balance, TUG, falls history).

Layout under `data/external/toronto-older-adults-gait/`:
    Videos.zip                      -> Videos/OAW01-top.mp4, OAW01-bottom.mp4, ...
    Xsens/Xsens/OAW01.csv|.bvh      -> 3-D joint positions @100 Hz
    PoseTracking/Pose Tracking/{Alphapose,Detectron,OpenPose}/<id>/
    Participants_Table1.xlsx        -> demographics + clinical scores

Xsens columns are renamed to the SAME canonical scheme used by
`gait.io.multi_gait_posture` ('<joint>_<axis>'), so the shared event-detection
and feature code runs unchanged on both datasets.

NOTE: Toronto's Xsens export carries only the pelvis and lower limbs -- there is
no trunk segment -- so hip flexion (which needs a trunk axis) is unavailable
here; knee and ankle angles are.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

DEFAULT_BASE = "data/external/toronto-older-adults-gait"
XSENS_FPS = 100.0
POSE_ESTIMATORS = ("Alphapose", "Detectron", "OpenPose")

# Toronto short name -> our canonical joint name
JOINT_MAP = {
    "Pelvis": "pelvis",
    "RULeg": "right_upper_leg", "RLLeg": "right_lower_leg",
    "RFoot": "right_foot",      "RToe": "right_toe",
    "LULeg": "left_upper_leg",  "LLLeg": "left_lower_leg",
    "LFoot": "left_foot",       "LToe": "left_toe",
}


def _base(base=None) -> Path:
    return Path(base or DEFAULT_BASE)


def participants(base=None) -> pd.DataFrame:
    """Demographics + clinical scores (POMA-Balance/Gait, BBS, TUG, falls)."""
    return pd.read_excel(_base(base) / "Participants_Table1.xlsx")


def list_subjects(base=None):
    """Subject IDs that have Xsens ground truth (e.g. 'OAW01')."""
    d = _base(base) / "Xsens" / "Xsens"
    return sorted(p.stem for p in d.glob("*.csv"))


def load_xsens(subject: str, base=None) -> pd.DataFrame:
    """3-D joint positions for one subject, renamed to canonical '<joint>_<axis>'.

    Adds a 't' column in seconds. Leading all-zero startup rows are dropped.
    """
    p = _base(base) / "Xsens" / "Xsens" / f"{subject}.csv"
    df = pd.read_csv(p)
    df.columns = [c.strip() for c in df.columns]

    ren = {}
    for short, canon in JOINT_MAP.items():
        for ax in ("X", "Y", "Z"):
            if f"{short}{ax}" in df.columns:
                ren[f"{short}{ax}"] = f"{canon}_{ax.lower()}"
    out = df.rename(columns=ren)
    keep = [c for c in out.columns if any(c.startswith(f"{j}_") for j in JOINT_MAP.values())]
    out = out[keep].apply(pd.to_numeric, errors="coerce")

    # drop leading rows where every joint sits at the origin (capture startup)
    nz = (out.abs().sum(axis=1) > 1e-6).to_numpy()
    if nz.any():
        out = out.iloc[np.argmax(nz):].reset_index(drop=True)
    out.insert(0, "t", np.arange(len(out)) / XSENS_FPS)
    return out


def video_paths(base=None) -> dict:
    """{subject: {'top': Path, 'bottom': Path}} for extracted videos (if unzipped)."""
    d = _base(base) / "Videos"
    res: dict = {}
    if not d.exists():
        return res
    for v in sorted(d.glob("*.mp4")):
        stem = v.stem
        if "-" not in stem:
            continue
        subj, view = stem.rsplit("-", 1)
        res.setdefault(subj, {})[view] = v
    return res


def pose_dir(estimator: str, base=None) -> Path:
    """Directory of pre-computed 2-D poses for one estimator."""
    return _base(base) / "PoseTracking" / "Pose Tracking" / estimator
