"""Loader for the '138 able-bodied + 50 stroke survivors' gait dataset.

OUR CLINICAL ANCHOR (Scientific Data 2023). Full-body Vicon motion capture with
kinematics + kinetics + EMG, barefoot preferred-speed walking, everything
STRIDE-NORMALIZED to 1001 points (0-100% of the gait cycle at 0.1% steps).
Turns the base paper's single stroke case into a healthy-vs-stroke cohort.

Files (MATLAB v7.3 / HDF5 -> read with h5py):
  MAT_normalizedData_AbleBodiedAdults_v06-03-23.mat   (138 subjects)
  MAT_normalizedData_PostStrokeAdults_v27-02-23.mat   (50 subjects)
  + matching .xlsx summaries.

MAT structure:  f['Sub'] has, per side-segmentation x data-side combo, an
(N_subjects, 1) cell of per-subject structs, plus 'events', 'meas_char',
'sub_char'.  Able-bodied sides are L/R; stroke sides are N(on-paretic)/P(aretic).
Fields per subject struct include joint angles (HipAngles/KneeAngles/AnkleAngles
with x/y/z), kinetics (Force/Moment/Power, GroundReactionForce), EMG channels
(TA/GAS/BF/RF/VL/ST/ERS, each raw + `norm` %-normalised), and raw 3D markers
(3-letter Vicon labels).  Each signal is (n_strides, 1001).

Sampling: EMG + force plates @1000 Hz (AnalogFrameRate); mocap @100 Hz
(VideoFrameRate) -- both resampled onto the 1001-point cycle grid here.

Ref: https://www.nature.com/articles/s41597-023-02767-y
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd

DEFAULT_BASE = "data/external/stroke-gait-138-50"
ABLE_MAT = "MAT_normalizedData_AbleBodiedAdults_v06-03-23.mat"
STROKE_MAT = "MAT_normalizedData_PostStrokeAdults_v27-02-23.mat"

# EMG channels present (each also has a `<name>norm` %-normalised version)
EMG_CHANNELS = ["TA", "GAS", "BF", "RF", "VL", "ST", "ERS"]
# Sagittal joint-angle fields (each is a group with x/y/z)
ANGLE_FIELDS = ["HipAngles", "KneeAngles", "AnkleAngles", "PelvisAngles",
                "FootProgressAngles"]
NORM_POINTS = 1001   # stride-normalised length (0-100% @0.1%)


def mat_path(group: str, base: str | Path = DEFAULT_BASE) -> Path:
    """group in {'able','stroke'}."""
    return Path(base) / (ABLE_MAT if group == "able" else STROKE_MAT)


def open_file(group: str, base: str | Path = DEFAULT_BASE):
    """Open the MAT (HDF5) file lazily. Caller closes it (or use as context mgr)."""
    import h5py
    return h5py.File(mat_path(group, base), "r")


def _scalar(f, ref):
    return float(np.array(f[ref][()]).flatten()[0])


def subject_table(group: str, base: str | Path = DEFAULT_BASE) -> pd.DataFrame:
    """Per-subject demographics/clinical scores as a tidy DataFrame.

    Able-bodied fields differ slightly from stroke (stroke adds FAC/POMA/TIS/TPS,
    LesionLeft); we read whatever `sub_char` fields exist.
    """
    import h5py
    with h5py.File(mat_path(group, base), "r") as f:
        sc = f["Sub"]["sub_char"]
        n = sc.shape[0]
        rows = []
        for i in range(n):
            grp = f[sc[i, 0]]
            row = {"subject": i}
            for k in grp.keys():
                try:
                    row[k] = float(np.array(grp[k][()]).flatten()[0])
                except Exception:
                    row[k] = np.nan
            rows.append(row)
    df = pd.DataFrame(rows)
    df["group"] = group
    return df


def get_signal(f, field: str, subj_idx: int, axis: str | None = None,
               seg: str = "P", data_side: str = "P") -> np.ndarray:
    """Return an (n_strides, 1001) array for one subject/field.

    field    : e.g. 'KneeAngles', 'GAS', 'GASnorm', 'GroundReactionForce'
    axis     : 'x'|'y'|'z' for angle/force fields; None (or 'n') for EMG.
    seg      : gait-cycle segmentation side. Stroke: 'N'|'P'; Able: 'L'|'R'.
    data_side: which side's data. Stroke: 'B'|'N'|'P'; Able: 'B'|'L'|'R'.

    'seg'/'data_side' pick the Sub cell, e.g. PsideSegm_PsideData.
    """
    cell = f"{seg}sideSegm_{data_side}sideData"
    subj = f[f["Sub"][cell][subj_idx, 0]]
    node = subj[field]
    key = axis if axis in ("x", "y", "z") else "n"
    if key in node:
        return node[key][()]
    # some fields are stored directly as datasets
    return node[()]


def get_events(f, subj_idx: int) -> dict:
    """Gait events for one subject: IC (initial contact) / TO (toe off) per side."""
    ev = f[f["Sub"]["events"][subj_idx, 0]]
    return {k: ev[k][()] for k in ev.keys()}


def list_mat(base: str | Path = DEFAULT_BASE):
    return sorted(Path(base).glob("*.mat"))
