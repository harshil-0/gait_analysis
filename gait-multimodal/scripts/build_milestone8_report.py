"""Build the shareable Milestone 8 report from Markdown and the retained report style."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_milestones_3_4_report as base

TITLE = "Milestone 8 Machine Learning for Gait Classification"
original_setup = base.setup


def setup(doc):
    original_setup(doc)
    for text in doc.sections[0].footer._element.iter(base.qn("w:t")):
        if "Milestones 3 and 4" in (text.text or ""):
            text.text = "Gait Multimodal - Milestone 8 Gait Classification   |   page "
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "Leave-one-participant-out gait classification with speed and EMG comparisons"
    doc.core_properties.keywords = "gait stroke machine learning LOSO logistic regression random forest"


def equations():
    row, var, op, num, sub, frac = base.R, base.I, base.O, base.N, base.SUB, base.FR
    x, mean, sd = (sub(var(symbol), var("j")) for symbol in ("x", "μ", "s"))
    score = frac(num(1), row(num(1), op("+"), base.SUP(var("e"), row(op("−"), var("η")))))
    return {
        "E01": row(sub(var("z"), var("j")), op("="), frac(row(x, op("−"), mean), sd),
                   op(","), base.SEP(), var("p"), op("="), score),
        "E02": row(var("BA"), op("="),
                   frac(row(var("sensitivity"), op("+"), var("specificity")), num(2))),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qa-dir", type=Path, required=True)
    args = parser.parse_args()
    base.SOURCE = base.REPORTS / "Milestone8_Gait_Classification_Report.md"
    base.OUTPUT = base.REPORTS / "Milestone8_Gait_Classification_Report.docx"
    base.setup, base.equations = setup, equations
    base.build(args.qa_dir)
