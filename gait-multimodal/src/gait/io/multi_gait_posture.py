"""Loader for the PhysioNet 'multi-camera & multimodal posture and gait' dataset.

OUR VISION ANCHOR (best match to the Orbbec + IMU rig). Two depth cameras @30 Hz
(a "gait" camera facing the walker, a "posture" camera) synchronized with an
Xsens MTw Awinda IMU suit whose biomechanical model gives a 23-joint skeleton
@60 Hz used as GROUND TRUTH; 14 participants, 3 speeds x 3 paths x 3 locations.

Use it to:
  - validate MediaPipe 2D/3D landmarks + our depth-lift against the skeleton GT,
  - develop and test vision<->IMU time synchronization.

Layout (as delivered by `wget -r`, flat):
  <base>/processed_data/participantXX/<dir>_<speed>/<..._cornerN|corridorN>/
        aligned_skeleton_2d_gait.csv      2D joints in gait-camera pixels
        aligned_skeleton_2d_posture.csv   2D joints in posture-camera pixels
        aligned_skeleton_3d.csv           3D joints (m) rel. to posture camera
        normalized_skeleton_3d.csv        3D joints (m), root-centred, 0deg
        synchronized_data_idx.csv         frame-index map: depth_posture/gait/xsens
  <base>/raw_data/participantXX/...       depth frames (uint16 mm) + xsens csv + c3d

Ref: Scientific Data 2022. https://physionet.org/content/multi-gait-posture/1.0.0/
"""
from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass
from io import BytesIO
import json
import re
from zipfile import ZipFile
import numpy as np
import pandas as pd
from PIL import Image

DEFAULT_BASE = "data/external/multi-gait-posture"

# Xsens 23-joint skeleton (order as in the CSV headers)
JOINTS = [
    "pelvis", "l5", "l3", "t12", "t8", "neck", "head",
    "right_shoulder", "right_upper_arm", "right_forearm", "right_hand",
    "left_shoulder", "left_upper_arm", "left_forearm", "left_hand",
    "right_upper_leg", "right_lower_leg", "right_foot", "right_toe",
    "left_upper_leg", "left_lower_leg", "left_foot", "left_toe",
]
# Lower-limb joints we care about for gait kinematics / events
GAIT_JOINTS = [
    "pelvis",
    "right_upper_leg", "right_lower_leg", "right_foot", "right_toe",
    "left_upper_leg", "left_lower_leg", "left_foot", "left_toe",
]


def processed_root(base: str | Path = DEFAULT_BASE) -> Path:
    return Path(base) / "processed_data"


def raw_root(base: str | Path = DEFAULT_BASE) -> Path:
    return Path(base) / "raw_data"


def is_present(base: str | Path = DEFAULT_BASE) -> bool:
    r = processed_root(base)
    return r.exists() and any(r.glob("participant*"))


def list_trials(base: str | Path = DEFAULT_BASE):
    """Return every leaf trial directory (the one holding the CSV files)."""
    root = processed_root(base)
    return sorted(p.parent for p in root.rglob("aligned_skeleton_3d.csv"))


def load_skeleton_3d(trial_dir: str | Path, normalized: bool = False) -> pd.DataFrame:
    """Load a trial's 3D skeleton (metres). 69 cols (23 joints x xyz) + frame index.

    normalized=True loads the root-centred / 0deg version instead.
    """
    fn = "normalized_skeleton_3d.csv" if normalized else "aligned_skeleton_3d.csv"
    return pd.read_csv(Path(trial_dir) / fn, index_col=0)


def load_skeleton_2d(trial_dir: str | Path, camera: str = "gait") -> pd.DataFrame:
    """Load a trial's 2D skeleton in pixels. camera in {'gait','posture'}."""
    if camera not in {"gait", "posture"}:
        raise ValueError("camera must be gait or posture")
    return pd.read_csv(Path(trial_dir) / f"aligned_skeleton_2d_{camera}.csv", index_col=0)


def load_sync_idx(trial_dir: str | Path) -> pd.DataFrame:
    """Frame-index alignment: columns depth_posture_idx, depth_gait_idx, xsense_idx."""
    return pd.read_csv(Path(trial_dir) / "synchronized_data_idx.csv", index_col=0)


# The dataset exporter flips the aligned Xsens X/Y signs before projecting.
# See external code/scripts/preprocess_data.py, cams_project_3d_to_2d call.
REFERENCE_TO_OPTICAL = np.diag([-1.0, -1.0, 1.0, 1.0])
DEPTH_FILENAME = re.compile(r"(?:gait|posture)_depth_registered_(\d+)_(\d+)_(\d+)\.png$")


@dataclass(frozen=True)
class DepthFrame:
    member: str
    frame_id: int
    timestamp_s: float


