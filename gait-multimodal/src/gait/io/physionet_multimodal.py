"""Loader for the PhysioNet 'multimodal gait dataset' (Katmah et al., 2026).

59 young adults walking on an instrumented treadmill at 0.5, 0.75 and 1.0 m/s.
The loader exposes the modalities used in Milestones 5 and 6:

  * IMU   -- Xsens MVN Awinda, 17 sensors, 60 Hz. The MVN software exports 18
             sheets per trial; we read segment angular velocity (rad/s, in the
             segment's own frame), segment orientation (quaternions) and joint
             angles (degrees).
  * Force -- two force plates sampled at 1 kHz. Per the dataset description the
             first plate is the LEFT leg and the second the RIGHT leg; that
             assumption is checked against the IMU in
             `scripts/m6_imu_vs_forceplate.py` rather than trusted.

  * EMG   -- 12 bilateral muscle channels exported as mean absolute value
             (MAV) in volts, with timestamps in seconds.

The provider triggered the IMU and EMG and started the treadmill recording
manually. The force timebase is sample index / 1000 Hz from its own start.
Matching file IDs alone do not quantify the residual inter-device offset.

Layout (after extracting IMU.tar.gz):
    <base>/IMU_Data/IMU_S<id>_<speed>/<Sheet_Name>.csv
    <base>/FP_Data/FP_S<id>_<speed>.csv
    <base>/EMG_Data/EMG_S<id>_<speed>.csv

Ref: PhysioNet, doi:10.13026/r0ea-7161
"""
from __future__ import annotations

from pathlib import Path
import re
import numpy as np
import pandas as pd

DEFAULT_BASE = "data/external/physionet-multimodal-gait/Dataset"
IMU_FS = 60.0          # Hz, Xsens MVN Awinda
FP_FS = 1000.0         # Hz, force plates
SPEEDS = ("0.5", "0.75", "1")

# Stable channel names for the documented PhysioNet header order.
_EMG_MUSCLES = {
    "TA": "TIBIALIS ANTERIOR",
    "VL": "VASTUS LATERALIS",
    "RF": "RECTUS FEMORIS",
    "GM": "GASTROCNEMIUS MEDIAL HEAD",
    "ST": "SEMITENDINOSUS",
    "GL": "GASTROCNEMIUS LATERAL HEAD",
}
EMG_CHANNELS = tuple(f"{side}_{muscle}" for muscle in _EMG_MUSCLES
                     for side in ("right", "left"))
_EMG_HEADERS = [
    f"{side[0].upper()} {label}: EMG {index}->MAV [Volts]"
    for index, (side, label) in enumerate(
        ((side, label) for label in _EMG_MUSCLES.values() for side in ("right", "left")), 1
    )
]

# sheet file names inside each IMU_S<id>_<speed> folder
SHEET_ANGULAR_VELOCITY = "Segment_Angular_Velocity"
SHEET_QUATERNION = "Segment_Orientation_-_Quat"
SHEET_JOINT_ANGLES = "Joint_Angles_ZXY"


def _base(base=None) -> Path:
    return Path(base or DEFAULT_BASE)


def imu_dir(subject: int, speed: str, base=None) -> Path:
    return _base(base) / "IMU_Data" / f"IMU_S{subject}_{speed}"


def fp_path(subject: int, speed: str, base=None) -> Path:
    return _base(base) / "FP_Data" / f"FP_S{subject}_{speed}.csv"


def emg_path(subject: int, speed: str, base=None) -> Path:
    return _base(base) / "EMG_Data" / f"EMG_S{subject}_{speed}.csv"


def list_emg_trials(base=None) -> list[tuple[int, str]]:
    """Inventory EMG files, including those with an absent force-plate match."""
    trials = []
    for path in (_base(base) / "EMG_Data").glob("EMG_S*_*.csv"):
        match = re.fullmatch(r"EMG_S(\d+)_(0\.5|0\.75|1)", path.stem)
        if match:
            trials.append((int(match[1]), match[2]))
    return sorted(trials)


def load_emg(subject: int, speed: str, base=None) -> pd.DataFrame:
    """Load provider MAV in volts and keep the original sample times."""
    path = emg_path(subject, speed, base)
    data = pd.read_csv(path, dtype=float)
    if list(data.columns) != ["X [s]", *_EMG_HEADERS]:
        raise ValueError(f"Unexpected MAV headers in {path}")
    data.columns = ["t", *EMG_CHANNELS]
    t = data["t"].to_numpy()
    if len(t) < 2 or not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError(f"Invalid EMG timestamps in {path}")
    data.attrs.update(fs_hz=float(1 / np.median(np.diff(t))),
                      signal_type="mean_absolute_value", units="V")
    return data


def list_trials(base=None):
    """(subject, speed) pairs that have BOTH an IMU folder and a force-plate file."""
    out = []
    for p in sorted((_base(base) / "FP_Data").glob("FP_S*_*.csv")):
        m = re.match(r"FP_S(\d+)_([0-9.]+)\.csv$", p.name)
        if not m:
            continue
        subject, speed = int(m.group(1)), m.group(2)
        if (imu_dir(subject, speed, base) / f"{SHEET_ANGULAR_VELOCITY}.csv").exists():
            out.append((subject, speed))
    return sorted(out, key=lambda t: (t[0], SPEEDS.index(t[1]) if t[1] in SPEEDS else 9))


def load_imu_sheet(subject: int, speed: str, sheet: str, base=None) -> pd.DataFrame:
    """One MVN sheet as a DataFrame with a 't' column (seconds from trial start)."""
    df = pd.read_csv(imu_dir(subject, speed, base) / f"{sheet}.csv")
    df.insert(0, "t", np.arange(len(df)) / IMU_FS)
    return df


def segment_xyz(df: pd.DataFrame, segment: str) -> np.ndarray:
    """(n, 3) array for a vector-valued segment sheet, e.g. 'Left Lower Leg'."""
    return df[[f"{segment} x", f"{segment} y", f"{segment} z"]].to_numpy(dtype=float)


def segment_quat(df: pd.DataFrame, segment: str) -> np.ndarray:
    """(n, 4) quaternion array (w, x, y, z) from the orientation sheet."""
    return df[[f"{segment} q{k}" for k in range(4)]].to_numpy(dtype=float)


# Column positions of the vertical force in the 22-column force-plate layout
# (Timestamp, Sync, Aux, Fx, Fy, Fz, Mx, My, Mz, COPx, COPy) x 2 plates.
_FZ_PLATE1, _FZ_PLATE2 = 5, 16


def load_force_plates(subject: int, speed: str, base=None, *, include_clock=False) -> dict:
    """Vertical force of both plates (raw; baseline correction is the caller's job).

    Returns {'fs', 'left_fz', 'right_fz'} -- plate 1 -> left, plate 2 -> right.
    Read by column position because three files (subject 2) have no header row.
    For the clock audit, optionally include the exported timestamp and sync
    columns for both plates without interpreting them as clocks.
    """
    path = fp_path(subject, speed, base)
    with open(path, encoding="utf-8-sig") as fh:
        has_header = "Fz" in fh.readline()
    clock_columns = {"left_timestamp": 0, "left_sync": 1, "right_timestamp": 11, "right_sync": 12}
    columns = {"left_fz": _FZ_PLATE1, "right_fz": _FZ_PLATE2}
    if include_clock:
        columns.update(clock_columns)
    df = pd.read_csv(path, header=0 if has_header else None, usecols=list(columns.values()))
    return {"fs": FP_FS, **{key: df.iloc[:, i].to_numpy(dtype=float)
                           for i, key in enumerate(sorted(columns, key=columns.get))}}
