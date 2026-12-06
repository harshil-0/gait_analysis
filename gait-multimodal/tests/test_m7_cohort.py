import numpy as np
import pytest

from gait.features import cohort


def test_timing_preserves_fractional_frames_and_flags_invalid_toe_off():
    dt, stance, discrepancy, valid = cohort.stride_timing(
        [10.2, 2, 0], [120.2, 102, 0], [78.4, 110, 0], [625, 650, 0], 100
    )
    assert valid.tolist() == [True, False, False]
    assert dt[0] == pytest.approx(1.1)
    assert stance[0] == 62.5
    assert discrepancy[0] == pytest.approx(0.5)
    assert np.isnan(dt[1:]).all()


def test_swing_peak_uses_the_toe_off_boundary_and_excludes_earlier_peaks():
    knee = np.interp(cohort.PHASE, [0, 20, 60, 65, 80, 100], [10, 70, 30, 40, 25, 10])
    assert cohort.swing_knee_peak(knee, 61) == pytest.approx(40)
    assert cohort.swing_knee_peak(knee, 65.05) == pytest.approx(39.95)


def test_signal_rows_refuse_mismatched_stride_counts_and_keep_partial_coverage():
    ramp = np.linspace(0, 1, 1001)
    values = np.vstack((ramp, -ramp, np.full_like(ramp, np.nan)))
    _, valid = cohort.signal_rows(values, 3, envelope=True)
    assert valid.tolist() == [True, False, False]
    cleaned, valid = cohort.signal_rows(values, 2)
    assert np.isnan(cleaned).all()
    assert not valid.any()
    assert cohort.envelope_area(values[:1]).tolist() == pytest.approx([0.5])
