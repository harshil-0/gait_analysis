"""Report part 5: errors caught, limitations, requirements for our own recording, next steps, glossary, references."""
from __future__ import annotations

import html
import re
from pathlib import Path


def _cited_numbers(doc) -> list[int]:
    text = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                text.append(c.text)
    found = set()
    for chunk in text:
        for grp in re.findall(r"\[(\d+(?:\]\[\d+)*)\]", chunk):
            found.update(int(x) for x in grp.split("]["))
    return sorted(found)


def _plan_references(path="../milestones.html") -> dict[int, str]:
    src = Path(path).read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'<li id="ref-(\d+)"><span class="rn">\[\d+\]</span><span>(.*?)</span></li>', src, flags=re.S):
        txt = re.sub(r"<[^>]+>", "", m.group(2))
        out[int(m.group(1))] = " ".join(html.unescape(txt).split())
    return out


def build(r, C):
    # ------------------------------------------------------------------ 8
    r.h1("8. Problems found along the way")
    r.p("Several of these produced plausible-looking numbers before they were caught, which is why they are listed. All are fixed, and the ones that can be tested have a test.")
    r.table(["Problem", "What it did", "Fix"],
            [["Swing axis chosen as the channel with the largest spread", "Wrong axis in many PhysioNet trials; events found on the wrong signal", "Principal-component axis (44)"],
             ["Sign of the swing signal chosen by stance share", "Unstable across window settings", "Skewness rule (45)"],
             ["Clock offset found by counting hits over +-1 s", "Locked onto lags a whole stride away (about -1.1 s), which look identical to no offset", "Offset taken as the phase within a stride (41)"],
             ["Kuopio 'per-subject offset' pooled heel-strike and toe-off errors", "The two have opposite signs (+49 and -60 ms), so the pooled median was meaningless", "Removed; report as-recorded errors and the offset-free stance error (39)"],
             ["Thigh and shank tilt measured in separate walking planes", "31 of 76 knee angles poor, error up to 28 degrees", "One shared fore-aft direction"],
             ["Unloaded force plate not at zero (-35 N)", "A plain threshold counted unloaded readings as stance", "Baseline estimated and subtracted (46)"],
             ["Three force-plate files without a header row", "Loader failed on subject 2", "Read by column position"],
             ["Toronto OpenPose 'time' restarts every pass", "Passes overlaid on one another, almost no events matched", "Each pass placed in video time"],
             ["Pixel coordinates drift as the walker approaches the camera", "Stride ripple lost under the trend; 0-3 events per pass", "Trend removal and size normalisation (38)"],
             ["Zenodo record number 10559503 is a pointer, not the files", "Download links returned 404", "Real record is ...504 (version DOI cited in the plan)"],
             ["Statements in this report's drafts stronger than the data", "'One person causes the cluster'; 'sign rule beat the alternative'", "Rewritten to what the numbers show"]],
            widths=[2.35, 2.45, 1.85], size=8)

    # ------------------------------------------------------------------ 9
    r.h1("9. Limitations")
    r.bullets([
        "**Participants.** Healthy adults only (Toronto: older adults, mean age 87). Nothing is known about patients, whose gait events can be much harder to find.",
        "**What the PhysioNet 'IMU' is.** It is the output of a full-body inertial suit and its software (Xsens MVN [7] processing), not a single raw sensor; the rotation speed is already fused. Kuopio, with derived rotation speed, is the closer test of a plain sensor.",
        "**Absolute event timing.** Not reliable without a calibration specific to the setup (section 6.3). Stride time, a difference of events, is.",
        "**Reference events are thresholds.** A 20 N force threshold defines 'contact'. A different threshold would move the reference by a few milliseconds.",
        "**Scope of the camera evidence.** Milestone 6 camera-suit timing results use head-on Toronto video. Completed milestone 3 separately validated sagittal OpenPose against Vicon and force plates. Sagittal MediaPipe and side-view camera-IMU angle agreement remain milestone 10 requirements.",
        "**Camera event method is ours.** The ankle lowest-point event is a simple project design, not a published method, and was tested on 11 people.",
        "**Different camera analyses.** Milestone 6 compared MediaPipe and OpenPose using its event method. Milestone 3 completed a separate four-estimator stride benchmark; its results must not be merged with the milestone 6 scores as if the protocols were identical.",
        "**The Madgwick filter is unproven on real data here.** It passes its unit tests but no reported result uses it.",
    ])

    # ------------------------------------------------------------------ 10
    r.h1("10. What this means for our own recording (milestone 10)")
    r.p("The public data fixed several requirements that would otherwise have been discovered after recording people.")
    r.table(["Requirement", "Because"],
            [["Film from the side, the whole walk, as video", "Head-on fails for angles (milestone 2); Kuopio stance windows limit full-cycle paired camera-IMU angle validation"],
             ["Record the raw gyroscope as well as orientation", "Kuopio's missing gyroscope forced a derived rotation speed"],
             ["Begin each trial with a stand-still pose and a heel stomp", "Gives a gravity reference for sensor-to-segment calibration and a visible sync marker in camera and IMU"],
             ["Log a hardware sync pulse to every device", "Trial-to-trial clock offsets of tens of milliseconds appear even with a shared trigger"],
             ["Include a force plate or pressure sensor in the pilot", "Needed to separate detector bias from clock offset"],
             ["Keep detection at 70% of frames or more", "Milestone 2 threshold for reliable camera timing"]],
            widths=[3.0, 3.65], size=8.5)

    # ------------------------------------------------------------------ 11
    r.h1("11 Current status and next steps")
    r.p("Updated 2026-10-23. Milestones 0, 1, 2, 3, 4 and 6 are completed. Milestone 9 is next. Milestones 5, 7 and 8 remain parked. The side-view camera-IMU angle comparison is a milestone 10 recording requirement.")
    r.table(["Order", "Work", "Completion evidence"],
            [["Milestone 4 completed", "Depth lifting and measured-depth validation delivered", "14 participants, 115 eligible straight trials; mean measured errors 130.8 mm (posture) / 249.8 mm (gait), coverage 66.7% / 24.3%. Geometry checks pass; surface-versus-joint and calibration limitations remain."],
             ["Milestone 9 NEXT", "Audit paired angle calibration and synchronization, then compare camera, IMU and fusion", "RMSE comparison against a suitable reference; document a milestone 10 dependency if paired-angle data is inadequate"],
             ["Milestone 10", "Own side-view RGB-D and raw IMU recordings", "Hardware, consent, calibration and sync; validate sagittal MediaPipe and camera-IMU angles"],
             ["Milestone 11", "Dashboard, subject reports and final write-up", "Reproducible results and deliverables"]],
            widths=[1.4, 2.5, 2.75], size=8.5)

    # ------------------------------------------------------------------ glossary
    r.h1("Appendix A. Glossary")
    r.table(["Term", "Meaning"],
            [["Heel strike", "The instant the foot first touches the ground [14]."],
             ["Toe off", "The instant the toe leaves the ground, ending stance [14]."],
             ["Stance / swing", "Foot on the ground / foot in the air; stance is roughly 60% of a stride in healthy walking [14]."],
             ["Stride / step", "Heel strike to the next heel strike of the same foot / of the other foot [14]."],
             ["IMU", "Inertial measurement unit: a small sensor with an accelerometer and gyroscope, often a magnetometer [34]."],
             ["Quaternion", "Four numbers describing a 3-D rotation; used instead of angles to avoid ambiguities [21]."],
             ["Sagittal plane", "The vertical plane running front to back, in which the leg swings [15]."],
             ["Force plate", "A floor plate that measures the force of each footfall; its on and off moments give exact contact times."],
             ["Bias / spread / mean absolute error", "Average signed error / variation of the error / average size of the error, equations 34 and 19."],
             ["F1", "Combines how many real events were found and how many detections were real; 1 is perfect (equation 35)."],
             ["Bland-Altman limits", "The range expected to contain about 95% of differences between two measurement methods [27]."],
             ["Held-out", "Data not used in any decision about the method, kept for the final result."]],
            widths=[1.7, 4.95], size=8.5)

    # ------------------------------------------------------------------ references
    r.h1("References")
    r.p("Reference numbers follow the project plan (milestones.html); only works cited in this report are listed. Where a work has a DOI, the DOI is given.", size=9.5)
    refs = _plan_references()
    cited = _cited_numbers(r.doc)
    missing = [n for n in cited if n not in refs]
    if missing:
        raise RuntimeError(f"cited but not in the plan's reference list: {missing}")
    for n in cited:
        par = r.doc.add_paragraph()
        par.paragraph_format.left_indent = r.doc.sections[0].left_margin * 0 + __import__("docx").shared.Inches(0.4)
        par.paragraph_format.first_line_indent = -__import__("docx").shared.Inches(0.4)
        par.paragraph_format.space_after = __import__("docx").shared.Pt(4)
        r._rich(par, f"**[{n}]**  " + refs[n].replace("*", ""), size=9.5)
