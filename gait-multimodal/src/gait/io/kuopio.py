"""Loader for the Kuopio gait dataset (Lavikainen et al., Data in Brief 2024).

51 healthy adults walking barefoot over a row of force plates, three speeds
(slow / comfortable / fast), about 65 trials each. This is our SIDE-VIEW dataset:

  * IMU    -- 7 Xsens MTw Awinda sensors at 100 Hz. The MATLAB files hold
              acceleration and ORIENTATION (quaternion, rotation matrix) but NO
              gyroscope channel, so angular velocity must be derived from
              orientation (`preprocess.imu.angular_velocity_from_quat`).
  * Force  -- 5 plates in the Vicon C3D analog channels at 1 kHz. In every trial
              three consecutive plates are stepped on, by alternating feet.
  * Camera -- sagittal video already processed with OpenPose BODY_25: one JSON per
              frame, only the STANCE window of a step (about 1 s), with several
              people detected per frame. There is no raw video.

Trial names are '<l|r>_<slow|comf|fast>_<NN>'. Subjects 11, 14, 37 and 49 have no
IMU or keypoints. The IMU and the motion capture start together on a trigger, so
both are treated as sharing t = 0; any residual offset is estimated per subject
and reported.

Layout after `scripts/m6_extract_kuopio.py`:
    <root>/<subject>/imu_extracted/data_<trial>.mat
    <root>/<subject>/mocap/<trial>.c3d
    <root>/<subject>/openpose/json_<trial>/<trial>_stance_<frame>_keypoints.json
"""
from __future__ import annotations

from pathlib import Path
import glob
import json
import numpy as np
import pandas as pd
import scipy.io as sio

ROOT = Path("data/external/kuopio-gait")
EXTRACTED = ROOT / "extracted"
IMU_FS = 100.0
NO_DATA = {11, 14, 37, 49}

# sensor ID -> body location (readme). Subjects 1 and 2 have a different left-foot ID.
SENSORS = {
    "pelvis": "B42DA3",
    "right_thigh": "B42DA2", "left_thigh": "B42D4D",
    "right_shank": "B42DAE", "left_shank": "B42D53",
    "right_foot": "B42D48", "left_foot": "B42D51",
}
LEFT_FOOT_ALT = "B42D4E"       # subjects 01 and 02
SPEEDS = ("slow", "comf", "fast")


def _dir(subject: int, root=None) -> Path:
    return Path(root or EXTRACTED) / f"{subject:02d}"


def subjects(root=None):
    """Subjects that have extracted IMU data."""
    return sorted(int(p.name) for p in Path(root or EXTRACTED).glob("[0-9][0-9]")
                  if (p / "imu_extracted").exists() and int(p.name) not in NO_DATA)


def trials(subject: int, root=None):
    return sorted(p.stem.replace("data_", "") for p in (_dir(subject, root) / "imu_extracted").glob("data_*.mat"))


def participants(root=None) -> pd.DataFrame:
    return pd.read_excel(Path(root or ROOT) / "info_participants.xlsx")


def load_imu(subject: int, trial: str, root=None) -> dict:
    """{location: {'quat': (n,4) w,x,y,z, 'free_acc': (n,3)}} plus 't' (seconds, 100 Hz)."""
    m = sio.loadmat(_dir(subject, root) / "imu_extracted" / f"data_{trial}.mat",
                    squeeze_me=True, struct_as_record=False)["sensors"]
    out = {}
    for loc, sid in SENSORS.items():
        if loc == "left_foot" and subject in (1, 2):
            sid = LEFT_FOOT_ALT
        s = getattr(m, sid, None)
        if s is None:
            continue
        out[loc] = {"quat": np.asarray(s.quaternion, dtype=float),
                    "free_acc": np.asarray(s.freeAcceleration, dtype=float)}
    n = len(next(iter(out.values()))["quat"])
    out["t"] = np.arange(n) / IMU_FS
    return out


def load_plates(subject: int, trial: str, root=None) -> dict:
    """Vertical force of the five plates (absolute value, newtons) from the C3D analogs."""
    import ezc3d
    c = ezc3d.c3d(str(_dir(subject, root) / "mocap" / f"{trial}.c3d"))
    labels = c["parameters"]["ANALOG"]["LABELS"]["value"]
    an = c["data"]["analogs"][0]
    return {"fs": float(c["header"]["analogs"]["frame_rate"]),
            "fz": {p: np.abs(an[labels.index(f"Force.Fz{p}")]) for p in range(1, 6)}}


def load_openpose(subject: int, trial: str, root=None):
    """List (one entry per frame) of (n_people, 25, 3) arrays of x, y, confidence."""
    files = sorted(glob.glob(str(_dir(subject, root) / "openpose" / f"json_{trial}" / "*.json")))
    frames = []
    for f in files:
        people = json.load(open(f))["people"]
        frames.append(np.array([np.array(p["pose_keypoints_2d"]).reshape(25, 3) for p in people])
                      if people else np.zeros((0, 25, 3)))
    return frames


def load_canonical_openpose(subject: int, trial: str, root=None, conf_min: float = 0.1) -> pd.DataFrame:
    """Load tracked walker OpenPose keypoints in canonical '<joint>_<axis>' columns with 't' column."""
    from gait.pose import openpose as op
    frames = load_openpose(subject, trial, root)
    if not frames:
        return pd.DataFrame()
    walker = op.track_walker(frames, conf_min=conf_min)
    df = op.to_canonical(walker, conf_min=conf_min)
    df.insert(0, "t", np.arange(len(df)) / 100.0)  # Kuopio camera @ 100 Hz
    return df

