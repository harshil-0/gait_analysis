import importlib.util
from pathlib import Path
import numpy as np
import pytest

path=Path(__file__).resolve().parents[1]/'scripts/m9_evaluate.py'
spec=importlib.util.spec_from_file_location('m9_evaluate_test',path)
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)


def test_reference_interpolation_preserves_missing_samples_and_no_extrapolation():
    actual=runner.finite_interp([0,1,2,3],[0,10,np.nan,30],[-1,0,.5,1,1.5,2,2.5,3,4])
    np.testing.assert_allclose(actual,[np.nan,0,5,10,np.nan,np.nan,np.nan,30,np.nan],equal_nan=True)


def test_missing_evidence_manifest_does_not_admit_conditional_trials(tmp_path,monkeypatch):
    monkeypatch.setattr(runner,'ROOT',tmp_path);monkeypatch.setattr(runner,'REPORTS',tmp_path)
    runner.strict(dict(evidence_manifest='absent.json'))
    import json
    result=json.loads((tmp_path/'m9_strict_admission.json').read_text())
    assert result['strict_eligible_trials']==0
    assert result['independent_evaluation_completed'] is False
    assert result['real_data_accuracy_validated'] is False


def test_invalid_reference_timeline_is_not_silently_sorted_or_repaired():
    with pytest.raises(ValueError,match='ordered'):runner.finite_interp([0,2,1],[0,20,10],[.5])
    with pytest.raises(ValueError,match='ordered'):runner.finite_interp([0,0,1],[0,0,10],[.5])
