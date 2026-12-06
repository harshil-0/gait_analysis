"""Interactive local demonstration of fusion, classification and research evidence."""
import io
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from gait.demo import (
    EXAMPLE_PROFILES,
    FEATURE_NAMES,
    FUSION_DURATION_S,
    OCCLUSION_START_S,
    classify_example,
    example_features,
    fusion_example,
    load_release_classifier,
    release_evidence,
    subject_report,
)


ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
ARTIFACT_ERRORS = (OSError, KeyError, ValueError)
EVIDENCE_FILES = {
    "Stroke cohort": ("m7_cohort_curves.csv", "figures/m7_joint_curves.png"),
    "Classifier comparison": ("m8_model_comparison_metrics.csv", "figures/m8_model_comparison.png"),
    "Conditional camera–IMU fusion": ("m9_conditional_ablation.csv", "figures/m9_conditional_ablation.png"),
}


def download_table(label, table, name):
    st.download_button(label, table.to_csv(index=False), name, mime="text/csv")


def fusion_panel():
    st.header("Camera and IMU fusion")
    st.caption("Live calculation with simulated observations and known joint angles.")
    left, right = st.columns(2)
    occlusion = left.slider("Camera occlusion (s)", 0.0, 3.0, 0.8, 0.1)
    tau = right.slider("Filter time constant (s)", 0.1, 1.5, 0.5, 0.05)
    try:
        trace, summary = fusion_example(ROOT / "configs/m9_fusion.yaml", occlusion, tau)
    except ARTIFACT_ERRORS as error:
        st.error(f"Live simulation is unavailable. {error}")
        st.info("The Research evidence view can still show the archived Milestone 9 comparison.")
        return

    labels = {
        "reference_deg": "Known angle", "camera_angle_deg": "Camera",
        "imu_only_deg": "IMU", "fused_angle_deg": "Fusion",
    }
    traces = trace[["t", *labels]].rename(columns=labels)
    plot_data = traces.melt("t", var_name="Series", value_name="Angle")
    angle_chart = (
        alt.Chart(plot_data).mark_line(invalid="break-paths-filter-domains")
        .encode(
            x=alt.X("t:Q", title="Time (s)", scale=alt.Scale(domain=[0, FUSION_DURATION_S])),
            y=alt.Y("Angle:Q", title="Knee angle (°)"),
            color=alt.Color("Series:N", scale=alt.Scale(
                domain=list(labels.values()), range=["#21344f", "#ad5b28", "#387fac", "#148075"])),
            tooltip=[alt.Tooltip("t:Q", title="Time (s)", format=".2f"), "Series:N",
                     alt.Tooltip("Angle:Q", title="Knee angle (°)", format=".2f")],
        )
    )
    occlusion_band = (
        alt.Chart(pd.DataFrame({"start": [OCCLUSION_START_S], "end": [OCCLUSION_START_S + occlusion]}))
        .mark_rect(color="#c2a36c", opacity=0.18).encode(x="start:Q", x2="end:Q")
    )
    st.altair_chart((occlusion_band + angle_chart).properties(height=310), width="stretch")

    result = summary[["method", "common_rmse_deg", "coverage_pct", "common_samples"]].rename(columns={
        "method": "Method", "common_rmse_deg": "RMSE (°)", "coverage_pct": "Coverage (%)",
        "common_samples": "Shared samples",
    })
    st.dataframe(result.round(2), hide_index=True)
    coast = trace.attrs["max_coast_s"]
    camera_age = trace.attrs["max_camera_age_s"]
    st.caption("Error uses the simulated time points available to all three methods. Coverage is measured separately. "
               f"Fusion withholds angles beyond {coast:.2f} s from the last accepted correction until camera reset. "
               f"A held camera observation can extend this to about {coast + camera_age:.2f} s from its acquisition.")
    if trace.fused_angle_deg.isna().any():
        st.info("The break in the fusion curve marks the interval with no estimate.")
    download_table("Download simulated signals", trace, "simulated_fusion_signals.csv")


def classification_panel():
    st.header("Gait cohort classifier")
    st.caption("Live inference with the Milestone 8 random forest and fictional gait inputs.")
    try:
        estimator, threshold = load_release_classifier(REPORTS)
    except ARTIFACT_ERRORS as error:
        st.error(f"The bundled model is unavailable. {error}")
        archive_name = "m11_example_participant.html"
        try:
            archive = release_evidence(REPORTS, archive_name)
        except ARTIFACT_ERRORS:
            st.info("The archived fictional report is also unavailable. The other dashboard views can run separately.")
        else:
            st.download_button("Download archived fictional example", archive, archive_name, mime="text/html")
        return
    profile = st.selectbox("Fictional profile", EXAMPLE_PROFILES)
    defaults = example_features(profile)
    values = {}
    with st.expander("Edit the gait measurements"):
        revision = st.session_state.get("preset_revision", 0)
        if st.button("Restore preset values"):
            revision += 1
            st.session_state["preset_revision"] = revision
        columns = st.columns(3)
        for i, (key, label) in enumerate(FEATURE_NAMES.items()):
            values[key] = columns[i % len(columns)].number_input(
                label, value=defaults[key], step=0.01, format="%.2f", key=f"{profile}-{revision}-{key}"
            )
    try:
        score, label = classify_example(estimator, threshold, values)
    except ValueError as error:
        st.error(f"No cohort score was produced. {error}")
        st.info("Restore the preset or select the other fictional profile to resume the demonstration.")
        return
    result_left, result_right = st.columns(2)
    result_left.metric("Assigned study cohort", label)
    result_right.metric("Stroke cohort score", f"{score:.3f}")
    st.caption(f"Cutoff {threshold:.2f}. The model was refit on 187 laboratory participants. "
               "The uncalibrated research score only uses the original laboratory feature definitions. "
               "Each value must be within its training range. Joint plausibility and transfer to other sensors remain untested.")
    st.download_button(
        "Download fictional participant report",
        subject_report(profile, values, score, label, threshold),
        "example_subject_report.html",
        mime="text/html",
    )


