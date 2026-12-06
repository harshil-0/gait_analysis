"""Dataset-free fusion and classifier examples for the research release."""
from __future__ import annotations

from hashlib import sha256
from html import escape
import io
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
import yaml

from gait.fusion.fusion import fuse_kinematics
from gait.ml.dataset import MOTION, OUTCOME, SPEED
from gait.validation.fusion import ablation_metrics


MODEL_FILE = "m8_research_models.joblib"
MODEL_HASH = "14a5d954e1ec85589cd9d65f7e3160f459a335359d99e96c4dee5354ad32ba40"
MODEL_VERSION = "1.7.2"
MODEL_CUTOFF = 0.5
EVIDENCE_HASHES = {
    "m7_cohort_curves.csv": "c98536f654ab166c145cb10c1428bd5853d08e76b44e3801e89901a63ba0bcd3",
    "m8_model_comparison_metrics.csv": "7df16619822be7af044d99dfc4d4971df778074ed302e912a4b957d5f36a5a6d",
    "m9_conditional_ablation.csv": "42a0378eedcc183f2d080624642ec70434ffae9a1f26d13f8e1d86631821ed54",
    "m9_strict_admission.json": "fb85ee4f1696ff191a36255a7a4b89d00c2e756667959fc1d4447e086cefc8d2",
    "m11_example_participant.html": "9298243183918fa1f9aab432563b5d1c01332c844a09cafc0c5ef582053bd8e8",
    "figures/m7_joint_curves.png": "3940b440ede76342b7a2c42366342c06dab139efd1a35df162320509fe8d2187",
    "figures/m8_model_comparison.png": "2739b5dfc090f3d24ce9843b7f12f260d0cc84344adf99bd65b65b00fdd42f62",
    "figures/m9_conditional_ablation.png": "42002a67c47b3795a27c92e51acc0d240bc577cc9c3e6ea02474674e472ac06a",
}
FEATURE_NAMES = {
    "com_speed_m_s": "Walking speed (m/s)",
    "hip_rom_deg": "Hip range of motion (°)",
    "knee_rom_deg": "Knee range of motion (°)",
    "ankle_rom_deg": "Ankle range of motion (°)",
    "knee_swing_peak_deg": "Peak knee flexion in swing (°)",
    "knee_at_contact_deg": "Knee flexion at initial contact (°)",
    "stride_time_s": "Stride duration (s)",
    "stance_pct": "Stance fraction (%)",
    "knee_swing_peak_deg_abs_side_difference": "Swing knee peak side gap (°)",
    "knee_rom_deg_abs_side_difference": "Knee range of motion side gap (°)",
    "stride_time_s_abs_side_difference": "Stride duration side gap (s)",
    "stance_pct_abs_side_difference": "Stance fraction side gap (percentage points)",
}
# Marginal ranges from the 187 complete Milestone 8 participants. A value inside
# each interval still gives no evidence that the combination is in distribution.
FEATURE_BOUNDS = {
    "com_speed_m_s": (0.1113179784, 1.746557393),
    "hip_rom_deg": (18.47360902, 57.70329964),
    "knee_rom_deg": (25.70538346, 70.11067913),
    "ankle_rom_deg": (10.55685185, 42.54299571),
    "knee_swing_peak_deg": (28.91600541, 74.89075259),
    "knee_at_contact_deg": (-4.351989704, 33.65106641),
    "stride_time_s": (0.8210000014, 3.596785709),
    "stance_pct": (56.69765272, 86.21574742),
    "knee_swing_peak_deg_abs_side_difference": (0.06346281543, 45.35316585),
    "knee_rom_deg_abs_side_difference": (0.03229476812, 37.23616287),
    "stride_time_s_abs_side_difference": (5.602836595e-08, 0.2104282924),
    "stance_pct_abs_side_difference": (0.004122154168, 29.35535479),
}
_PROFILE_VALUES = {
    "Faster walking": (1.24, 42.0, 57.0, 26.0, 58.0, 7.0, 1.06, 62.0, 4.0, 3.0, 0.01, 1.3),
    "Slower walking": (0.53, 33.0, 41.0, 18.0, 49.0, 25.0, 1.52, 69.0, 15.0, 11.0, 0.04, 5.0),
}
EXAMPLE_PROFILES = tuple(_PROFILE_VALUES)
OCCLUSION_START_S = 4.0
FUSION_DURATION_S = 12.0


