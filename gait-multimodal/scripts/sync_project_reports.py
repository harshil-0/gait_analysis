"""Refresh local HTML report copies from the canonical root milestones.html.

Run from any directory: python scripts/sync_project_reports.py
"""
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    report = (root / "milestones.html").read_bytes()
    for name in ("milestones_share.html", "progress_report.html", "Gait Multimodal Milestones.html"):
        (root / name).write_bytes(report)
        print(f"Updated {name}")


if __name__ == "__main__":
    main()
