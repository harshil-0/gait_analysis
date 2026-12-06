"""IMU preprocessing for the camera + IMU path (plan equations 25-28).

What lives here, in the order the data flows:

  lowpass                      zero-phase Butterworth smoothing (no timing shift)
  angular_velocity_from_quat   rotation speed derived from orientation -- needed
                               for datasets with NO gyroscope channel (Kuopio)
  madgwick_imu                 orientation from raw accelerometer + gyroscope,
                               eqs (25)-(26); for raw-signal data such as HuGaDB
  segment_inclination          tilt of a limb segment from vertical in the walking
                               plane, eq. (27)
  knee_flexion_from_inclinations   knee angle as shank tilt minus thigh tilt, eq. (28)

Quaternions are stored (w, x, y, z) as in the Xsens exports. All angles returned
are in degrees, all angular rates in rad/s unless a name says otherwise.

Refs: Madgwick et al. 2011 (orientation filter); Sabatini 2011 (inertial
orientation estimation); Winter 2009 (segment angles and joint angles).
"""
from __future__ import annotations

import numpy as np
from scipy.signal import butter, filtfilt


# --------------------------------------------------------------------------- filtering
def lowpass(x, fs: float, fc: float = 15.0, order: int = 2) -> np.ndarray:
    """Zero-phase Butterworth low-pass along axis 0 (forward then backward).

    Forward-backward filtering cancels the phase lag, so event times are not
    shifted by the filter -- essential when timing is the thing being measured.
    """
    x = np.asarray(x, dtype=float)
    fc = min(fc, 0.45 * fs)                      # stay safely below Nyquist
    b, a = butter(order, fc, btype="low", fs=fs)
    if x.shape[0] <= 3 * max(len(a), len(b)):    # too short for filtfilt's padding
        return x.copy()
    return filtfilt(b, a, x, axis=0)


# --------------------------------------------------------------------------- quaternions
def quat_conj(q: np.ndarray) -> np.ndarray:
    q = np.asarray(q, dtype=float)
    return q * np.array([1.0, -1.0, -1.0, -1.0])


