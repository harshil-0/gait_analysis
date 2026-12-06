"""Pinhole geometry and validity-aware sampling of aligned metric depth images."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


def _intrinsics(intr):
    values = np.asarray([intr[k] for k in ("fx", "fy", "cx", "cy")], dtype=float)
    if not np.isfinite(values).all() or np.any(values[:2] <= 0):
        raise ValueError("Intrinsics must be finite with positive focal lengths")
    return values


def backproject(u, v, z_m, intr: dict) -> np.ndarray:
    """Pixel coordinates and camera-axis depth in metres -> (..., 3) XYZ.

    Inputs broadcast; a scalar input returns shape (3,). Non-positive or
    non-finite depth/coordinates return NaNs, never a point behind the camera.
    """
    fx, fy, cx, cy = _intrinsics(intr)
    u, v, z = np.broadcast_arrays(*[np.asarray(x, dtype=float) for x in (u, v, z_m)])
    valid = np.isfinite(u) & np.isfinite(v) & np.isfinite(z) & (z > 0)
    out = np.stack(((u - cx) * z / fx, (v - cy) * z / fy, z), axis=-1)
    return np.where(valid[..., None], out, np.nan)


def project(points, intr: dict) -> np.ndarray:
    """Camera XYZ metres -> (..., 2) unrounded image pixels; behind is NaN."""
    fx, fy, cx, cy = _intrinsics(intr)
    p = np.asarray(points, dtype=float)
    if p.shape[-1:] != (3,):
        raise ValueError("Points must have final dimension 3")
    valid = np.isfinite(p).all(axis=-1) & (p[..., 2] > 0)
    z = np.where(valid, p[..., 2], np.nan)
    return np.stack((fx * p[..., 0] / z + cx, fy * p[..., 1] / z + cy), axis=-1)


def transform_points(points, matrix) -> np.ndarray:
    """Apply an explicit affine 4x4 transform; no assumption of orthogonality."""
    p, t = np.asarray(points, dtype=float), np.asarray(matrix, dtype=float)
    if p.shape[-1:] != (3,) or t.shape != (4, 4):
        raise ValueError("Expected (...,3) points and a 4x4 transform")
    if not np.isfinite(t).all() or not np.allclose(t[3], [0, 0, 0, 1]):
        raise ValueError("Expected a finite affine homogeneous transform")
    return p @ t[:3, :3].T + t[:3, 3]


@dataclass
class LiftResult:
    xyz: np.ndarray
    depth_m: np.ndarray
    valid: np.ndarray
    valid_samples: np.ndarray
    reason: np.ndarray


def lift_points(pixels, depth_m, intr: dict, patch: int = 3) -> LiftResult:
    """Sample an (H,W) depth image in metres at (N,2) pixel coordinates.

    patch=1 uses nearest pixel (ties round to even); larger odd patches use
    the median of positive finite samples. Reject coordinates outside the image
    before rounding; clip patches at boundaries, never clip out-of-image joints.
    No interpolation or reference-dependent outlier removal is performed.
    """
    _intrinsics(intr)
    pixels = np.asarray(pixels, dtype=float)
    depth = np.asarray(depth_m, dtype=float)
    if pixels.ndim != 2 or pixels.shape[1] != 2 or depth.ndim != 2:
        raise ValueError("Expected (N,2) pixels and a (H,W) metric depth image")
    if not isinstance(patch, (int, np.integer)) or patch < 1 or patch % 2 == 0:
        raise ValueError("patch must be a positive odd integer")
    n = len(pixels)
    samples = np.zeros(n, dtype=int)
    z = np.full(n, np.nan)
    reasons = np.full(n, "nonfinite_pixel", dtype="<U24")
    h, w = depth.shape
    finite = np.isfinite(pixels).all(axis=1)
    inside = finite & (pixels[:, 0] >= 0) & (pixels[:, 0] <= w - 1) & (pixels[:, 1] >= 0) & (pixels[:, 1] <= h - 1)
    reasons[finite & ~inside] = "out_of_image"
    r = patch // 2
    ids = np.flatnonzero(inside)
    if len(ids):
        centers = np.rint(pixels[ids]).astype(int)
        dy, dx = np.mgrid[-r:r+1, -r:r+1]
        u = centers[:, 0, None] + dx.ravel()
        v = centers[:, 1, None] + dy.ravel()
        on_image = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        # Clipped indices are only used to gather; out-of-image samples remain
        # excluded by on_image, so edge pixels are never counted repeatedly.
        values = depth[np.clip(v, 0, h-1), np.clip(u, 0, w-1)]
        keep = on_image & np.isfinite(values) & (values > 0)
        counts = keep.sum(axis=1)
        samples[ids] = counts
        ordered = np.sort(np.where(keep, values, np.inf), axis=1)
        lower = np.maximum(counts-1, 0) // 2
        upper = counts // 2
        medians = (ordered[np.arange(len(ids)), lower] + ordered[np.arange(len(ids)), upper]) / 2
        has_depth = counts > 0
        z[ids[has_depth]] = medians[has_depth]
        reasons[ids] = np.where(has_depth, "valid", "invalid_depth")
    valid = reasons == "valid"
    xyz = backproject(pixels[:, 0], pixels[:, 1], z, intr)
    return LiftResult(xyz, z, valid, samples, reasons)


def lift_landmarks(img_lms, depth, intr, patch: int = 3, *, normalized: bool = True):
    """MediaPipe adapter returning (N,3) metric landmarks, NaN when invalid.

    depth must already be metres. Landmark objects or arrays expose x/y in
    normalized image coordinates by default; set normalized=False for pixels.
    The underlying point-list API is independent of landmark count.
    """
    if hasattr(img_lms, "landmark"):
        img_lms = img_lms.landmark
    if len(img_lms) and hasattr(img_lms[0], "x"):
        pixels = np.array([[p.x, p.y] for p in img_lms], dtype=float)
    else:
        arr = np.asarray(img_lms, dtype=float)
        pixels = arr[:, :2].copy() if arr.size else np.empty((0, 2))
    if normalized:
        # MediaPipe uses image dimensions to convert normalized values to pixels.
        pixels = pixels * [depth.shape[1], depth.shape[0]]
    return lift_points(pixels, depth, intr, patch).xyz
