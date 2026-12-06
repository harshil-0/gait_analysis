"""Milestone-6 tests: IMU preprocessing, IMU/force-plate events and event scoring.

Everything uses synthetic signals with a KNOWN answer, so correctness does not
depend on any dataset being on disk.
"""
import numpy as np
import pytest

from gait.preprocess import imu
from gait.events import imu_events as ie
from gait.events import force_plate_events as fpe
from gait.validation import event_scoring as es

FS = 100.0


# ----------------------------------------------------------------- helpers
def axis_angle_quat(axis, angle):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    angle = np.atleast_1d(angle)
    return np.column_stack([np.cos(angle / 2)] + [np.sin(angle / 2) * a for a in axis])


def shank_omega(n_strides=12, stride_s=1.2, fs=FS, noise=0.0, seed=0):
    """Gait-like sagittal shank angular velocity (deg/s) with known event times.

    Per stride: shallow trough before the swing (toe off), tall mid-swing peak,
    deeper trough after it (heel strike). Returns (omega, to_times, hs_times).
    """
    rng = np.random.default_rng(seed)
    t = np.arange(0, n_strides * stride_s + 1.0, 1 / fs)
    w = np.zeros_like(t)
    to, hs = [], []
    for k in range(n_strides):
        t0 = 0.8 + k * stride_s
        w += 320 * np.exp(-((t - t0) ** 2) / (2 * 0.07 ** 2))              # mid-swing peak
        w -= 70 * np.exp(-((t - (t0 - 0.32)) ** 2) / (2 * 0.06 ** 2))      # trough -> toe off
        w -= 130 * np.exp(-((t - (t0 + 0.16)) ** 2) / (2 * 0.05 ** 2))     # trough -> heel strike
        to.append(t0 - 0.32)
        hs.append(t0 + 0.16)
    w += noise * rng.standard_normal(len(t))
    return w, np.array(to), np.array(hs)


# ----------------------------------------------------------------- filtering
def test_lowpass_adds_no_time_lag():
    t = np.arange(0, 4, 1 / FS)
    x = np.sin(2 * np.pi * 1.0 * t)
    y = imu.lowpass(x, FS, fc=10.0)
    lag = np.argmax(np.correlate(y, x, "full")) - (len(x) - 1)
    assert lag == 0


def test_lowpass_removes_high_frequency():
    t = np.arange(0, 4, 1 / FS)
    x = np.sin(2 * np.pi * 1.0 * t) + np.sin(2 * np.pi * 40.0 * t)
    y = imu.lowpass(x, FS, fc=10.0)
    assert np.std(y - np.sin(2 * np.pi * 1.0 * t)) < 0.1


# ----------------------------------------------------------------- quaternions
def test_quat_to_matrix_identity_and_90deg():
    R = imu.quat_to_matrix(axis_angle_quat([0, 0, 1], [0.0, np.pi / 2]))
    assert np.allclose(R[0], np.eye(3), atol=1e-12)
    assert np.allclose(R[1] @ [1, 0, 0], [0, 1, 0], atol=1e-12)


def test_angular_velocity_from_quat_recovers_constant_rate():
    t = np.arange(0, 2, 1 / FS)
    q = axis_angle_quat([0, 1, 0], 2.0 * t)                  # 2 rad/s about y
    w = imu.angular_velocity_from_quat(q, FS)
    assert np.allclose(w[5:-5].mean(axis=0), [0, 2.0, 0], atol=0.02)


def test_angular_velocity_ignores_quaternion_sign_flips():
    t = np.arange(0, 2, 1 / FS)
    q = axis_angle_quat([0, 1, 0], 2.0 * t)
    q[50:] *= -1                                              # same rotations, flipped sign
    w = imu.angular_velocity_from_quat(q, FS)
    assert np.allclose(w[5:-5].mean(axis=0), [0, 2.0, 0], atol=0.05)


# ----------------------------------------------------------------- Madgwick
def test_madgwick_recovers_static_tilt_from_gravity():
    tilt = np.radians(25)
    q_true = axis_angle_quat([1, 0, 0], tilt)[0]
    R = imu.quat_to_matrix(q_true[None])[0]
    acc = np.tile(R.T @ [0, 0, 9.81], (600, 1))               # gravity as the sensor sees it
    q = imu.madgwick_imu(acc, np.zeros((600, 3)), FS, beta=0.5)[-1]
    g_est = imu.quat_to_matrix(q[None])[0].T @ [0, 0, 1]
    assert np.degrees(np.arccos(np.clip(g_est @ (acc[0] / 9.81), -1, 1))) < 1.0


def test_madgwick_with_zero_gain_integrates_the_gyroscope():
    n = 200
    gyr = np.tile([0.0, 1.5, 0.0], (n, 1))                    # 1.5 rad/s about y
    q = imu.madgwick_imu(np.zeros((n, 3)), gyr, FS, beta=0.0)[-1]
    expected = axis_angle_quat([0, 1, 0], 1.5 * n / FS)[0]
    assert abs(abs(q @ expected) - 1.0) < 1e-3                # same rotation up to sign