def example_features(profile: str) -> dict[str, float]:
    """Return illustrative feature values written for the demo."""
    return dict(zip(SPEED + MOTION, _PROFILE_VALUES[profile]))


def _checked_file(path: Path, expected: str) -> bytes:
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != expected:
        raise ValueError(f"{path.name} does not match the release SHA-256")
    return payload


def release_evidence(reports: Path, name: str) -> bytes:
    """Read an archived evidence file whose bytes match this release."""
    return _checked_file(reports / name, EVIDENCE_HASHES[name])


def fusion_example(config_path: Path, occlusion_s: float, tau_s: float):
    """Run the research filter on simulated camera angles and angular rates."""
    if not 0 <= occlusion_s <= FUSION_DURATION_S - OCCLUSION_START_S:
        raise ValueError("Camera occlusion must be between 0 and 8 seconds")
    if not np.isfinite(tau_s) or tau_s <= 0:
        raise ValueError("Filter time constant must be a finite positive number")
    try:
        settings = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError("Fusion configuration is not valid YAML") from error
    if not isinstance(settings, dict) or not isinstance(settings.get("fusion"), dict):
        raise ValueError("Fusion configuration must contain a fusion settings mapping")
    cfg = settings["fusion"].copy()
    for key in ("max_camera_age_s", "max_imu_gap_s", "max_coast_s"):
        value = cfg.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not np.isfinite(value) or value <= 0:
            raise ValueError(f"Fusion configuration requires a finite positive {key}")
    initial = cfg.get("initial_angle_deg")
    if initial is not None and (isinstance(initial, bool) or not isinstance(initial, (int, float))
                                or not np.isfinite(initial)):
        raise ValueError("Fusion configuration has an invalid initial_angle_deg")
    rng = np.random.default_rng(42)
    t = np.arange(0, FUSION_DURATION_S, 0.01)
    ct = np.arange(0, FUSION_DURATION_S, 1 / 30)
    truth = 25 + 18 * np.sin(2 * np.pi * t)
    camera = 25 + 18 * np.sin(2 * np.pi * ct) + rng.normal(0, 5, len(ct))
    visible = (ct < OCCLUSION_START_S) | (ct >= OCCLUSION_START_S + occlusion_s)
    rate = np.r_[0, np.diff(truth) / np.diff(t)] + 0.8 + rng.normal(0, 0.8, len(t))
    # The generated signals share a joint definition and a known timeline.
    cfg.update(tau_s=tau_s, calibration_verified=True, synchronization_verified=True)
    result = fuse_kinematics(
        pd.DataFrame({"t": ct, "angle_deg": camera, "valid": visible}),
        pd.DataFrame({"t": t, "joint_rate_deg_s": rate}),
        cfg,
    )
    result["reference_deg"] = truth
    result["imu_only_deg"] = camera[0] + np.r_[0, np.cumsum(rate[1:] * np.diff(t))]
    metrics = ablation_metrics(truth, result.camera_angle_deg, result.imu_only_deg,
                               result.fused_angle_deg, reference_independent=True)
    result.attrs.update(max_coast_s=cfg["max_coast_s"], max_camera_age_s=cfg["max_camera_age_s"])
    return result, metrics


