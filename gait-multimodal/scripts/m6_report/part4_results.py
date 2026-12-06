"""Report part 4: results."""
from __future__ import annotations


def f1(x):
    return f"{x:.2f}"


def build(r, C):
    r.h1("6. Results")

    # ------------------------------------------------------------------ 6.1
    r.h2("6.1 IMU events against force plates (PhysioNet, treadmill)")
    r.p(f"{C['phys_n_trials_heldout']} held-out trials from {C['phys_n_subjects_heldout']} people, three speeds. Settings were frozen on subjects 1-20 before these were run. "
        "Each row pools both legs of every trial.")
    rows = []
    for ev, name in (("hs", "Heel strike"), ("to", "Toe off")):
        for al, aname in (("aligned", "offset removed"), ("recorded", "as recorded")):
            d = C[f"phys_heldout_{ev}_{al}"]
            rows.append([name, aname, f"{int(d['n_ref']):,}", f"{d['bias_ms']:+.1f}", f"{d['sd_ms']:.1f}", f"{d['mae_ms']:.1f}", f1(d["f1_50ms"]), f1(d["f1_100ms"])])
    r.table(["Event", "Clock", "Reference events", "Bias (ms)", "SD (ms)", "Mean abs error (ms)", "F1 +-50 ms", "F1 +-100 ms"],
            rows, widths=[1.0, 1.1, 0.95, 0.7, 0.65, 0.95, 0.65, 0.65], size=8.5, right=(2, 3, 4, 5, 6, 7))
    r.figure("reports/figures/m6_fig_physionet_errors.png", 6.2,
             "**Figure 3.** Timing error of every held-out event (IMU minus force plate), clock offset removed per trial. Dashed line: mean.")
    hs, to = C["phys_heldout_hs_aligned"], C["phys_heldout_to_aligned"]
    r.bullets([
        f"**Heel strike is accurate.** After aligning clocks the typical miss is {hs['mae_ms']:.0f} ms, and {100 * hs['f1_100ms']:.0f}% of events are within 100 ms. "
        "The aligned bias of a few milliseconds is zero by construction (section 4.4) and is not a result.",
        f"**Toe off is early by about {abs(to['bias_ms']):.0f} ms**, tightly and consistently, which is why F1 within 50 ms is only {to['f1_50ms']:.2f} but within 100 ms is {to['f1_100ms']:.2f}. "
        "The shank's rotation speed turns around before the force under the foot has fully disappeared.",
        f"**The clocks differ by tens of milliseconds, and by different amounts in different trials.** The per-trial offset has median {C['phys_offset_median']:.0f} ms "
        f"(middle half {C['phys_offset_q1']:.0f} to {C['phys_offset_q3']:.0f} ms, range {C['phys_offset_min']:.0f} to {C['phys_offset_max']:.0f} ms). That alone costs heel strike "
        f"{hs['f1_50ms'] - C['phys_heldout_hs_recorded']['f1_50ms']:.2f} of F1 at 50 ms when it is not removed (as recorded: {f1(C['phys_heldout_hs_recorded']['f1_50ms'])}).",
        f"The assumption that force plate 1 is the left leg held: a swapped pairing fitted better in only {C['phys_swapped_better']} of {C['phys_trials_total']} trials.",
    ])
    dh, dt = C["phys_dev_hs_aligned"], C["phys_dev_to_aligned"]
    r.p(f"The development subjects give almost the same numbers (heel strike F1 {f1(dh['f1_50ms'])}, mean error {dh['mae_ms']:.0f} ms; toe off F1 {f1(dt['f1_50ms'])}), "
        "so the frozen settings were not fitted to the held-out group.")
    r.callout("Each shank event is a *local minimum* of a signal, and the force-plate event is a *threshold crossing*. They are different physical "
              "moments, so a consistent difference between them is expected. A bias that is stable within a dataset can be calibrated; "
              "section 6.3 shows that the size of the bias is not the same in a different dataset.", title="Why toe off is early")

    # ------------------------------------------------------------------ 6.2
    r.h2("6.2 IMU knee angle: are the formulas implemented correctly?")
    r.p(f"The knee angle from equations 27 and 28 was compared with the suit's own knee flexion for {C['knee_n_legs']} legs from {C['knee_n_subjects']} held-out people. "
        f"Correlation {C['knee_r_mean']:.2f}; mean error {C['knee_rmse_mean']:.2f} degrees (median {C['knee_rmse_median']:.2f}, worst {C['knee_rmse_max']:.1f}); "
        f"legs with a poor fit: {C['knee_poor']}.")
    r.callout("This is an **implementation check, not independent truth**: both angles come from the same suit's orientation estimate. It shows that the formulas and sign "
              "conventions are right; it does not show the angle is correct against a laboratory system. That test needs the Vicon data in Kuopio.",
              fill="DDE8F2", title="What this does and does not show")
    r.p("The first version gave 31 poor legs of 76 (errors up to 28 degrees). The cause was estimating the walking direction separately for thigh and shank; "
        "sharing one direction fixed it (section 4.5).")

    # ------------------------------------------------------------------ 6.3
    r.h2("6.3 The same detector on a second dataset (Kuopio, overground)")
    kh, kt, ks, kst = C["ku_hs"], C["ku_to"], C["ku_stance"], C["ku_stride"]
    r.p(f"The detector was applied to Kuopio with **no change of settings**, to {C['ku_n_subjects']} people walking overground at three speeds, with angular velocity derived from orientation (equation 43). "
        f"Each trial steps on three consecutive force plates, giving {C['ku_n_events']:,} reference events. Scoring is reference-driven and the clocks are compared as recorded.")
    r.table(["Measure", "Events", "Found", "Bias (ms)", "SD (ms)", "Mean abs error (ms)", "Within +-50 ms", "Within +-100 ms"],
            [["Heel strike", f"{kh['n_all']:,}", f"{100 * kh['n'] / kh['n_all']:.0f}%", f"{kh['bias']:+.0f}", f"{kh['sd']:.0f}", f"{kh['mae']:.0f}", f"{100 * kh['w50']:.0f}%", f"{100 * kh['w100']:.0f}%"],
             ["Toe off", f"{kt['n_all']:,}", f"{100 * kt['n'] / kt['n_all']:.0f}%", f"{kt['bias']:+.0f}", f"{kt['sd']:.0f}", f"{kt['mae']:.0f}", f"{100 * kt['w50']:.0f}%", f"{100 * kt['w100']:.0f}%"],
             ["Stance duration (offset-free)", f"{ks['n']:,} steps", "-", f"{ks['bias']:+.0f}", f"{ks['sd']:.0f}", f"{ks['mae']:.0f}", "-", f"{100 * ks['w100']:.0f}%"]],
            widths=[1.55, 0.85, 0.5, 0.65, 0.6, 0.95, 0.75, 0.8], size=8.5, right=(1, 2, 3, 4, 5, 6, 7))
    r.figure("reports/figures/m6_fig_kuopio_errors.png", 6.5,
             "**Figure 4.** Kuopio timing errors against the force plates, as recorded. Left to right: heel strike, toe off, and stance duration (toe-off error minus heel-strike error).")
    r.bullets([
        f"**The detector transfers.** {100 * kh['n'] / kh['n_all']:.0f}% of events were found, in different people, with a different sensor, a different walking condition and a derived rather than measured rotation speed.",
        f"**The absolute timing does not transfer.** Heel strike is {kh['bias']:+.0f} ms late and toe off {kt['bias']:+.0f} ms early, so stance is under-read by {abs(ks['bias']):.0f} ms here against about "
        f"{abs(to['bias_ms'] - hs['bias_ms']):.0f} ms on PhysioNet. The two datasets cannot be corrected with one constant.",
        f"Heel-strike error is not leg-specific (left {C['ku_leg'][('HS', 'left')]:+.0f} ms, right {C['ku_leg'][('HS', 'right')]:+.0f} ms). The smaller early cluster in Figure 4 "
        f"({100 * C['ku_early_overall']:.0f}% of heel strikes are less than 35 ms late) is spread unevenly across people: it holds {100 * C['ku_early_min']:.0f}% of one person's heel strikes "
        f"and {100 * C['ku_early_max']:.0f}% of another's (subject {C['ku_early_argmax']}, who supplies only {100 * C['ku_early_from_argmax']:.0f}% of the cluster). "
        f"So the sync offset varies from person to person: the mean heel-strike error per person ranges from {C['ku_hs_subj_min']:.0f} to {C['ku_hs_subj_max']:.0f} ms.",
    ])
    r.h3("Stride time, the practical result")
    r.p(f"Using the first and third plates (the same foot, one stride apart), {kst['n']} strides from {kst['subjects']} people: the force plates give {kst['ref']:.3f} s on average and the IMU {kst['imu']:.3f} s. "
        f"Bias {kst['bias']:+.1f} ms, spread {kst['sd']:.0f} ms, mean absolute error **{kst['mae']:.0f} ms ({kst['pct']:.1f}%)**, {100 * kst['w50']:.0f}% within 50 ms. "
        "A constant offset cancels in a difference between two events, which is why stride time is far more accurate than either event's absolute time.")

    # ------------------------------------------------------------------ 6.4
    r.h2("6.4 Camera against the inertial suit (Toronto, head-on video)")
    mp, op = C["tor_mediapipe"], C["tor_openpose"]
    r.p("Both pose estimators time the ankle's lowest point (equation 38) from the same head-on video, and the suit times the same landmark. The clock lag between video and suit "
        f"ranged from {C['tor_lag_min']:.1f} to {C['tor_lag_max']:+.1f} s across people.")
    r.table(["Estimator", "People", "Matched events", "Timing bias (ms)", "Mean abs error (ms)", "Within +-100 ms", "Strides", "Stride r", "Stride error", "Limits of agreement (ms)"],
            [["MediaPipe (run by us)", mp["subjects"], mp["matched"], f"{mp['bias']:+.1f}", f"{mp['mae']:.0f}", f"{100 * mp['w100']:.0f}%", mp["n_strides"], f"{mp['r']:.2f}",
              f"{mp['mae_stride']:.0f} ms ({mp['pct']:.1f}%)", f"{mp['ba_lo']:.0f} to {mp['ba_hi']:+.0f}"],
             ["OpenPose (as supplied)", op["subjects"], op["matched"], f"{op['bias']:+.1f}", f"{op['mae']:.0f}", f"{100 * op['w100']:.0f}%", op["n_strides"], f"{op['r']:.2f}",
              f"{op['mae_stride']:.0f} ms ({op['pct']:.1f}%)", f"{op['ba_lo']:.0f} to {op['ba_hi']:+.0f}"]],
            widths=[1.1, 0.5, 0.65, 0.6, 0.65, 0.6, 0.5, 0.45, 0.85, 0.85], size=7.5, right=(1, 2, 3, 4, 5, 6, 7))
    r.figure("reports/figures/m6_fig_toronto_ba.png", 6.4,
             "**Figure 5.** Bland-Altman plots of stride time, camera minus suit. Solid line: bias; dashed lines: limits of agreement.")
    r.bullets([
        f"**Timing survives a view that destroys joint angles.** Both estimators agree with the suit to about two video frames (mean absolute error {mp['mae']:.0f} and {op['mae']:.0f} ms at roughly 30 frames/s) "
        f"and give stride times within {mp['pct']:.0f}% and {op['pct']:.0f}% on average, with almost no bias.",
        f"**The limits of agreement are wide** (about +-{(mp['ba_hi'] - mp['ba_lo']) / 2:.0f} ms): any single stride can be off by a sixth of its length. The camera is good for averages over many strides, not for single-stride timing.",
        f"**The two estimators cannot be ranked from this.** OpenPose has fewer matched strides ({op['n_strides']} against {mp['n_strides']}) and its passes were placed in video time using the MediaPipe events, so the two are not independent. Its higher correlation rests on far fewer strides.",
        "The supplied OpenPose has 17 body points with no heel or toe, which is why the ankle's lowest point, not heel strike, was chosen as the shared event.",
    ])

    # ------------------------------------------------------------------ 6.5
    r.h2("6.5 What did not work: side-view camera against IMU on Kuopio")
    r.p("Current status: milestone 3 separately completed sagittal OpenPose validation against Vicon and force plates. The exploratory limitations below concern paired camera-IMU angles; that validation is carried into milestone 10.")
    r.p("The intended test was the strongest one: side-view camera joint angles against IMU joint angles. It could not be completed with the data as supplied, "
        "for three separate reasons found by exploratory runs on a handful of trials (the exploratory code was not retained).")
    r.numbered([
        "**The keypoints cover only about one second around one stance.** The files are named `..._stance_...` and hold roughly 100 to 125 frames (1.0 to 1.25 s at 100 Hz), against trials of 7 to 10 seconds. "
        "That fits the data article's statement that OpenPose was run during stance on the middle plate [30], and it limits full-walk paired camera-IMU angle validation. Milestone 3 subsequently scored events within the available camera windows against force plates.",
        "**The clip cannot be placed reliably in the trial.** Aligning the camera's shank tilt to the IMU's by correlation put the clip start between -0.38 and +0.74 s from the plate heel strike across five trials, "
        "which is not consistent. Each clip also holds three people, so the walker has to be picked out first (the tracker in pose/openpose.py does this; it followed the walker in every frame of every trial tried).",
        "**The IMU tilt needs a calibration the files do not provide.** Equation 27 needs each segment's long axis in the sensor's own frame. For the suit this is known; for the Kuopio sensors, strapped on in arbitrary orientation, "
        "assuming it gave errors of 100 to 150 degrees. A sensor-to-segment calibration (for example, using gravity during stance) is needed first.",
    ])
    r.callout("A side-view camera-IMU comparison therefore still needs either raw video, so that MediaPipe can be run on whole walks, or our own recording (milestone 10). "
              "This is the clearest argument for collecting our own synchronised camera and IMU data.", title="What this means for the project")

    r.h2("6.6 Against the milestone's exit criteria")
    r.table(["Criterion", "Result", "Verdict"],
            [["IMU event error in milliseconds against force plates", f"heel strike {hs['mae_ms']:.0f} ms mean error (offset removed); toe off {abs(to['bias_ms']):.0f} ms early", "Met"],
             ["F1 against force plates", f"{f1(hs['f1_50ms'])} (heel strike) and {f1(to['f1_50ms'])} (toe off) at +-50 ms; {f1(hs['f1_100ms'])} and {f1(to['f1_100ms'])} at +-100 ms", "Met, with the toe-off caveat"],
             ["Camera-IMU limits of agreement", f"stride time, head-on: MediaPipe {mp['ba_lo']:.0f} to {mp['ba_hi']:+.0f} ms, OpenPose {op['ba_lo']:.0f} to {op['ba_hi']:+.0f} ms", "Met for timing, head-on only"],
             ["Side-view joint-angle agreement", "not achievable with the supplied Kuopio keypoints (6.5)", "Not met"]],
            widths=[2.4, 3.15, 1.1], size=8.5)
