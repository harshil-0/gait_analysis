"""Exercise the self-contained demo without downloaded datasets."""
from pathlib import Path

import pytest

from gait.demo import (
    MODEL_FILE, classify_example, example_features, fusion_example,
    load_release_classifier, release_evidence, subject_report,
)


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"


def test_simulated_camera_dropout_changes_fusion_coverage():
    config = ROOT / "configs/m9_fusion.yaml"
    _, clear = fusion_example(config, 0, 0.5)
    trace, occluded = fusion_example(config, 1.2, 0.5)
    assert clear.loc[clear.method == "fused", "coverage_pct"].item() == 100
    assert occluded.loc[occluded.method == "fused", "coverage_pct"].item() < 100
    assert "camera_timeout" in trace["mode"].values
    assert "camera_reset" in trace["mode"].values
    assert trace.loc[trace["mode"].eq("camera_timeout"), "fused_angle_deg"].isna().all()
    assert trace.attrs == {"max_coast_s": 0.5, "max_camera_age_s": 0.12}
    assert len(trace) == 1200
    assert occluded.common_samples.nunique() == 1


def test_release_classifier_reports_on_fictional_inputs():
    classifier, threshold = load_release_classifier(REPORTS)
    values = example_features("Faster walking")
    score, label = classify_example(classifier, threshold, values)
    assert label == "Able-bodied"
    assert 0 <= score < threshold
    html = subject_report("<fiction>", values, score, label, threshold)
    assert "Fictional gait profile" in html
    assert "187 eligible laboratory participants" in html
    assert "&lt;fiction&gt;" in html
    assert "<fiction>" not in html


def test_release_model_digest_rejects_altered_payload(tmp_path):
    (tmp_path / "m8_run.json").write_bytes((REPORTS / "m8_run.json").read_bytes())
    (tmp_path / MODEL_FILE).write_bytes(b"modified")
    with pytest.raises(ValueError, match="SHA-256"):
        load_release_classifier(tmp_path)


@pytest.mark.parametrize("value,message", [(-1.0, "outside the study range"), (float("nan"), "finite number"),
                                          (True, "finite number"), (None, "finite number")])
def test_classifier_refuses_unsupported_inputs_before_inference(value, message):
    values = example_features("Faster walking")
    values["com_speed_m_s"] = value
    with pytest.raises(ValueError, match=message):
        classify_example(None, 0.5, values)


def test_classifier_refuses_missing_inputs_before_inference():
    values = example_features("Faster walking")
    del values["stance_pct"]
    with pytest.raises(ValueError, match=r"Stance fraction.*finite number"):
        classify_example(None, 0.5, values)


def test_archive_is_checked_again_after_file_changes(tmp_path):
    name = "m9_conditional_ablation.csv"
    artifact = tmp_path / name
    artifact.write_bytes((REPORTS / name).read_bytes())
    assert release_evidence(tmp_path, name)
    artifact.write_text("corrupted", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        release_evidence(tmp_path, name)


@pytest.mark.parametrize("settings,problem", [("fusion: [", "valid YAML"), ("fusion: false", "settings mapping"),
                                               ("fusion: {max_coast_s: -1}", "max_camera_age_s")])
def test_fusion_refuses_invalid_config(tmp_path, settings, problem):
    config = tmp_path / "m9_fusion.yaml"
    config.write_text(settings, encoding="utf-8")
    with pytest.raises(ValueError, match=problem):
        fusion_example(config, 0.8, 0.5)
