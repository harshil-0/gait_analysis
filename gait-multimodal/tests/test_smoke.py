"""Smoke tests: package imports and pure-math helpers work."""
import numpy as np

from gait.features.kinematics import joint_angle
from gait.pose.depth_lift import backproject
from gait.validation.stats import bland_altman, mae_rmse


def test_joint_angle_right_angle():
    a = np.array([1, 0, 0]); b = np.array([0, 0, 0]); c = np.array([0, 1, 0])
    assert abs(joint_angle(a, b, c) - 90.0) < 1e-6


def test_backproject_center():
    intr = {"fx": 500, "fy": 500, "cx": 320, "cy": 240}
    xyz = backproject(320, 240, 2.0, intr)
    assert np.allclose(xyz, [0, 0, 2.0])


def test_validation_helpers():
    a = [1.0, 2.0, 3.0]; b = [1.0, 2.0, 3.0]
    assert mae_rmse(a, b)["mae"] == 0.0
    assert bland_altman(a, b)["mean_diff"] == 0.0
