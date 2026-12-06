"""Milestone 6 figure: how the code files hand data to one another.

Reads nothing from disk; it is a hand-laid diagram of the real module layout, kept in
its own file so the layout can be edited without touching the data figures.

Run:  python scripts/m6_fig_file_flow.py     (also called by m6_make_figures.py)
"""
from __future__ import annotations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path("reports/figures")
INK, MUTED, REF = "#14202B", "#66727D", "#2C5A86"
G = "#F3F5F6"

# (y, data name, data note, reader file, reader note, process file, process note, events file, events note)
ROWS = (
    (42, "PhysioNet", "IMU 60 Hz\nforce plates 1 kHz",
     "physionet_multimodal.py", "IMU sheets,\nforce plates",
     "preprocess/imu.py", "filter, quaternions,\ntilt, knee angle",
     "imu_events.py", "shank events, eq. 29"),
    (26, "Kuopio", "IMU 100 Hz, plates,\nOpenPose keypoints",
     "kuopio.py", "IMU .mat, C3D plates,\nOpenPose JSON",
     "pose/openpose.py", "walker tracking,\ncanonical joints",
     "force_plate_events.py", "reference events, eq. 30"),
    (10, "Toronto", "video + Xsens suit,\nMediaPipe cache",
     "toronto.py, mediapipe_pose.py", "suit CSV,\nvideo landmarks",
     "pose/frames.py", "vertical-axis\ndetection",
     "camera_events.py", "ankle lowest point, eq. 38"),
)


def fig_file_flow():
    OUT.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10.4, 5.6))
    ax.set_xlim(0, 112)
    ax.set_ylim(0, 60)
    ax.axis("off")

    def box(x, y, w, h, title, sub, face="#FFFFFF", edge=INK):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8", fc=face, ec=edge, lw=1.1))
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="center", fontsize=7.6 if len(title) < 26 else 6.8, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + h / 2 - 1.4, sub, ha="center", va="center", fontsize=7.0, color=MUTED, linespacing=1.35)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1))

    for x, t in ((7.5, "Data on disk"), (30, "1  Read (io/)"), (56, "2  Process"), (77, "3  Detect events"), (103, "4  Score")):
        ax.text(x, 58.2, t, ha="center", fontsize=8.5, color=MUTED, fontweight="bold")
    for y, d1, d2, i1, i2, p1, p2, e1, e2 in ROWS:
        box(1, y, 13, 11, d1, d2, G)
        box(18, y, 25, 11, i1, i2)
        box(47, y, 19, 11, p1, p2)
        box(70, y, 21, 11, e1, e2)
        yy = y + 5.5
        arrow(14.4, yy, 17.6, yy)
        arrow(43.4, yy, 46.6, yy)
        arrow(66.4, yy, 69.6, yy)
    box(96, 30, 15, 22, "event_scoring.py", "match events\ntiming error\nF1, offset, lag\neqs 34, 35, 39-41", "#DDE8F2", REF)
    box(96, 10, 15, 15, "stats.py", "Bland-Altman,\nMAE, RMSE", "#DDE8F2", REF)
    arrow(91.4, 47.5, 95.6, 44)
    arrow(91.4, 31.5, 95.6, 36)
    arrow(91.4, 15.5, 95.6, 20)
    arrow(103.5, 29.6, 103.5, 25.4)
    ax.text(56, 3.2, "scripts/m6_*.py run these steps per dataset and write reports/*.csv and reports/figures/*.png",
            ha="center", fontsize=8, color=MUTED)
    fig.savefig(OUT / "m6_fig_file_flow.png", bbox_inches="tight", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    fig_file_flow()
    print("wrote reports/figures/m6_fig_file_flow.png")
