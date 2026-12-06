"""Run the dataset-free research demonstrations and export a fictional subject report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from gait.demo import (
    EXAMPLE_PROFILES, classify_example, example_features, fusion_example,
    load_release_classifier, subject_report,
)


ROOT = Path(__file__).resolve().parents[1]
DEMO_ERRORS = (OSError, KeyError, ValueError)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True, type=Path, help="new or empty output directory")
    parser.add_argument("--mode", choices=("all", "fusion", "classifier"), default="all")
    parser.add_argument("--profile", choices=EXAMPLE_PROFILES, default=EXAMPLE_PROFILES[0])
    parser.add_argument("--occlusion-s", default=0.8, type=float)
    parser.add_argument("--tau-s", default=0.5, type=float)
    args = parser.parse_args()
    status = {
        lane: {"status": "pending" if args.mode in ("all", lane) else "skipped", "outputs": []}
        for lane in ("fusion", "classifier")
    }
    status_path = args.out_dir / "demo_status.json"
    try:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        if any(args.out_dir.iterdir()):
            parser.error("--out-dir must be new or empty to avoid mixing results from different runs")
        with status_path.open("x", encoding="utf-8") as status_file:
            status_file.write(json.dumps(status, indent=2) + "\n")
    except OSError as error:
        parser.error(str(error))

    if args.mode in ("all", "fusion"):
        try:
            trace, metrics = fusion_example(ROOT / "configs/m9_fusion.yaml", args.occlusion_s, args.tau_s)
        except DEMO_ERRORS as error:
            fallback = "Use the archived conditional comparison in reports/m9_conditional_ablation.csv."
            status["fusion"].update(status="unavailable", reason=str(error), fallback=fallback)
            print(f"Live fusion simulation unavailable. {error}. {fallback}")
        else:
            signals_name = "simulated_fusion_signals.csv"
            metrics_name = "simulated_fusion_metrics.csv"
            trace.fillna("").to_csv(args.out_dir / signals_name, index=False)
            metrics.to_csv(args.out_dir / metrics_name, index=False)
            status["fusion"].update(status="completed", outputs=[signals_name, metrics_name],
                                    occlusion_s=args.occlusion_s, tau_s=args.tau_s, **trace.attrs)
            print(metrics[["method", "common_rmse_deg", "coverage_pct"]].round(3).to_string(index=False))

    if args.mode in ("all", "classifier"):
        try:
            estimator, threshold = load_release_classifier(ROOT / "reports")
            values = example_features(args.profile)
            score, cohort = classify_example(estimator, threshold, values)
        except DEMO_ERRORS as error:
            fallback = "Use the archived fictional report at reports/m11_example_participant.html."
            status["classifier"].update(status="unavailable", reason=str(error), fallback=fallback)
            print(f"Live classification unavailable. {error}. {fallback}")
        else:
            report_name = "example_subject_report.html"
            (args.out_dir / report_name).write_text(
                subject_report(args.profile, values, score, cohort, threshold), encoding="utf-8", newline="\n"
            )
            status["classifier"].update(status="completed", outputs=[report_name], profile=args.profile)
            print(f"Fictional profile: {args.profile}. Assigned study cohort: {cohort}. Stroke score: {score:.3f}.")

    pending_status = status_path.with_suffix(".tmp")
    pending_status.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    pending_status.replace(status_path)
    print(f"Saved demonstration outputs to {args.out_dir.resolve()}")
    return int(any(lane["status"] == "unavailable" for lane in status.values()))


if __name__ == "__main__":
    raise SystemExit(main())