class RawParticipant:
    """Read calibration and individual depth PNGs directly from one ZIP.

    Sync values are filename frame identifiers, not row positions or offsets.
    No archive extraction, implicit index shifting or calibration fitting occurs.
    """

    def __init__(self, participant: str, base: str | Path = DEFAULT_BASE):
        if not re.fullmatch(r"participant\d{2}", participant):
            raise ValueError("participant must be participantXX")
        self.participant = participant
        self.path = Path(base) / "raw_data" / f"{participant}.zip"
        self.zip = ZipFile(self.path)
        self.names = self.zip.namelist()
        self._indexes = {}
        self.intrinsic_member = f"{participant}/{participant}_intrinsic_calibration.json"
        self.extrinsic_member = f"{participant}/{participant}_extrinsic_calibration.json"
        try:
            self.intrinsic_data = json.loads(self.zip.read(self.intrinsic_member))
            self.extrinsic_data = json.loads(self.zip.read(self.extrinsic_member))
            self.posture_optical_to_gait = np.asarray(self.extrinsic_data["CamGaitToPostureTransform"], dtype=float)
            # Despite its name, the exporter APPLIES this matrix to posture-frame
            # points to obtain gait optical coordinates. It is not exactly rigid.
            if self.posture_optical_to_gait.shape != (4, 4) or not np.isfinite(self.posture_optical_to_gait).all():
                raise ValueError("Invalid camera transform")
            if not np.allclose(self.posture_optical_to_gait[3], [0, 0, 0, 1]):
                raise ValueError("Invalid homogeneous camera transform")
            np.linalg.inv(self.posture_optical_to_gait)  # reject singular transforms
        except Exception:
            self.zip.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.zip.close()

    def intrinsics(self, camera: str) -> dict:
        if camera not in {"posture", "gait"}:
            raise ValueError("camera must be gait or posture")
        k = np.asarray(self.intrinsic_data[f"{camera}_camera"], dtype=float)
        if k.shape != (4, 4) or not np.isfinite(k).all() or k[0, 0] <= 0 or k[1, 1] <= 0:
            raise ValueError("Invalid intrinsic matrix")
        expected = np.array([[k[0, 0], 0, k[0, 2], 0], [0, k[1, 1], k[1, 2], 0], [0, 0, 1, 0], [0, 0, 0, 1]])
        if not np.allclose(k, expected):
            raise ValueError("Unsupported skew/distortion intrinsic model")
        return dict(fx=k[0, 0], fy=k[1, 1], cx=k[0, 2], cy=k[1, 2])

    def reference_to_camera(self, camera: str) -> np.ndarray:
        self.intrinsics(camera)  # validate camera name
        if camera == "posture":
            return REFERENCE_TO_OPTICAL.copy()
        return self.posture_optical_to_gait @ REFERENCE_TO_OPTICAL

    def frames(self, trial_dir: str | Path, camera: str) -> dict[int, DepthFrame]:
        self.intrinsics(camera)
        trial = Path(trial_dir)
        if not trial.name.startswith(self.participant + "_"):
            raise ValueError("Trial does not belong to this participant")
        prefix = f"{self.participant}/{trial.parent.name}/{trial.name}/{camera}_depth_registered/"
        if prefix not in self._indexes:
            index = {}
            for name in self.names:
                if not name.startswith(prefix) or not name.endswith(".png"):
                    continue
                match = DEPTH_FILENAME.fullmatch(Path(name).name)
                if not match:
                    raise ValueError(f"Unrecognized depth filename {name}")
                frame_id, sec, ns = map(int, match.groups())
                if frame_id in index:
                    raise ValueError(f"Duplicate depth frame ID {frame_id}")
                index[frame_id] = DepthFrame(name, frame_id, sec + ns / 1e9)
            self._indexes[prefix] = index
        return self._indexes[prefix]

    def read_depth(self, frame: DepthFrame) -> np.ndarray:
        """Decode uint16 millimetres and convert to metres exactly once."""
        with Image.open(BytesIO(self.zip.read(frame.member))) as image:
            depth = np.asarray(image)
        # Pillow versions can expose 16-bit PNGs as int32 in mode I.
        if depth.ndim != 2 or depth.dtype.kind not in "ui" or depth.min() < 0 or depth.max() > 65535:
            raise ValueError(f"Expected uint16-compatible depth image: {frame.member}")
        return depth.astype(float) / 1000.0

    def sync_start(self, trial_dir: str | Path) -> float | None:
        trial = Path(trial_dir)
        prefix = f"{self.participant}/{trial.parent.name}/{trial.name}/sync_"
        stamps = [name for name in self.names if name.startswith(prefix) and name.endswith(".stamp")]
        if len(stamps) > 1:
            raise ValueError("Multiple hardware sync stamps")
        if not stamps:
            return None
        sec, ns = Path(stamps[0]).stem.removeprefix("sync_").split("_")
        return int(sec) + int(ns) / 1e9


def aligned_trial_arrays(trial_dir):
    """Load joint arrays only when all CSV row labels/columns match exactly."""
    xyz = load_skeleton_3d(trial_dir)
    sync = load_sync_idx(trial_dir)
    if not xyz.index.equals(sync.index) or not xyz.index.is_unique:
        raise ValueError("Reference and sync row identifiers differ or repeat")
    arrays = {}
    expected3 = [f"{j}_{axis}" for j in JOINTS for axis in "xyz"]
    if xyz.columns.tolist() != expected3:
        raise ValueError("Unexpected reference joint columns/order")
    for camera in ("posture", "gait"):
        df = load_skeleton_2d(trial_dir, camera)
        if not df.index.equals(xyz.index) or df.columns.tolist() != [f"{j}_{axis}" for j in JOINTS for axis in "xy"]:
            raise ValueError("2D skeleton row/joint association mismatch")
        arrays[camera] = df.to_numpy(dtype=float).reshape(-1, len(JOINTS), 2)
    cols = ["depth_posture_idx", "depth_gait_idx", "xsense_idx"]
    values = sync[cols].to_numpy(dtype=float)
    if not np.isfinite(values).all() or not np.equal(values, np.floor(values)).all() or (values < 0).any():
        raise ValueError("Sync IDs must be nonnegative integers")
    return xyz.to_numpy(dtype=float).reshape(-1, len(JOINTS), 3), arrays, sync
