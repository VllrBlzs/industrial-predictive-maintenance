import sys
from pathlib import Path

from benchmarks.evaluate_scenarios import (
    main as evaluate_main,
)
from benchmarks.generate_scenarios import (
    main as generate_main,
)
from tkinter.tix import Select


PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)


def test_benchmark_artifacts_use_lf_line_endings(
    tmp_path,
    monkeypatch,
):
    events_path = (
        tmp_path
        / "scenario_events.csv"
    )
    output_dir = (
        tmp_path
        / "results"
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "generate_scenarios.py",
            "--output",
            str(events_path),
            "--runs-per-synthetic-scenario",
            "20",
            "--steps-per-run",
            "20",
            "--seed",
            "42",
        ],
    )
    generate_main()

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate_scenarios.py",
            "--events-path",
            str(events_path),
            "--model-path",
            str(
                PROJECT_ROOT
                / "models"
                / "random_forest_model.joblib"
            ),
            "--output-dir",
            str(output_dir),
            "--model-source-label",
            "line-ending regression test",
        ],
    )
    evaluate_main()

    artifact_paths = [
        events_path,
        output_dir / "event_predictions.csv",
        output_dir / "scenario_metrics.csv",
        output_dir / "run_metrics.csv",
        output_dir / "failure_mode_metrics.csv",
        output_dir / "benchmark_metadata.json",
        output_dir / "decision_summary.md",
    ]

    for artifact_path in artifact_paths:
        content = artifact_path.read_bytes()

        assert b"\r" not in content
        assert content.endswith(b"\n")