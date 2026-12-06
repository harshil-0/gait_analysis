"""Build the shareable Milestone 7 report from Markdown using the M6 report style."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_milestones_3_4_report as base

TITLE = "Milestone 7 Healthy and Post Stroke Gait"
original_setup = base.setup


def setup(doc):
    original_setup(doc)
    for text in doc.sections[0].footer._element.iter(base.qn("w:t")):
        if "Milestones 3 and 4" in (text.text or ""):
            text.text = "Gait Multimodal - Milestone 7 Stroke Cohort   |   page "
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "Participant-level comparison of healthy and post-stroke walking"
    doc.core_properties.keywords = "gait stroke knee flexion stance asymmetry"


def equations():
    row, op, var, num, frac, sub = base.R, base.O, base.I, base.N, base.FR, base.SUB
    duration = frac(row(sub(var("f"), var("stop")), op("−"), sub(var("f"), var("start"))),
                    sub(var("f"), var("video")))
    stance = frac(sub(var("T"), var("norm")), num(10))
    side_gap = base.ABS(row(sub(var("m"), var("A")), op("−"), sub(var("m"), var("B"))))
    return {
        "E01": row(var("D"), op("="), duration, op(","), base.SEP(), var("S"), op("="), stance),
        "E02": row(var("v"), op("="),
                   frac(row(sub(var("x"), var("end")), op("−"), sub(var("x"), var("start"))),
                        row(num(1000), var("D")))),
        "E03": row(var("G"), op("="), side_gap, op(","), base.SEP(),
                   var("SI"), op("="), frac(row(num(100), var("G")),
                                           frac(row(sub(var("m"), var("A")), op("+"),
                                                    sub(var("m"), var("B"))), num(2)))),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qa-dir", type=Path, required=True)
    args = parser.parse_args()
    base.SOURCE = base.REPORTS / "Milestone7_Stroke_Cohort_Report.md"
    base.OUTPUT = base.REPORTS / "Milestone7_Stroke_Cohort_Report.docx"
    base.setup, base.equations = setup, equations
    base.build(args.qa_dir)