def load_release_classifier(reports: Path):
    """Load the exact release refit. Input features may be edited, never the model file."""
    manifest = json.loads((reports / "m8_run.json").read_text(encoding="utf-8"))
    digests = manifest.get("result_sha256") if isinstance(manifest, dict) else None
    if not isinstance(digests, dict) or digests.get(MODEL_FILE) != MODEL_HASH:
        raise ValueError("The model manifest does not record the release SHA-256")
    payload = _checked_file(reports / MODEL_FILE, MODEL_HASH)
    if sklearn.__version__ != MODEL_VERSION:
        raise ValueError(f"This release refit requires scikit-learn {MODEL_VERSION}")
    bundle = joblib.load(io.BytesIO(payload))
    model = bundle["models"]["primary"]["Random forest"]
    if (bundle["class_mapping"] != OUTCOME or tuple(model["features"]) != SPEED + MOTION
            or tuple(model["estimator"].classes_) != tuple(OUTCOME.values())
            or float(bundle["threshold"]) != MODEL_CUTOFF):
        raise ValueError("The release classifier has an unexpected feature order, class order or cutoff")
    return model["estimator"], MODEL_CUTOFF


def classify_example(estimator, threshold: float, features: dict[str, float]) -> tuple[float, str]:
    values = []
    for name in SPEED + MOTION:
        label = FEATURE_NAMES[name]
        try:
            value = float(features[name])
        except (KeyError, ValueError, TypeError, OverflowError) as error:
            raise ValueError(f"{label} requires a finite number") from error
        if isinstance(features[name], (bool, np.bool_)) or not np.isfinite(value):
            raise ValueError(f"{label} requires a finite number")
        lower, upper = FEATURE_BOUNDS[name]
        if not lower <= value <= upper:
            raise ValueError(f"{label} is outside the study range ({lower:.7g} to {upper:.7g})")
        values.append(value)
    if threshold != MODEL_CUTOFF:
        raise ValueError("The classifier cutoff is outside the verified release configuration")
    try:
        score = float(estimator.predict_proba(np.asarray([values]))[0, 1])
    except (AttributeError, TypeError, ValueError, IndexError) as error:
        raise ValueError("The release classifier could not compute a usable score") from error
    if not np.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("The release classifier returned an invalid score")
    cohort = "Stroke" if score >= threshold else "Able-bodied"
    return score, cohort


def subject_report(profile: str, values: dict[str, float], score: float, cohort: str,
                   threshold: float) -> str:
    """Build a standalone HTML report for the fictional input shown in the demo."""
    rows = "".join(
        f"<tr><th scope='row'>{escape(label)}</th><td>{values[name]:.4g}</td></tr>"
        for name, label in FEATURE_NAMES.items()
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Fictional gait profile</title>
<style>
body{{font:16px/1.55 system-ui,sans-serif;color:#192c3e;margin:2rem auto;max-width:44rem;padding:0 1rem}}
h1{{margin:0 0 .5rem;color:#103147}} h2{{margin:1.8rem 0 .5rem}} p{{margin:.5rem 0 1rem}}
table{{border-collapse:collapse;width:100%}} th,td{{padding:.5rem;border-bottom:1px solid #c7d4dc;text-align:left}}
th{{font-weight:550}} thead{{background:#eaf1f5}} td:last-child{{text-align:right}}
.source{{color:#41586a;font-size:.9rem}} @media print{{body{{margin:0}}}}
</style></head><body>
<h1>Fictional gait profile</h1>
<p>This report uses invented inputs for a demonstration of the Milestone 8 research classifier.</p>
<h2>{escape(profile)}</h2>
<p>The random forest assigned the <strong>{escape(cohort)}</strong> cohort label.
The model score for the stroke cohort was <strong>{score:.3f}</strong> at a {threshold:.2f} cutoff.
The score is an uncalibrated model output that must not be used to estimate individual clinical risk.</p>
<h2>Input features</h2>
<table><thead><tr><th scope="col">Measure</th><th scope="col">Value</th></tr></thead><tbody>{rows}</tbody></table>
<p class="source">The Milestone 8 random forest was refit on all 187 eligible laboratory participants with scikit-learn {MODEL_VERSION}.
Leave-one-subject-out results were estimated separately. The demonstration admits values within the study range for each
feature individually. Joint plausibility and transfer to features from cameras or wearable sensors remain untested.
The demo withholds the score and report when a feature falls outside the study range or the model is unavailable.</p>
<p class="source">Live participant capture and external clinical validation remain pending.</p>
</body></html>
"""
