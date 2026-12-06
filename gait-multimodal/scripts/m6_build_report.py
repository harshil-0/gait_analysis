"""Build the milestone-6 Word report from the saved results.

Run the analysis scripts first (see section 7.5 of the report), then:
    PYTHONPATH="src;scripts" python scripts/m6_build_report.py

Output: reports/Milestone6_Camera_IMU_Report.docx. It opens in Word and imports into
Google Docs (Drive > New > File upload, then open with Google Docs).
"""
from __future__ import annotations

from pathlib import Path

from gait.viz.docx_report import Report
from m6_report import ctx, part1_overview, part2_method, part3_code, part4_results, part5_close

OUT = Path("reports/Milestone6_Camera_IMU_Report.docx")


def main():
    C = ctx.load()
    r = Report(footer_text="Gait Multimodal - Milestone 6: Camera + IMU gait analysis")
    part1_overview.build(r, C)      # 1 Summary, 2 Aim, 3 Data
    part2_method.build(r, C)        # 4 Method, 5 Models and settings
    part4_results.build(r, C)       # 6 Results
    part3_code.build(r, C)          # 7 The code
    part5_close.build(r, C)         # 8-11, appendix, references
    r.save(OUT)
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