# ----------------------------------------------------------------- segment tilt / knee
def test_inclination_and_knee_angle_from_planar_swing():
    t = np.arange(0, 6, 1 / FS)
    thigh_deg = 20 * np.sin(2 * np.pi * 0.9 * t)
    shank_deg = thigh_deg - 35 * np.clip(np.sin(2 * np.pi * 0.9 * t + 1.0), 0, None)   # flexes
    q_thigh = axis_angle_quat([0, 1, 0], np.radians(thigh_deg))
    q_shank = axis_angle_quat([0, 1, 0], np.radians(shank_deg))
    f = imu.shared_forward_axis([q_thigh, q_shank])
    th = imu.segment_inclination(q_thigh, forward=f)
    ts = imu.segment_inclination(q_shank, forward=f)
    sign = 1.0 if np.corrcoef(th, thigh_deg)[0, 1] > 0 else -1.0
    assert np.allclose(sign * th, thigh_deg, atol=0.5)
    knee = imu.knee_flexion_from_inclinations(ts, th)
    assert np.allclose(knee, 35 * np.clip(np.sin(2 * np.pi * 0.9 * t + 1.0), 0, None), atol=0.5)


# ----------------------------------------------------------------- IMU events
@pytest.mark.parametrize("flip", [1, -1])
def test_shank_events_recovered_in_arbitrary_sensor_frame(flip):
    w, to_true, hs_true = shank_omega(noise=3.0)
    # put the sagittal rotation on an arbitrary axis of a 3-axis sensor, with arbitrary sign
    axis = np.array([0.3, 0.8, -0.5]); axis /= np.linalg.norm(axis)
    omega3 = np.deg2rad(flip * np.outer(w, axis)) + 0.02 * np.random.default_rng(1).standard_normal((len(w), 3))
    e = ie.detect_shank_events(omega3, FS, units="rad/s")
    assert len(e.hs_s) >= 10
    for found, truth in ((e.hs_s, hs_true), (e.to_s, to_true)):
        s = es.score_events(found, truth, tolerance_s=0.04)
        assert s.f1 > 0.9
        assert abs(s.bias_ms) < 25


def test_sagittal_axis_finds_the_dominant_direction():
    w, _, _ = shank_omega()
    axis = np.array([0.0, 0.6, 0.8])
    om = np.outer(w, axis) + 0.5 * np.random.default_rng(2).standard_normal((len(w), 3))
    v = ie.sagittal_axis(om)
    assert abs(v @ axis) > 0.99


def test_no_events_below_threshold():
    w, _, _ = shank_omega()
    e = ie.detect_shank_events(0.2 * w, FS, units="deg/s")      # 20% amplitude: peaks ~64 deg/s < 100
    assert len(e.hs_s) == 0


# ----------------------------------------------------------------- force-plate events
def test_force_plate_events_survive_an_unloaded_baseline_offset():
    fs = 1000.0
    t = np.arange(0, 10, 1 / fs)
    fz = np.full_like(t, -35.0)                               # plate rests at -35 N
    for t0 in (1.0, 2.2, 3.4, 4.6):
        fz[(t >= t0) & (t < t0 + 0.7)] += 600.0               # 0.7 s stances
    fz += np.random.default_rng(0).normal(0, 1.0, len(t))
    c = fpe.contact_events(fz, fs)
    assert np.allclose(c.hs_s, [1.0, 2.2, 3.4, 4.6], atol=0.003)
    assert np.allclose(c.to_s, [1.7, 2.9, 4.1, 5.3], atol=0.003)
    assert c.baseline_n == pytest.approx(-35.0, abs=2.0)


def test_force_plate_ignores_a_brief_touch():
    fs = 1000.0
    fz = np.zeros(5000)
    fz[1000:1050] = 500.0                                     # 50 ms graze < 200 ms minimum
    fz[2000:2800] = 500.0                                     # real stance
    c = fpe.contact_events(fz, fs)
    assert len(c.hs_s) == 1 and c.hs_s[0] == pytest.approx(2.0, abs=0.003)


# ----------------------------------------------------------------- scoring
def test_score_events_bias_spread_and_counts():
    ref = np.arange(1.0, 11.0, 1.0)
    det = ref + 0.030                                         # consistently 30 ms late
    s = es.score_events(det, ref, tolerance_s=0.05)
    assert s.bias_ms == pytest.approx(30.0, abs=1e-6)
    assert s.mae_ms == pytest.approx(30.0, abs=1e-6)
    assert (s.tp, s.fp, s.fn) == (10, 0, 0) and s.f1 == pytest.approx(1.0)


def test_score_events_counts_misses_and_extras():
    ref = np.array([1.0, 2.0, 3.0, 4.0])
    det = np.array([1.01, 2.01, 3.01, 9.0])                   # misses the 4th, adds a spurious one
    s = es.score_events(det, ref, tolerance_s=0.05)
    assert (s.tp, s.fp, s.fn) == (3, 1, 1)
    assert s.precision == pytest.approx(0.75) and s.recall == pytest.approx(0.75)


def test_tolerance_decides_true_positive_but_error_still_counts():
    ref = np.array([1.0, 2.0, 3.0])
    det = ref + 0.08                                          # 80 ms late
    tight = es.score_events(det, ref, tolerance_s=0.05)
    loose = es.score_events(det, ref, tolerance_s=0.10)
    assert tight.tp == 0 and loose.tp == 3
    assert tight.bias_ms == pytest.approx(80.0, abs=1e-6)     # still measured, not discarded


def test_estimate_offset_returns_the_phase_not_a_whole_stride():
    ref = np.arange(1.0, 30.0, 1.1)
    det = ref - 0.04 - 1.1 * 2                                # 40 ms early AND two strides shifted
    det = det[det > 0]
    lag, n = es.estimate_offset([(det, ref)])
    assert lag == pytest.approx(0.04, abs=0.003)
    assert n > 10


def test_estimate_offset_pools_both_legs():
    ref_l = np.arange(1.0, 30.0, 1.2); ref_r = ref_l + 0.6
    lag, _ = es.estimate_offset([(ref_l - 0.05, ref_l), (ref_r - 0.05, ref_r)])
    assert lag == pytest.approx(0.05, abs=0.003)
