"""Tests for Milestone 3: Sagittal camera check + 4-estimator pose benchmark."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from gait.pose.frames import detect_axes
from gait.features import kinematics as kin
from gait.validation.stats import icc, bland_altman


def test_detect_axes_2d():
    """Verify that detect_axes handles 2D skeletons (only x and y)."""
    n = 100
    df = pd.DataFrame({
        "pelvis_x": np.linspace(10, 20, n),
        "pelvis_y": np.full(n, 100.0),
        "left_foot_x": np.linspace(5, 25, n),
        "left_foot_y": np.full(n, 20.0),
        "right_foot_x": np.linspace(8, 22, n),
        "right_foot_y": np.full(n, 20.0),
    })
    ax = detect_axes(df)
    assert ax["vertical"] == "y"
    assert ax["forward"] == "x"
    assert ax["lateral"] is None


def test_icc_two_raters():
    """Verify ICC(2,1) against known identity and shifted series."""
    # Perfect agreement
    a = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    b = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert pytest.approx(icc(a, b), abs=1e-4) == 1.0

    # No agreement (constant or random)
    rng = np.random.RandomState(42)
    x = rng.randn(50)
    y = rng.randn(50)
    assert icc(x, y) < 0.2


def test_kinematics_2d_points():
    """Verify that compute_angles works on 2D coordinates without z."""
    df = pd.DataFrame({
        "pelvis_x": [0.0], "pelvis_y": [1.0],
        "t8_x": [0.0], "t8_y": [1.5],
        "left_upper_leg_x": [0.0], "left_upper_leg_y": [1.0],
        "left_lower_leg_x": [0.0], "left_lower_leg_y": [0.5],
        "left_foot_x": [0.0], "left_foot_y": [0.0],
        "left_toe_x": [0.2], "left_toe_y": [0.0],
        "right_upper_leg_x": [0.0], "right_upper_leg_y": [1.0],
        "right_lower_leg_x": [0.0], "right_lower_leg_y": [0.5],
        "right_foot_x": [0.0], "right_foot_y": [0.0],
        "right_toe_x": [0.2], "right_toe_y": [0.0],
    })
    ang = kin.compute_angles(df)
    assert "left_knee_flex" in ang.columns
    assert pytest.approx(ang["left_knee_flex"].iloc[0], abs=1e-2) == 0.0  # straight leg
