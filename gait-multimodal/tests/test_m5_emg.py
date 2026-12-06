import numpy as np
import pandas as pd
import pytest

from gait.events.force_plate_events import ContactEvents
from gait.features import emg_features as ef
from gait.io import physionet_multimodal as pm
from gait.preprocess.semg import prepare_mav


def test_emg_loader_keeps_provider_time_and_mav_metadata(tmp_path):
    path = pm.emg_path(1, "0.75", tmp_path)
    path.parent.mkdir()
    pd.DataFrame([[0.06, *range(12)], [0.12, *range(1, 13)]],
                 columns=["X [s]", *pm._EMG_HEADERS]).to_csv(path, index=False)
    data = pm.load_emg(1, "0.75", tmp_path)
    assert data["t"].tolist() == [0.06, 0.12]
    assert data.loc[0, "left_TA"] == 1
    assert data.attrs["fs_hz"] == pytest.approx(1 / 0.06)
    assert data.attrs["units"] == "V"
    assert pm.list_emg_trials(tmp_path) == [(1, "0.75")]


def test_mav_preparation_preserves_an_isolated_zero_but_masks_silent_rows():
    data = pd.DataFrame({"left_TA": [0, 2, 0, 4], "left_GM": [0, 1, 1, 1]})
    clean, scale = prepare_mav(data)
    assert clean.iloc[0].isna().all()
    assert clean.loc[2, "left_TA"] == 0
    assert np.isnan(scale["left_GM"])
    assert scale["left_TA"] == pytest.approx(3.9)


def test_peak_phase_shifts_on_the_same_strides_and_overlap_is_bounded():
    time = np.arange(0, 2.01, 0.01)
    pulse = np.maximum(0, 1 - np.abs(time - 0.9) / 0.3)
    envelopes = pd.DataFrame({"t": time, "left_TA": pulse, "left_GM": pulse})
    events = {"left": ContactEvents(np.array([0.5, 1.5]), np.array([1.1, 2]), 0, 20)}
    cycles = ef.stride_cycles(events)
    scales = pd.Series({"left_TA": 1.0, "left_GM": 1.0})
    features, pairs, curves = ef.compute(envelopes, scales, cycles, (-0.10, 0.0, 0.10))
    assert features.query("muscle == 'TA'")["peak_phase_pct"].tolist() == [30, 40, 50]
    assert features["cycle"].unique().tolist() == [1]
    assert len(curves) == 6
    assert pairs["overlap_pct"].tolist() == pytest.approx([100, 100, 100])

    envelopes.loc[envelopes["t"].between(0.46, 0.49), "left_GM"] = np.nan
    features, pairs, _ = ef.compute(envelopes, scales, cycles, (-0.10, 0.0, 0.10))
    assert features["muscle"].unique().tolist() == ["TA"]
    assert pairs.empty
