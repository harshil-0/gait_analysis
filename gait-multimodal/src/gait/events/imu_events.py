"""Heel strike / toe off from a shank-mounted IMU (plan equation 29).

The shank swings forward fastest in mid-swing, which gives the sagittal angular
velocity a tall, unmistakable peak once per stride. The events sit either side of
that peak (Aminian et al. 2002; Trojaniello et al. 2014):

    mid-swing   t_ms  = the peak                               (omega_s > threshold)
    toe off     t_TO  = the last local minimum BEFORE the peak (within a window)
    heel strike t_HS  = the first local minimum AFTER the peak (within a window)

The two search windows are separate: the trough before the peak lies further away
than the one after it, and further still in slow walking (swing lasts longer).

Angular velocity comes either straight from a gyroscope or, for datasets that
only ship orientation (Kuopio), from `preprocess.imu.angular_velocity_from_quat`.

Two practical details:
  * Which direction is "sagittal" in the sensor's own frame is NOT the same from
    subject to subject (sensor mounting, calibration pose), and the largest single
    channel is not reliably it either. The shank swings about one fixed axis, so
    `sagittal_axis` takes the dominant rotation direction of the 3-axis angular
    velocity (its first principal component) and projects onto it.
  * The SIGN of that axis is arbitrary, so it is settled by a rule: by default the
    skewness of the projected signal (the tall swing peak should point up, with a
    long shallow stance on the other side); `polarity_rule='stance'` instead tries
    both signs and keeps the one whose stance share is nearest 60%, as eq. (4).

Times are returned in seconds from the start of the recording, directly
comparable with the force-plate and camera events.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np
from scipy.signal import find_peaks

from gait.preprocess.imu import lowpass

STANCE_FRACTION_REF = 0.60
DEFAULT_THRESHOLD_DPS = 100.0     # starting value: mid-swing peak must exceed this
DEFAULT_WINDOW_BEFORE_S = 0.60    # tuned on PhysioNet subjects 1-20 (scripts/m6_tune_imu_events.py)
DEFAULT_WINDOW_AFTER_S = 0.50     # tuned on PhysioNet subjects 1-20
DEFAULT_MIN_STRIDE_S = 0.60       # peaks closer than this are one stride
DEFAULT_LOWPASS_HZ = 15.0         # starting value
RAD2DEG = 180.0 / np.pi


@dataclass
class ShankEvents:
    hs_s: np.ndarray
    to_s: np.ndarray
    mid_swing_s: np.ndarray
    polarity: int
    axis: np.ndarray                     # unit vector projected onto (or empty if 1-D input)
    stance_fraction: float = np.nan
    omega_smooth: np.ndarray = field(default_factory=lambda: np.array([]), repr=False)


def sagittal_axis(omega_xyz: np.ndarray) -> np.ndarray:
    """Unit vector of the dominant rotation direction (first principal component).

    Frame-independent: whatever the segment frame, walking rotates the shank about
    one fixed axis, and that axis carries almost all of the angular-velocity
    variance. Its sign is arbitrary (see detect_shank_events).
    """
    w = np.asarray(omega_xyz, dtype=float)
    w = w[np.all(np.isfinite(w), axis=1)]
    vals, vecs = np.linalg.eigh(np.cov(w.T))
    v = vecs[:, int(np.argmax(vals))]
    return v / np.linalg.norm(v)


def _skewness(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    sd = np.nanstd(x)
    return float(np.nanmean(((x - np.nanmean(x)) / sd) ** 3)) if sd > 0 else 0.0


def _stance_fraction(hs: np.ndarray, to: np.ndarray) -> float:
    """Mean of (TO after HS_k - HS_k) / (HS_{k+1} - HS_k)."""
    fr = []
    for k in range(len(hs) - 1):
        nxt = to[(to > hs[k]) & (to < hs[k + 1])]
        if nxt.size:
            fr.append((nxt[0] - hs[k]) / (hs[k + 1] - hs[k]))
    return float(np.mean(fr)) if fr else np.nan


def _events_for(omega_dps: np.ndarray, fs: float, thr: float, win_before: float, win_after: float,
                min_stride: float):
    """Apply eq. (29) to one sign of omega. omega already smoothed, in deg/s."""
    peaks, _ = find_peaks(omega_dps, height=thr, distance=max(1, int(round(min_stride * fs))))
    span = np.nanmax(omega_dps) - np.nanmin(omega_dps)
    minima, _ = find_peaks(-omega_dps, prominence=0.05 * span if span > 0 else None)
    hs, to, ms = [], [], []
    wb, wa = int(round(win_before * fs)), int(round(win_after * fs))
    for p in peaks:
        before = minima[(minima < p) & (minima >= p - wb)]
        after = minima[(minima > p) & (minima <= p + wa)]
        if before.size and after.size:
            to.append(before[-1])           # last local minimum before the peak
            hs.append(after[0])             # first local minimum after the peak
            ms.append(p)
    return (np.asarray(hs) / fs, np.asarray(to) / fs, np.asarray(ms) / fs)


def detect_shank_events(omega, fs: float, units: str = "rad/s", polarity: int | None = None,
                        polarity_rule: str = "skew",
                        threshold_dps: float = DEFAULT_THRESHOLD_DPS,
                        window_before_s: float = DEFAULT_WINDOW_BEFORE_S,
                        window_after_s: float = DEFAULT_WINDOW_AFTER_S,
                        min_stride_s: float = DEFAULT_MIN_STRIDE_S,
                        lowpass_hz: float = DEFAULT_LOWPASS_HZ, axis=None) -> ShankEvents:
    """Detect heel strikes and toe offs from shank angular velocity, eq. (29).

    `omega` is either a 1-D sagittal rate or an (n,3) body-frame array; for (n,3)
    the sagittal direction is found automatically (`sagittal_axis`) unless `axis`
    (a 3-vector) is given. `polarity` forces the sign; otherwise `polarity_rule`
    decides: 'skew' (default) or 'stance'.
    """
    om = np.asarray(omega, dtype=float)
    axis_vec = np.array([])
    if om.ndim == 2:
        axis_vec = sagittal_axis(om) if axis is None else np.asarray(axis, dtype=float)
        om = om @ axis_vec
    if units == "rad/s":
        om = om * RAD2DEG
    smooth = lowpass(om, fs, lowpass_hz)

    if polarity in (1, -1):
        signs = (polarity,)
    elif polarity_rule == "skew":
        signs = (1 if _skewness(smooth) >= 0 else -1,)
    else:
        signs = (1, -1)

    best = None
    for sgn in signs:
        hs, to, ms = _events_for(sgn * smooth, fs, threshold_dps, window_before_s, window_after_s, min_stride_s)
        sf = _stance_fraction(hs, to)
        score = abs(sf - STANCE_FRACTION_REF) if (np.isfinite(sf) and len(hs) >= 3) else np.inf
        if best is None or score < best[0]:
            best = (score, sgn, hs, to, ms, sf)
    _, sgn, hs, to, ms, sf = best
    return ShankEvents(hs_s=hs, to_s=to, mid_swing_s=ms, polarity=sgn, axis=axis_vec,
                       stance_fraction=sf, omega_smooth=sgn * smooth)
