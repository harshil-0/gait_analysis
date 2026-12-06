"""Report part 2: the method, formula by formula, then models and settings."""
from __future__ import annotations


def build(r, C):
    r.h1("4. Method")
    r.p("The analysis has nine steps. The numbers in brackets after an equation are its number in the project plan "
        "(milestones.html), so the two documents can be read side by side. Reference numbers [n] also follow the plan and are listed at the end.")
    r.table(["Step", "What happens", "Equations", "Code file"],
            [["1", "Read a trial from disk into arrays", "-", "io/physionet_multimodal.py, io/kuopio.py"],
             ["2", "Get shank angular velocity (read it, or derive it from orientation)", "43", "preprocess/imu.py"],
             ["3", "Find the swing direction and the sign of the signal", "44, 45", "events/imu_events.py"],
             ["4", "Smooth without shifting timing", "-", "preprocess/imu.py"],
             ["5", "Find mid-swing peaks, then toe off and heel strike either side", "29", "events/imu_events.py"],
             ["6", "Find the reference events from the force plate", "46, 30", "events/force_plate_events.py"],
             ["7", "Score: match events, timing error, F1, clock offset, stance error", "34, 35, 39, 41, 47", "validation/event_scoring.py"],
             ["8", "Camera side: ankle lowest-point events and clock lag against the suit", "38, 40", "events/camera_events.py"],
             ["9", "Agreement between camera and suit: Bland-Altman", "24", "validation/stats.py"]],
            widths=[0.4, 3.4, 1.1, 1.75], size=8.5)

    # ------------------------------------------------------------------ 4.1 IMU signal
    r.h2("4.1 From sensor to a clean swing signal")
    r.p("A shank-mounted IMU rotates forward and back about a single axis as the leg swings. The speed of that rotation is the "
        "signal everything else rests on. Two situations occur in the data.")
    r.p("**PhysioNet** supplies the rotation speed directly, in the segment's own frame (rad/s). **Kuopio** supplies no gyroscope: only "
        "the sensor's orientation as a quaternion at 100 Hz. The rotation speed is then derived from how the orientation changes between "
        "consecutive samples:")
    r.equation(r"\omega \approx 2\,\mathrm{vec}\!\left(q_t^{*}\otimes q_{t+1}\right)\,f_s", 43,
               "q is the sensor's orientation as a unit quaternion, q* its conjugate, ⊗ quaternion multiplication, vec the vector part and f_s the "
               "sample rate. Two consecutive orientations differ by a small rotation, and twice its vector part times the sample rate is the "
               "rotation speed (rad/s) in the sensor frame. Quaternion sign flips (q and -q are the same rotation) are removed first [34].")
    r.p("The sensor frame is not the same from person to person (how the strap sits, how the sensor was calibrated), and the single "
        "largest channel is not reliably the swing axis. A brute-force check on the PhysioNet data found the best axis spread across "
        "all three channels. The axis is therefore found from the signal itself:")
    r.equation(r"v_1=\arg\max_{\|u\|=1}\;u^{T}\,\mathrm{Cov}(\omega)\,u", 44,
               "The shank swings about one fixed axis, which carries almost all of the variance of the 3-axis rotation speed. v_1, the leading "
               "direction of that variance (first principal component), is that axis. The signal used is the rotation speed projected onto v_1.")
    r.p("The sign of v_1 is arbitrary. It is settled by the shape of the signal: the swing gives one tall narrow peak per stride and a long "
        "shallow region on the other side, so the correct sign has positive skewness.")
    r.equation(r"\gamma=\mathrm{E}\!\left[\left(\frac{\omega_s-\mu}{\sigma}\right)^{3}\right],\qquad \mathrm{sign}=\mathrm{sgn}(\gamma)", 45,
               "Skewness of the projected signal. On the PhysioNet development set it scored only marginally higher than the alternative of trying both "
               "signs and keeping the one whose stance share is nearest 60% (best mean F1 0.652 against 0.649), but it was far more stable: 0.64-0.65 "
               "across every window choice, against 0.59-0.65 for the alternative.")
    r.p("The projected signal is then smoothed with a second-order Butterworth low-pass at 15 Hz applied forward and backward "
        "(zero-phase). Running the filter in both directions cancels its delay, which matters because timing is the thing being measured. "
        "A unit test confirms the filter adds no lag.")

    # ------------------------------------------------------------------ 4.2 events
    r.h2("4.2 Gait events from the IMU")
    r.p("Heel strike (the foot touching the ground) and toe off (the foot leaving it) define every stride-level measurement [14]. "
        "The shank's rotation speed has a characteristic shape around each swing, and the events sit either side of its peak "
        "(Aminian et al. [20]; Trojaniello et al. [33]).")
    r.equation(r"t_{ms}=\mathrm{local\ max}\;\omega_s(t),\qquad \omega_s>\omega_{thr}", "29a",
               "Mid-swing: a local maximum of the smoothed signal that exceeds the threshold (100 deg/s) and is at least 0.6 s from the previous peak.")
    r.equation(r"t_{TO}=\max\{t<t_{ms}:\ \dot{\omega}_s=0,\ \ddot{\omega}_s>0\}", "29b",
               "Toe off: the last local minimum before the peak, searched back up to 0.6 s.")
    r.equation(r"t_{HS}=\min\{t>t_{ms}:\ \dot{\omega}_s=0,\ \ddot{\omega}_s>0\}", "29c",
               "Heel strike: the first local minimum after the peak, searched forward up to 0.5 s. A peak is accepted only if both minima are found.")
    r.figure("reports/figures/m6_fig_events_example.png", 6.4,
             "**Figure 1.** One treadmill trial. Top: smoothed shank angular velocity with the detected events. Bottom: the force plate under the same "
             "leg; grey bands are stance. Heel strikes (green) land on the rise in force, toe offs (orange) at the troughs just before the force drops.")

    # ------------------------------------------------------------------ 4.3 reference + scoring
    r.h2("4.3 The reference: force plates")
    r.p("A force plate measures the foot's contact directly, so its on and off moments are the trusted answer. An unloaded plate does not read zero "
        "(one plate in the PhysioNet set rests near -35 N), so the unloaded level is estimated and subtracted first.")
    r.equation(r"b=\mathrm{median}\{F_z:\ F_z\leq P_5(F_z)\}", 46,
               "b is the unloaded level, the median of the lowest 5% of vertical-force samples (P_5 is the 5th percentile).")
    r.equation(r"t^{ref}_{HS}=\min\{t:\ F_z(t)-b>F_{thr}\},\qquad t^{ref}_{TO}=\max\{t:\ F_z(t)-b>F_{thr}\}", 30,
               "Within one stance, heel strike is when the corrected force first exceeds the threshold (20 N) and toe off when it last does. Stances "
               "shorter than 0.2 s (a graze of the plate edge) are ignored.")

    r.h2("4.4 Scoring events against the reference")
    r.p("Every detected event is paired with the nearest unpaired reference event within 250 ms, one to one (equation 47). The pairing rule means a detector that "
        "is consistently 80 ms late is reported as late, not as a long string of misses.")
    r.equation(r"e_i=t^{det}_i-t^{ref}_i,\qquad \bar{e}=\frac{1}{N}\sum_i e_i,\qquad s_e=\sqrt{\frac{\sum_i (e_i-\bar{e})^2}{N-1}},\qquad \mathrm{MAE}_t=\frac{1}{N}\sum_i |e_i|", 34,
               "Timing error of each pair in milliseconds. The mean is the bias (always early or late), s_e the spread and MAE the typical miss.")
    r.equation(r"P=\frac{TP}{TP+FP},\qquad R=\frac{TP}{TP+FN},\qquad F_1=\frac{2PR}{P+R}", 35,
               "A pair is a true positive (TP) if its error is within the tolerance (50 ms, and also reported at 100 ms); detections without a partner are "
               "false positives (FP) and reference events without one are false negatives (FN).")
    r.p("**The clock-offset problem.** The IMU and the force plates start on a shared trigger, but wireless delay leaves a small offset that differs "
        "from trial to trial. Walking is periodic, so an offset of one or more whole strides is indistinguishable from none, and harmless: it pairs "
        "each detection with an equivalent event one stride away. Only the phase within a stride matters:")
    r.equation(r"\delta=\mathrm{median}_i\!\left(t^{ref}_{near(i)}-t^{det}_i\right)", 41,
               "For each detection, the signed distance to the nearest reference event; their median is the offset. It is estimated once per trial from "
               "the heel strikes of both legs together and applied to all events of that trial.")
    r.callout("An offset estimated from heel strikes forces the heel-strike bias to zero by construction. What remains meaningful is (a) the offset itself, "
              "(b) the spread of the errors after aligning, and (c) toe off relative to heel strike. For that reason the report also gives numbers "
              "**as recorded**, with no offset removed, and a measure that needs no offset at all:", title="Reading the aligned numbers correctly")
    r.equation(r"\Delta_{stance}=\left(t^{IMU}_{TO}-t^{IMU}_{HS}\right)-\left(t^{ref}_{TO}-t^{ref}_{HS}\right)=e_{TO}-e_{HS}", 39,
               "Error in stance duration for one step. Any clock offset adds equally to both events and cancels, so this is a clean measure of the "
               "detector's timing.")
    r.equation(r"\text{each detection} \leftrightarrow \text{nearest unpaired reference within } 0.25\ \mathrm{s}\ \text{(closest pairs first)}", 47,
               "The matching rule used by every score. On Kuopio scoring is reference-driven: each plate event is matched to the nearest IMU event of either "
               "leg, and IMU events on steps with no plate are not penalised because they have no reference, so precision is not reported there.")

    # ------------------------------------------------------------------ 4.5 knee angle
    r.h2("4.5 IMU knee angle")
    r.p("Joint angles from IMUs are differences between the orientations of the two segments either side of the joint [15][19]. First each "
        "segment's orientation is turned into a tilt from vertical in the walking plane:")
    r.equation(r"\theta_{seg}=\mathrm{atan2}\!\left(v\cdot f,\ v\cdot u\right),\qquad v=R(q)\,e_{long}", 27,
               "R(q) is the segment's rotation matrix, e_long its long axis (pointing down the limb), f the fore-aft direction and u up. Zero means the "
               "segment hangs vertically.")
    r.equation(r"\theta_{knee}=\theta_{shank}-\theta_{thigh}", 28,
               "Knee flexion is the shank tilt minus the thigh tilt: a straight leg has equal tilts, and bending the knee swings the shank away from the thigh. "
               "The sign is set so flexion is positive.")
    r.p("**A bug found and fixed here.** The fore-aft direction f was first estimated separately for the thigh and the shank. Each segment then chose a slightly "
        "different walking plane, and their difference picked up out-of-plane motion: 31 of 76 test legs were poor (error up to 28 degrees). Estimating one "
        "direction from both segments together removed the problem (section 6.2). Orientation itself comes from the suit where supplied; for raw "
        "accelerometer and gyroscope data a Madgwick filter [21] is implemented and unit-tested (equations 25-26), but no reported result uses it, because "
        "both datasets ship orientation.")

    # ------------------------------------------------------------------ 4.6 camera
    r.h2("4.6 Camera side")
    r.p("Two pose estimators are used. **MediaPipe Pose** (BlazePose, [2][3]) is run by us on the Toronto video. **OpenPose** [4] output is used as supplied "
        "with Toronto (per-pass CSV files) and Kuopio (per-frame JSON). Using both on the same footage lets them be compared on identical frames. "
        "Neither is trained or modified here.")
    r.p("The head-on view cannot see fore-aft foot position, so the usual camera event method (Zeni et al. [16]) is unusable there. Vertical position stays "
        "visible in any view, so events are timed from the ankle's lowest point instead:")
    r.equation(r"h_j(t)=y^{pelvis}(t)-y^{ankle}_j(t),\qquad t_{low}=\mathrm{local\ minimum\ of\ }h_j(t)", 38,
               "Once per stride each ankle is at its lowest while the foot is planted. Height is measured relative to the pelvis to cancel perspective drift "
               "as the walker approaches the camera; the slow trend below 0.4 Hz is removed, and for pixel coordinates the height is divided by the walker's "
               "apparent size. This is a simple design choice of this project, not a published method, and its agreement with the suit is what is tested.")
    r.p("The camera and the suit are separate recordings with an unknown start offset of several seconds. The offset is found by trying every lag in "
        "+-20 s and keeping the one that lands the most camera events within 0.1 s of a suit event:")
    r.equation(r"\hat{\tau}=\arg\max_{\tau}\ \#\left\{i:\ \min_j\left|t^{cam}_i+\tau-t^{suit}_j\right|\leq w\right\}", 40,
               "w = 0.1 s. Periodic gait makes lags one stride apart score alike, so a tie goes to the smallest |tau|. The winner is refined to the median error of its hits.")
    r.p("The supplied OpenPose CSV files restart their time column near 0.5-0.9 s in every walking pass, so each pass is first placed in video time by matching "
        "its events to the MediaPipe events of the same video. Strides are then compared with Bland-Altman limits of agreement [27]:")
    r.equation(r"\mathrm{limits\ of\ agreement}=\bar{d}\pm 1.96\,s_d,\qquad d_n=a_n-b_n", 24,
               "d is the difference between camera and suit for each stride; about 95% of differences are expected to fall within the limits.")

    # ------------------------------------------------------------------ 4.7 models + settings
    r.h1("5. Models and settings")
    r.h2("5.1 Which models and algorithms")
    r.table(["Component", "Model or algorithm", "Trained here?", "Notes"],
            [["Pose from video", "MediaPipe Pose Landmarker, BlazePose full [2][3]", "No (pre-trained)",
              "mediapipe 0.10.32, float16 model, video mode with tracking, one person, detection / presence / tracking confidence 0.5. Used on Toronto only."],
             ["Pose, as supplied", "OpenPose BODY_25 (Kuopio) and COCO-17 (Toronto) [4]", "No (pre-computed)", "Read from the dataset files; OpenPose is not run by us."],
             ["Rotation speed", "Quaternion difference (43)", "No", "Used where no gyroscope exists (Kuopio)."],
             ["Swing axis and sign", "Principal component and skewness (44, 45)", "No", "Frame-independent."],
             ["IMU events", "Shank angular-velocity peaks and minima (29) [20][33]", "No", "Rule-based."],
             ["Reference events", "Force-plate threshold (46, 30)", "No", ""],
             ["Camera events", "Ankle lowest point (38)", "No", "Own simple method."],
             ["Clock alignment", "Phase offset (41); hit-counting lag (40)", "No", "Two different offsets: within a stride, and across seconds."],
             ["Orientation filter", "Madgwick gradient descent (25, 26) [21]", "No", "Implemented and tested; unused in reported results."],
             ["Smoothing", "Zero-phase Butterworth; Savitzky-Golay [17] elsewhere in the project", "No", ""],
             ["Learned classifier", "None", "-", "Machine learning is parked."]],
            widths=[1.2, 2.4, 1.05, 2.0], size=8)

    r.h2("5.2 Every setting and where it came from")
    r.table(["Setting", "Value", "Origin"],
            [["IMU low-pass filter", "2nd order, 15 Hz, zero-phase", "Starting value, not tuned"],
             ["Mid-swing peak threshold", "100 deg/s", "Starting value, not tuned"],
             ["Minimum time between peaks", "0.6 s", "Starting value, not tuned"],
             ["Search window before the peak (toe off)", "0.6 s", "**Tuned on PhysioNet subjects 1-20**, then frozen"],
             ["Search window after the peak (heel strike)", "0.5 s", "**Tuned on PhysioNet subjects 1-20**, then frozen"],
             ["Sign rule", "Skewness of the projected signal", "**Chosen on subjects 1-20** over the stance-share rule"],
             ["Minimum prominence of a minimum", "5% of the signal range", "Starting value, not tuned"],
             ["Force-plate threshold", "20 N above the unloaded level", "Starting value, not tuned"],
             ["Minimum stance on a plate", "0.2 s", "Starting value, not tuned"],
             ["Event matching distance", "0.25 s", "Starting value, not tuned"],
             ["True-positive tolerance", "50 ms (and 100 ms reported)", "Starting value; both reported"],
             ["Camera event smoothing / trend removal", "6 Hz low-pass / 0.4 Hz high-pass", "Starting value, not tuned"],
             ["Camera event minimum spacing and prominence", "0.6 s / 15% of range", "Starting value, not tuned"],
             ["Clock-lag search range and hit window", "+-20 s / 0.1 s", "Starting value, not tuned"],
             ["Camera-suit event pairing window", "0.15 s", "Starting value, not tuned"],
             ["Pose-estimator confidence", "0.5 (detection, presence, tracking)", "MediaPipe default"],
             ["Development / held-out split", "subjects 1-20 / 21-59", "Fixed before any held-out result was computed"]],
            widths=[2.6, 2.1, 1.95], size=8.5)
    r.p("Only the two search windows and the sign rule were tuned, and only on the development subjects; everything else is a fixed starting value. "
        "The tuning grid barely mattered for the chosen sign rule (mean F1 between 0.64 and 0.65 across all 12 window choices), so the results do not depend on a delicate choice.")
