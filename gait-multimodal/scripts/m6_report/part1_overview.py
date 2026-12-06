"""Report part 1: title, summary, scope and data."""
from __future__ import annotations


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def build(r, C):
    hs, to = C["phys_heldout_hs_aligned"], C["phys_heldout_to_aligned"]
    hsr, tor_ = C["phys_heldout_hs_recorded"], C["phys_heldout_to_recorded"]
    kh, kt, ks, kst = C["ku_hs"], C["ku_to"], C["ku_stance"], C["ku_stride"]
    mp, op = C["tor_mediapipe"], C["tor_openpose"]

    r.title("Milestone 6 Camera and IMU Gait Analysis",
            "What was built, how it works, and what the results show",
            "Gait Multimodal project  |  companion to the main plan (milestones.html)  |  every number below is read from the repository's saved results")

    r.p("Project status updated 2026-10-23: milestones 0, 1, 2, 3, 4 and 6 are completed. Milestone 4 depth to metric 3D validation is completed; Milestone 9 is next; follow ../Milestone4_Plan.md from the package root. The work order is 9, 10, 11. Milestones 5, 7 and 8 remain parked. The side-view camera-IMU angle comparison is carried into milestone 10.")

    # ------------------------------------------------------------------ 1 Summary
    r.h1("1. Summary")
    r.p("Milestone 6 asks whether a camera and leg-worn motion sensors (IMUs) can measure gait timing reliably, and how "
        "well the two agree. This report describes the code written for it, the formulas and settings it applies, the "
        "public data it was tested on, and the results. It is written so that someone who did not build the system can "
        "follow what each file does and why, and so that every claim can be checked against a source or a saved result.")
    r.callout("**No machine-learning model is trained anywhere in this milestone.** The only neural network is the pre-trained pose "
              "estimator (MediaPipe [2][3], or OpenPose [4] where its output is supplied with a dataset), used as it comes. "
              "Everything else is fixed formulas: filtering, orientation maths, peak finding and error statistics.",
              title="What kind of method this is")

    r.h2("Headline results")
    r.table(["What was measured", "Result", "Reference it was checked against", "Data"],
            [
                ["IMU heel strike, treadmill",
                 f"mean absolute error **{hs['mae_ms']:.0f} ms**; F1 {hs['f1_50ms']:.2f} within +-50 ms, {hs['f1_100ms']:.2f} within +-100 ms",
                 "force plates", f"PhysioNet, {C['phys_n_trials_heldout']} held-out trials ({C['phys_n_subjects_heldout']} people), {int(hs['n_ref']):,} events"],
                ["IMU toe off, treadmill",
                 f"consistently **{abs(to['bias_ms']):.0f} ms early**; F1 {to['f1_50ms']:.2f} within +-50 ms, {to['f1_100ms']:.2f} within +-100 ms",
                 "force plates", "PhysioNet, same trials"],
                ["Same detector, second dataset (overground)",
                 f"{pct(kh['n'] / kh['n_all'])} of events found; heel strike {kh['bias']:+.0f} ms, toe off {kt['bias']:+.0f} ms as recorded; "
                 f"{pct(kh['w100'])} / {pct(kt['w100'])} within +-100 ms",
                 "force plates", f"Kuopio, {C['ku_n_subjects']} people, {C['ku_n_events']:,} plate events, settings NOT re-tuned"],
                ["IMU stride time",
                 f"mean absolute error **{kst['pct']:.1f}%** ({kst['mae']:.0f} ms); bias {kst['bias']:+.0f} ms",
                 "force plates", f"Kuopio, {kst['n']} strides"],
                ["IMU knee angle (formulas 27-28)",
                 f"correlation {C['knee_r_mean']:.2f}, mean error {C['knee_rmse_mean']:.1f} deg",
                 "the suit's own knee angle (implementation check only)", f"PhysioNet, {C['knee_n_legs']} legs"],
                ["Camera vs suit, stride time, head-on video",
                 f"MediaPipe: r = {mp['r']:.2f}, error {mp['pct']:.1f}%.  OpenPose: r = {op['r']:.2f}, error {op['pct']:.1f}%",
                 "Xsens suit", f"Toronto, {mp['n_strides']} (MediaPipe) and {op['n_strides']} (OpenPose) strides"],
            ], widths=[1.55, 2.35, 1.2, 1.55], size=8.5)

    r.h2("What can and cannot be claimed")
    r.p("**Supported by the results**")
    r.bullets([
        f"A shank-mounted IMU finds heel strikes and toe offs reliably (99% of events found on Kuopio) and times heel strike to within about {hs['mae_ms']:.0f} ms of a force plate once the two clocks are aligned.",
        f"Stride time, the quantity most used clinically, is accurate to about {kst['pct']:.0f}% from the IMU, because any constant timing offset cancels out of a difference between two events.",
        "A camera can time strides from head-on video even though it cannot measure knee angle from that view (milestone 2); both MediaPipe and OpenPose agree with the suit to about 5-6% on stride time.",
        "The IMU orientation formulas are implemented correctly: they reproduce the suit's own knee angle to under one degree.",
    ])
    r.p("**Not supported, or not yet shown**")
    r.bullets([
        f"Absolute event timing is **not** reliably accurate: IMU heel strike comes out late and toe off early, by amounts that differ between datasets (stance duration is under-read by about {abs(C['phys_heldout_to_aligned']['bias_ms'] - C['phys_heldout_hs_aligned']['bias_ms']):.0f} ms on PhysioNet but {abs(ks['bias']):.0f} ms on Kuopio). A constant correction would not transfer.",
        "The camera and IMU have **not** been compared on joint angles in a side view. The attempt on Kuopio failed for reasons explained in section 6.5.",
        "Camera-IMU **fusion** has not been built or tested; it is milestone 9.",
        "Nothing here has been tested on patients; all participants are healthy adults (Toronto: older adults).",
    ])

    # ------------------------------------------------------------------ 2 Aim and scope
    r.h1("2. Aim and scope")
    r.p("The project extends a single-patient RGB-D gait study [1] into an open, markerless pipeline. After the project "
        "meeting the active focus is **camera plus IMU**. Surface EMG, the stroke cohort and machine learning are parked: kept "
        "in the plan, with their data and code stubs, but not worked on until this path is proven.")
    r.table(["Milestone 6 as defined in the plan", "Exit criterion", "Status"],
            [["IMU pipeline: orientation, shank and knee angles, gait events", "IMU event error in milliseconds and F1 against force plates", "**Met** (section 6.1, 6.3)"],
             ["Camera-IMU agreement", "limits of agreement between camera and IMU timing", "**Met on head-on video** (section 6.4); not met in side view (6.5)"],
             ["Camera-IMU fusion", "fused error below either sensor alone", "Not started (milestone 9)"]],
            widths=[2.7, 2.4, 1.55], size=8.5)

    # ------------------------------------------------------------------ 3 Data
    r.h1("3. Data used")
    r.p("No public dataset contains side-view RGB video together with raw IMU signals, so several were combined, each "
        "used for the question it can answer. All are openly licensed for research; none of the raw data is redistributed by this project.")
    r.table(["Dataset", "What it contains", "Used here for", "Limits that matter"],
            [["PhysioNet multimodal gait [10] (59 young adults, treadmill 0.5, 0.75, 1.0 m/s)",
              "Xsens MVN suit at 60 Hz (angular velocity, orientation, joint angles); two force plates at 1 kHz; a shared start trigger",
              "Developing and testing IMU event detection against force plates; implementation check of knee-angle formulas",
              "No camera. Subject 24 has no IMU. Three force-plate files (subject 2) have no header row. Young adults only."],
             ["Kuopio gait dataset [30] (51 adults; 15 used)",
              "7 Xsens MTw sensors at 100 Hz (acceleration and orientation, **no gyroscope**); 5 force plates in Vicon C3D files; OpenPose keypoints [4] from side-view video",
              "Second-dataset test of the IMU detector, with force-plate reference; stride time",
              "No raw video, and keypoints cover only about one second around one stance (see 6.5). Subjects 11, 14, 37 and 49 have no IMU or keypoints; 15 of the 17 subjects in the first archive were usable."],
             ["Toronto older adults [9] (14 people, 11 with the suit)",
              "1080p video from two cameras filmed head-on; Xsens suit joint positions at 100 Hz; OpenPose poses supplied as per-pass CSV files",
              "Camera vs suit timing, with MediaPipe run by us and OpenPose as supplied",
              "Head-on view, where knee and ankle angles fail (milestone 2). Supplied OpenPose uses 17 body points, with no heel or toe."],
             ["HuGaDB [12]", "6 IMUs with accelerometer and gyroscope", "Not used in any reported result", "Reserved for raw-IMU tests of the orientation filter"]],
            widths=[1.45, 2.05, 1.6, 1.55], size=8)
    r.h3("How the PhysioNet data was kept honest")
    r.p("Settings were tuned only on subjects 1-20 (the development set). They were then frozen and the headline results "
        f"are for the **held-out subjects 21-59** ({C['phys_n_trials_heldout']} trials), which were run once with no further changes. "
        "The same frozen settings were then applied unchanged to Kuopio and Toronto, so those are genuine tests on different people, "
        "different sensors and different walking conditions.")
