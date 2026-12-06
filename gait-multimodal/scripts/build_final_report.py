"""Rebuild the editable final report from its maintained Markdown and figures."""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path

import build_milestones_3_4_report as base

TITLE = "Gait Multimodal Final Project Report"
FIGURE_HEIGHT = {
    "m012_speed_validation.png": 2.25,
    "m3_fig_pose_benchmark.png": 2.95,
    "m4_joint_error_coverage.png": 2.70,
    "m5_healthy_reference.png": 2.55,
    "m7_joint_curves.png": 3.65,
    "m8_model_comparison.png": 2.78,
    "m9_clock_sensitivity.png": 2.30,
}
reference_setup = base.setup


def setup(document):
    reference_setup(document)
    for element in document.sections[0].footer._element.iter(base.qn("w:t")):
        if "Milestones 3 and 4" in (element.text or ""):
            element.text = "Gait Multimodal - Final Project Report   |   page "
    document.core_properties.title = TITLE
    document.core_properties.subject = "Research methods results and runnable software release"
    document.core_properties.keywords = "gait camera depth IMU EMG fusion stroke validation"


def equations():
    row, var, op, frac, sub = base.R, base.I, base.O, base.FR, base.SUB
    n = base.N
    z = var("Z")
    x = frac(row(base.P(row(var("u"), op("−"), sub(var("c"), var("x")))), z),
             sub(var("f"), var("x")))
    y = frac(row(base.P(row(var("v"), op("−"), sub(var("c"), var("y")))), z),
             sub(var("f"), var("y")))
    theta = base.tag("mover", var("θ"), op("^"))
    previous = sub(theta, row(var("i"), op("−"), n(1)))
    interval = sub(var("Δt"), var("i"))
    alpha = var("α")
    pred = sub(var("p"), var("i"))
    return {
        "E01": row(var("X"), op("="), x, op(","), base.SEP(), var("Y"), op("="), y),
        "E02": row(pred, op("="), previous, op("+"), sub(var("ω"), var("i")), interval,
                   op(","), base.SEP(), sub(theta, var("i")), op("="), alpha, pred, op("+"),
                   base.P(row(n(1), op("−"), alpha)), sub(var("θ"), var("cam")),
                   op(","), base.SEP(), alpha, op("="),
                   frac(var("τ"), row(var("τ"), op("+"), interval))),
    }


def figure(document, path, alt, _qa):
    with base.Image.open(path) as bitmap:
        width = min(6.4, FIGURE_HEIGHT[path.name] * bitmap.width / bitmap.height)
    paragraph = document.add_paragraph()
    paragraph.alignment = base.WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    picture = paragraph.add_run().add_picture(str(path), width=base.Inches(width))
    picture._inline.docPr.set("descr", alt)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--qa-dir", required=True, type=Path)
    args = parser.parse_args()
    base.SOURCE = base.REPORTS / "Final_Gait_Multimodal_Report.md"
    base.OUTPUT = base.SOURCE.with_suffix(".docx")
    base.setup, base.equations, base.figure = setup, equations, figure
    base.build(args.qa_dir)

    document = base.Document(base.OUTPUT)
    for paragraph in document.paragraphs:
        if paragraph.style.name == "Heading 1" and paragraph.text != "Executive summary":
            paragraph.paragraph_format.page_break_before = True
    document.save(base.OUTPUT)


if __name__ == "__main__":
    main()
