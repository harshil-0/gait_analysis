"""Milestone-6 tests: camera-side events, lag finding and OpenPose walker tracking.

Synthetic signals with a known answer; no dataset required.
"""
import numpy as np
import pytest

from gait.events import camera_events as ce
from gait.pose import openpose as op
from gait.validation import event_scoring as es


# ----------------------------------------------------------------- ankle lowest-point events
def ankle_signal(fs=30.0, seconds=20, stride_s=1.1, drift_per_s=0.0, noise=0.0, seed=0):
    t = np.arange(0, seconds, 1 / fs)
    h = 0.08 * (1 - np.cos(2 * np.pi * t / stride_s)) / 2          # 0 at the lowest point, once per stride
    h = h + drift_per_s * t + noise * np.random.default_rng(seed).standard_normal(len(t))
    lows = np.arange(0, seconds, stride_s)
    return t, h, lows[lows > 0.3]


def test_lowest_point_events_find_every_stride():
    t, h, lows = ankle_signal()
    ev = ce.lowest_point_events(t, h)
    s = es.score_events(ev, lows, tolerance_s=0.05)
    assert s.f1 > 0.9 and abs(s.bias_ms) < 40


def test_events_survive_a_steady_drift_like_a_walker_approaching_the_camera():
    t, h, lows = ankle_signal(drift_per_s=0.05, noise=0.002)      # drift dwarfs the ripple
    ev = ce.lowest_point_events(t, h)
    assert es.score_events(ev, lows, tolerance_s=0.06).recall > 0.85


def test_events_ignore_missing_samples():
    t, h, lows = ankle_signal(noise=0.001)
    h = h.copy()
    h[100:130] = np.nan                                            # one second of lost detections
    ev = ce.lowest_point_events(t, h)
    assert len(ev) >= len(lows) - 3


def test_ankle_height_infers_the_direction_of_the_vertical_axis():
    pelvis = np.zeros(100)
    foot_down = np.full(100, 0.8)                                  # y points down: foot is "below" at +0.8
    assert np.all(ce.ankle_height(foot_down, pelvis) < 0)          # heights come out as 'below the pelvis'
    foot_up = np.full(100, -0.8)                                   # z points up
    assert np.all(ce.ankle_height(foot_up, pelvis) < 0)


# ----------------------------------------------------------------- lag finding
def test_estimate_lag_events_recovers_a_multi_second_offset():
    rng = np.random.default_rng(3)
    steps = np.cumsum(0.55 + 0.04 * rng.standard_normal(80))       # irregular enough to have a unique match
    ref = steps
    det = steps - 7.3 + 0.02 * rng.standard_normal(len(steps))     # camera started 7.3 s "earlier"
    det = det[det > 0]
    lag, hits = es.estimate_lag_events(det, ref, search_s=15.0)
    assert lag == pytest.approx(7.3, abs=0.05)
    assert hits > 0.7 * len(det)


def test_estimate_lag_events_prefers_the_smallest_lag_on_a_tie():
    ref = np.arange(1.0, 40.0, 1.0)                                # perfectly periodic: every whole-stride lag ties
    det = ref + 0.0
    lag, _ = es.estimate_lag_events(det, ref, search_s=5.0)
    assert abs(lag) < 0.05


def test_match_events_is_one_to_one():
    det = np.array([1.00, 1.02, 3.0])
    ref = np.array([1.01, 3.0])
    pairs = es.match_events(det, ref, max_match_s=0.2)
    assert len({j for _, j in pairs}) == len(pairs) == 2


# ----------------------------------------------------------------- OpenPose walker tracking
def person(cx, cy=300.0, conf=0.9):
    kp = np.zeros((25, 3))
    kp[:, 0] = cx + np.linspace(-20, 20, 25)
    kp[:, 1] = cy + np.linspace(-80, 80, 25)
    kp[:, 2] = conf
    return kp


def test_track_walker_picks_the_one_that_crosses_the_image():
    n = 60
    frames = []
    for f in range(n):
        walker = person(900 - 8 * f)                               # moves 480 px across the frame
        bystander_a = person(300.0)                                # stands still
        bystander_b = person(1000.0)
        order = [bystander_a, walker, bystander_b] if f % 2 else [walker, bystander_b, bystander_a]
        frames.append(np.stack(order))                             # detection order changes frame to frame
    kp = op.track_walker(frames)
    cx = np.nanmean(kp[:, :, 0], axis=1)
    assert np.isfinite(cx).all()
    assert cx[0] > cx[-1] + 300                                    # it followed the walker, not a bystander


def test_track_walker_marks_frames_with_no_detection_as_missing():
    frames = [np.stack([person(900 - 8 * f)]) for f in range(20)]
    frames[7] = np.zeros((0, 25, 3))                               # nobody detected in this frame
    kp = op.track_walker(frames)
    assert np.isnan(kp[7]).all() and np.isfinite(kp[6]).all()


def test_to_canonical_masks_low_confidence_keypoints():
    kp = np.zeros((3, 25, 3))
    kp[:, :, 0], kp[:, :, 1], kp[:, :, 2] = 100.0, 200.0, 0.9
    kp[1, op.R_ANKLE, 2] = 0.05                                    # one unreliable ankle
    df = op.to_canonical(kp)
    assert np.isnan(df.loc[1, "right_foot_x"]) and df.loc[0, "right_foot_x"] == 100.0
    assert {"pelvis_x", "left_foot_y", "right_upper_leg_x"} <= set(df.columns)