def quat_mul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Hamilton product of (…,4) quaternion arrays."""
    aw, ax, ay, az = np.moveaxis(np.asarray(a, dtype=float), -1, 0)
    bw, bx, by, bz = np.moveaxis(np.asarray(b, dtype=float), -1, 0)
    return np.stack([aw * bw - ax * bx - ay * by - az * bz,
                     aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw], axis=-1)


def quat_normalize(q: np.ndarray) -> np.ndarray:
    q = np.asarray(q, dtype=float)
    n = np.linalg.norm(q, axis=-1, keepdims=True)
    return q / np.where(n == 0, 1.0, n)


def quat_to_matrix(q: np.ndarray) -> np.ndarray:
    """(n,4) unit quaternions -> (n,3,3) rotation matrices (segment -> world)."""
    w, x, y, z = np.moveaxis(quat_normalize(q), -1, 0)
    return np.stack([
        np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
        np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
        np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def angular_velocity_from_quat(q: np.ndarray, fs: float) -> np.ndarray:
    """Angular velocity in the segment's own frame, derived from orientation.

    Consecutive orientations differ by a small rotation
        dq = q_t* (x) q_{t+1},    omega ~= 2 * vec(dq) * fs        (rad/s)
    which is exact for a constant rate and accurate at 100 Hz for walking. Used
    where a dataset ships orientation but no gyroscope channel. Quaternion sign
    flips (q and -q are the same rotation) are removed first. Returns (n,3).
    """
    q = quat_normalize(q)
    flip = np.sum(q[1:] * q[:-1], axis=1) < 0               # sign jump between samples
    sign = np.where(np.concatenate([[False], flip]).cumsum() % 2 == 1, -1.0, 1.0)
    q = q * sign[:, None]
    dq = quat_mul(quat_conj(q[:-1]), q[1:])
    w = 2.0 * dq[:, 1:] * fs
    w = np.vstack([w, w[-1:]])                              # keep length n
    # centre the finite difference on the sample rather than the interval after it
    return 0.5 * (w + np.vstack([w[:1], w[:-1]]))


# --------------------------------------------------------------------------- Madgwick
def madgwick_imu(acc: np.ndarray, gyr: np.ndarray, fs: float, beta: float = 0.1,
                 q0: np.ndarray | None = None) -> np.ndarray:
    """Orientation (w,x,y,z) from accelerometer + gyroscope -- eqs (25)-(26).

    Gradient-descent filter of Madgwick et al. (IMU variant, no magnetometer).
    Each step integrates the gyroscope rate (25) and subtracts a correction of
    size `beta` that pulls the estimated 'up' towards the measured gravity
    direction (26). `acc` in any unit (only its direction is used), `gyr` in
    rad/s. The heading about the vertical is unobservable without a
    magnetometer and will drift slowly; tilt, which is what gait needs, does not.
    """
    acc = np.asarray(acc, dtype=float)
    gyr = np.asarray(gyr, dtype=float)
    n = len(acc)
    q = np.array([1.0, 0.0, 0.0, 0.0]) if q0 is None else quat_normalize(np.asarray(q0, float))
    out = np.empty((n, 4))
    dt = 1.0 / fs
    for i in range(n):
        gx, gy, gz = gyr[i]
        qw, qx, qy, qz = q
        # rate of change from the gyroscope, eq. (25)
        qdot = 0.5 * quat_mul(q, np.array([0.0, gx, gy, gz]))
        a = acc[i]
        na = np.linalg.norm(a)
        if na > 0:
            ax, ay, az = a / na
            # objective f = q* (x) d (x) q - s  with d = (0,0,1): gravity predicted by q minus measured
            f = np.array([2 * (qx * qz - qw * qy) - ax,
                          2 * (qw * qx + qy * qz) - ay,
                          2 * (0.5 - qx * qx - qy * qy) - az])
            J = np.array([[-2 * qy, 2 * qz, -2 * qw, 2 * qx],
                          [2 * qx, 2 * qw, 2 * qz, 2 * qy],
                          [0.0, -4 * qx, -4 * qy, 0.0]])
            grad = J.T @ f
            ng = np.linalg.norm(grad)
            if ng > 0:
                qdot = qdot - beta * grad / ng              # eq. (26)
        q = quat_normalize(q + qdot * dt)
        out[i] = q
    return out


# --------------------------------------------------------------------------- segment angles
def horizontal_walking_axis(v: np.ndarray) -> np.ndarray:
    """Fore-aft direction in the horizontal plane, from a segment's swing.

    A leg segment swings back and forth along the walking direction, so the
    horizontal part of its long axis varies mostly along that line. The first
    principal direction of those horizontal components is the fore-aft axis.
    Its SIGN is ambiguous here and is settled later by the stance-fraction test
    (the same trick as eq. 4). `v` is (n,3) with the world 'up' axis last (z).
    """
    h = v[:, :2] - np.nanmean(v[:, :2], axis=0)
    h = h[np.all(np.isfinite(h), axis=1)]
    _, _, vt = np.linalg.svd(h, full_matrices=False)
    return np.array([vt[0, 0], vt[0, 1], 0.0])


def shared_forward_axis(quats, long_axis=(0.0, 0.0, -1.0)) -> np.ndarray:
    """ONE fore-aft direction for several segments of the same leg.

    A joint angle is a difference of two segment tilts (eq. 28), so both must be
    measured in the same vertical plane. Estimating the direction separately per
    segment lets each pick a slightly different plane, and the difference then
    picks up out-of-plane motion. Pooling the long-axis vectors of all segments
    before taking the principal horizontal direction removes that inconsistency.
    """
    v = np.vstack([quat_to_matrix(q) @ np.asarray(long_axis, dtype=float) for q in quats])
    return horizontal_walking_axis(v)


def segment_inclination(q: np.ndarray, long_axis=(0.0, 0.0, -1.0),
                        forward: np.ndarray | None = None) -> np.ndarray:
    """Tilt of a limb segment from vertical in the walking plane, eq. (27), degrees.

    v = R(q) e_long is the segment's long axis in the world frame; the tilt is
    atan2(v . f, v . up) with f the fore-aft direction and up = +z. `long_axis`
    is the segment's long axis in its own frame, pointing DOWN the limb; the
    default (0,0,-1) suits Xsens segment frames where z points up the limb.
    Zero means the segment hangs vertically.
    """
    R = quat_to_matrix(q)
    v = R @ np.asarray(long_axis, dtype=float)
    f = horizontal_walking_axis(v) if forward is None else np.asarray(forward, dtype=float)
    f = f / np.linalg.norm(f)
    up = np.array([0.0, 0.0, 1.0])
    # long axis points down, so measure from straight down: atan2(fore-aft, -vertical)
    return np.degrees(np.arctan2(v @ f, -(v @ up)))


def knee_flexion_from_inclinations(theta_shank: np.ndarray, theta_thigh: np.ndarray) -> np.ndarray:
    """Knee flexion = shank tilt minus thigh tilt, eq. (28), degrees.

    The overall sign depends on which way the fore-aft axis was oriented, so it
    is set here by the one thing we know about the answer: during walking the
    knee flexes (large positive swing peak) far more than it hyper-extends.
    """
    d = np.asarray(theta_shank, dtype=float) - np.asarray(theta_thigh, dtype=float)
    hi, lo = np.nanpercentile(d, 98), np.nanpercentile(d, 2)
    return d if abs(hi) >= abs(lo) else -d
