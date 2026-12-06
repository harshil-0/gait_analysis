"""Step-1 gait engine tests on a synthetic walker (no dataset dependency)."""
import numpy as np
import pandas as pd
import pytest

from gait.pose.frames import detect_axes
from gait.events import vision_events as ve
from gait.features import spatiotemporal as st
from gait.features import kinematics as kin

FPS = 100.0
STRIDE_S = 1.0
AMPL = 0.35          # foot fore-aft half-excursion (m)


def synthetic_skeleton(seconds=10.0, fps=FPS, stride_s=STRIDE_S, ampl=AMPL):
    """Z-up walker: feet swing sinusoidally in +x, antiphase between sides."""
    t = np.arange(0, seconds, 1.0 / fps)
    w = 2 * np.pi / stride_s
    d = {"t": t}

    def put(name, x, y, z):
        d[f"{name}_x"], d[f"{name}_y"], d[f"{name}_z"] = x, y, z

    zero = np.zeros_like(t)
    put("pelvis", zero, zero, np.full_like(t, 0.95))
    for side, phase, lat in (("left", 0.0, 0.10), ("right", np.pi, -0.10)):
        fx = ampl * np.sin(w * t + phase)
        fz = 0.05 + 0.06 * np.clip(np.sin(w * t + phase + np.pi / 2), 0, None)
        put(f"{side}_foot", fx, np.full_like(t, lat), fz)
        put(f"{side}_toe", fx + 0.15, np.full_like(t, lat), fz)
        put(f"{side}_lower_leg", fx * 0.5, np.full_like(t, lat), np.full_like(t, 0.50))
        put(f"{side}_upper_leg", zero, np.full_like(t, lat), np.full_like(t, 0.90))
    put("t8", zero, zero, np.full_like(t, 1.40))
    return pd.DataFrame(d)


@pytest.fixture(scope="module")
def skel():
    return synthetic_skeleton()


def test_axis_detection(skel):
    ax = detect_axes(skel)
    assert ax["vertical"] == "z"          # pelvis 0.95 vs foot ~0.05
    assert ax["forward"] == "x"           # feet swing in x
    assert ax["lateral"] == "y"


def test_event_count_matches_stride_period(skel):
    ev = ve.detect(skel, fps=FPS)
    for side in ("left", "right"):
        # 10 s at 1 s/stride -> ~10 heel strikes (allow edge effects)
        assert 8 <= len(ev[side].hs) <= 11


def test_events_alternate_and_are_ordered(skel):
    ev = ve.detect(skel, fps=FPS)
    for side in ("left", "right"):
        hs = np.asarray(ev[side].hs)
        assert np.all(np.diff(hs) > 0)


def test_stride_time_recovered(skel):
    ev = ve.detect(skel, fps=FPS)
    p = st.compute(skel, ev, fps=FPS)
    assert p["stride_time_s"] == pytest.approx(STRIDE_S, abs=0.1)


def test_step_length_is_positive_and_sane(skel):
    ev = ve.detect(skel, fps=FPS)
    p = st.compute(skel, ev, fps=FPS)
    assert p["stride_length_m"] > 0
    # feet are antiphase with +-AMPL, so their separation peaks near 2*AMPL
    assert p["stride_length_m"] < 4 * AMPL + 0.5


def test_normalize_cycles_shape():
    sig = np.sin(np.linspace(0, 8 * np.pi, 400))
    hs = np.array([0, 100, 200, 300])
    cyc = kin.normalize_cycles(sig, hs, points=101)
    assert cyc.shape == (3, 101)


def test_joint_angle_right_angle():
    a, b, c = np.array([1, 0, 0]), np.zeros(3), np.array([0, 1, 0])
    assert kin.joint_angle(a, b, c) == pytest.approx(90.0)


def test_angle_between_parallel_and_opposite():
    assert kin.angle_between([1, 0, 0], [2, 0, 0]) == pytest.approx(0.0, abs=1e-6)
    assert kin.angle_between([1, 0, 0], [-1, 0, 0]) == pytest.approx(180.0, abs=1e-6)


def test_symmetry_is_near_zero_for_symmetric_gait(skel):
    ev = ve.detect(skel, fps=FPS)
    p = st.compute(skel, ev, fps=FPS)
    assert p["stride_time_symmetry_pct"] < 15.0
