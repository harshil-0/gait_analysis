"""MediaPipe Pose (BlazePose) wrapper -> canonical skeleton DataFrame.

MediaPipe returns 33 landmarks. We emit them under the SAME '<joint>_<axis>'
naming used by `gait.io.multi_gait_posture` and `gait.io.toronto`, so the
event-detection and kinematics code from Step 1 runs on MediaPipe output with
no changes at all.

Two coordinate sets are available per frame:
  * world landmarks  -- metres, origin at the mid-hip, roughly gravity-aligned.
                        Use these for 3-D joint angles.
  * image landmarks  -- normalised [0,1] image coords (+ relative depth in z).
                        Use these for pixel-space comparison with other 2-D
                        pose estimators.

Landmark map (MediaPipe index -> our canonical joint):
    23/24 hip        -> left/right_upper_leg
    25/26 knee       -> left/right_lower_leg
    27/28 ankle      -> left/right_foot     (matches the Xsens 'foot' segment)
    29/30 heel       -> left/right_heel
    31/32 foot index -> left/right_toe
    mid(23,24)       -> pelvis
    mid(11,12)       -> t8   (trunk-top proxy, for hip flexion)
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

# MediaPipe >=0.10.30 removed the legacy `mp.solutions` API; we use Tasks.
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_full/float16/latest/pose_landmarker_full.task")
DEFAULT_MODEL = "models/pose_landmarker_full.task"


def ensure_model(path: str | Path = DEFAULT_MODEL) -> Path:
    """Download the PoseLandmarker model if it is not already on disk."""
    path = Path(path)
    if path.exists():
        return path
    import urllib.request
    path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(MODEL_URL, path)
    return path

# MediaPipe Pose landmark indices
L_SHO, R_SHO = 11, 12
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANK, R_ANK = 27, 28
L_HEEL, R_HEEL = 29, 30
L_TOE, R_TOE = 31, 32

JOINT_MAP = {
    "left_upper_leg": L_HIP,  "right_upper_leg": R_HIP,
    "left_lower_leg": L_KNEE, "right_lower_leg": R_KNEE,
    "left_foot": L_ANK,       "right_foot": R_ANK,
    "left_heel": L_HEEL,      "right_heel": R_HEEL,
    "left_toe": L_TOE,        "right_toe": R_TOE,
}
MIDPOINTS = {"pelvis": (L_HIP, R_HIP), "t8": (L_SHO, R_SHO)}


def _rows_from_landmarks(lms, n=33):
    """(33,3) array from a Tasks-API landmark list; NaN when absent."""
    if not lms:
        return np.full((n, 3), np.nan)
    return np.array([[p.x, p.y, p.z] for p in lms], dtype=float)


def _visibility(lms, n=33):
    if not lms:
        return np.full(n, np.nan)
    return np.array([getattr(p, "visibility", np.nan) for p in lms], dtype=float)


def _to_canonical(arr: np.ndarray) -> dict:
    """(33,3) -> {'<joint>_x': v, ...} in canonical naming."""
    out = {}
    for joint, idx in JOINT_MAP.items():
        for k, ax in enumerate("xyz"):
            out[f"{joint}_{ax}"] = arr[idx, k]
    for joint, (a, b) in MIDPOINTS.items():
        mid = (arr[a] + arr[b]) / 2.0
        for k, ax in enumerate("xyz"):
            out[f"{joint}_{ax}"] = mid[k]
    return out


def run_video(path, max_frames: int | None = None, stride: int = 1,
              model_complexity: int = 1, min_detection_confidence: float = 0.5,
              min_tracking_confidence: float = 0.5, world: bool = True,
              progress_every: int | None = None, model: str | None = None):
    """Run MediaPipe Pose over a video file.

    Returns (skeleton_df, meta). `skeleton_df` has canonical '<joint>_<axis>'
    columns plus 'frame', 't', and 'visibility_mean'.
    `world=True` uses metric world landmarks (best for joint angles).
    """
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    model_path = ensure_model(model or DEFAULT_MODEL)
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open video: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    options = vision.PoseLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=min_detection_confidence,
        min_pose_presence_confidence=min_detection_confidence,
        min_tracking_confidence=min_tracking_confidence,
        output_segmentation_masks=False,
    )

    records, frames, vis_means = [], [], []
    detected = 0
    with vision.PoseLandmarker.create_from_options(options) as landmarker:
        i = 0
        while True:
            ok, frame_bgr = cap.read()
            if not ok:
                break
            if max_frames is not None and len(records) >= max_frames:
                break
            if i % stride == 0:
                rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                res = landmarker.detect_for_video(image, int(round(i * 1000.0 / fps)))
                wl = res.pose_world_landmarks[0] if res.pose_world_landmarks else None
                il = res.pose_landmarks[0] if res.pose_landmarks else None
                lms = wl if world else il
                if lms:
                    detected += 1
                records.append(_to_canonical(_rows_from_landmarks(lms)))
                frames.append(i)
                vis_means.append(float(np.nanmean(_visibility(il))) if il else np.nan)
                if progress_every and len(records) % progress_every == 0:
                    print(f"    {len(records)} frames...", flush=True)
            i += 1
    cap.release()

    df = pd.DataFrame(records)
    df.insert(0, "frame", frames)
    df.insert(1, "t", np.asarray(frames, dtype=float) / fps)
    df["visibility_mean"] = vis_means
    meta = {"fps": float(fps), "total_frames": total, "processed": len(df),
            "detected": detected,
            "detection_rate": detected / len(df) if len(df) else 0.0,
            "effective_fps": float(fps) / stride}
    return df, meta