def evidence_panel():
    st.header("Saved research results")
    st.caption("Aggregate results use the archived study data and settings.")
    study = st.selectbox("Study", tuple(EVIDENCE_FILES))
    table, figure = EVIDENCE_FILES[study]
    try:
        frame = pd.read_csv(io.BytesIO(release_evidence(REPORTS, table)))
        if study == "Conditional camera–IMU fusion":
            audit = json.loads(release_evidence(REPORTS, "m9_strict_admission.json"))
    except ARTIFACT_ERRORS as error:
        st.warning(f"The selected archived table is unavailable. {error}")
        try:
            image = release_evidence(REPORTS, figure)
        except ARTIFACT_ERRORS:
            st.info("The corresponding archived figure is also unavailable. Select another study or see the final report.")
        else:
            st.image(image, caption="Archived figure for the selected study")
            if study == "Conditional camera–IMU fusion":
                st.caption("This comparison assumes a first-frame clock anchor and uses a segment-based proxy. "
                           "It does not establish accuracy for calibrated, synchronized camera and IMU measurements.")
        return
    if study == "Stroke cohort":
        signals = {"knee_deg": "Knee angle (°)", "hip_deg": "Hip angle (°)",
                   "ankle_deg": "Ankle angle (°)", "TA_rel": "Tibialis anterior (relative)",
                   "GAS_rel": "Gastrocnemius (relative)"}
        signal = st.selectbox("Measure", tuple(signals), format_func=signals.__getitem__)
        selected = frame[frame.signal.eq(signal)].copy()
        selected["side"] = selected.side.map({"able_bilateral": "Able-bodied",
                                               "paretic": "Stroke paretic",
                                               "non_paretic": "Stroke non-paretic"})
        st.line_chart(selected, x="phase_pct", y="mean", color="side",
                      x_label="Stride phase (%)", y_label=signals[signal], height=300)
        st.dataframe(selected[["side", "n_participants"]].drop_duplicates().rename(columns={
            "side": "Cohort and side", "n_participants": "Participants",
        }), hide_index=True)
        st.caption("Curves are participant means from the archived Milestone 7 motion-capture and EMG study.")
        download_table("Download cohort curves", frame, "m7_cohort_curves.csv")
    elif study == "Classifier comparison":
        cohorts = {"primary": "Full cohort", "speed_overlap": "Walking speed overlap"}
        panel = st.selectbox("Cohort", tuple(cohorts), format_func=cohorts.__getitem__)
        cohort = frame[frame.panel.eq(panel)].copy()
        display = cohort[["model", "n", "auc", "balanced_accuracy", "tp", "fp"]].rename(columns={
            "model": "Model", "n": "Participants", "auc": "ROC AUC",
            "balanced_accuracy": "Balanced accuracy (%)", "tp": "Stroke detected", "fp": "False positives",
        })
        display["Balanced accuracy (%)"] *= 100
        st.dataframe(display.round(4), hide_index=True)
        st.caption(f"One held-out prediction per participant and model. The selected cohort includes "
                   f"{cohort.n_stroke.iloc[0]} stroke participants.")
        download_table("Download classifier metrics", frame, "m8_model_comparison_metrics.csv")
    else:
        st.caption(f"Conditional Kuopio comparison on {frame.evaluation_trials.iloc[0]} held-out trials. "
                   f"The strict audit admitted {audit['strict_eligible_trials']} trials. "
                   "This comparison assumes a first-frame anchor and uses a segment-based proxy. "
                   "Camera timing and anatomical calibration remain unverified.")
        result = frame[["method", "equal_subject_mean_trial_rmse_deg", "ci95_low_deg", "ci95_high_deg",
                        "equal_subject_mean_trial_coverage_pct"]].rename(columns={
            "method": "Method", "equal_subject_mean_trial_rmse_deg": "RMSE (°)",
            "ci95_low_deg": "95% lower (°)", "ci95_high_deg": "95% upper (°)",
            "equal_subject_mean_trial_coverage_pct": "Coverage (%)",
        })
        st.dataframe(result.round(2), hide_index=True)
        download_table("Download conditional metrics", frame, "m9_conditional_ablation.csv")


st.set_page_config(page_title="Gait Multimodal Explorer", layout="wide")
st.title("Gait Multimodal Explorer")
view = st.radio("View", ["Fusion demo", "Classifier demo", "Research evidence"], horizontal=True)
{"Fusion demo": fusion_panel, "Classifier demo": classification_panel,
 "Research evidence": evidence_panel}[view]()
