"""Build a deterministic mixed benchmark for the existing failure model."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "ai4i2020.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "benchmarks" / "data" / "scenario_events.csv"

DEFAULT_RUNS_PER_SYNTHETIC_SCENARIO = 20
DEFAULT_STEPS_PER_RUN = 20
DEFAULT_SEED = 42
HOLDOUT_RANDOM_STATE = 42

HDF_GAP_THRESHOLD_K = 8.6
HDF_SPEED_THRESHOLD_RPM = 1380.0

MODEL_FEATURES = [
    "Type",
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
FAILURE_MODE_COLUMNS = ["TWF", "HDF", "PWF", "OSF", "RNF"]

SCENARIO_TYPES = (
    "mixed_failure_holdout",
    "slow_process_drift",
    "sensor_noise",
)


def _event_row(
    *,
    scenario_id: str,
    scenario_type: str,
    run_number: int,
    timestep: int,
    sample_interval_minutes: int,
    source: str,
    source_row_id: int,
    failure_mode: str,
    product_type: str,
    air_temperature: float,
    process_temperature: float,
    rotational_speed: float,
    torque: float,
    tool_wear: float,
    physical_temperature_gap: float,
    actual_failure: int,
    degradation_active: int,
    sensor_noise_active: int,
) -> dict[str, object]:
    observed_gap = process_temperature - air_temperature

    return {
        "scenario_id": scenario_id,
        "scenario_type": scenario_type,
        "run_number": run_number,
        "timestep": timestep,
        "sample_interval_minutes": sample_interval_minutes,
        "source": source,
        "source_row_id": source_row_id,
        "failure_mode": failure_mode,
        "Type": product_type,
        "Air temperature [K]": round(air_temperature, 4),
        "Process temperature [K]": round(process_temperature, 4),
        "Rotational speed [rpm]": round(rotational_speed, 4),
        "Torque [Nm]": round(torque, 4),
        "Tool wear [min]": round(tool_wear, 4),
        "physical_temperature_gap [K]": round(
            physical_temperature_gap,
            4,
        ),
        "observed_temperature_gap [K]": round(observed_gap, 4),
        "actual_failure": actual_failure,
        "degradation_active": degradation_active,
        "sensor_noise_active": sensor_noise_active,
        "engineering_threshold_alert": int(
            observed_gap < HDF_GAP_THRESHOLD_K
        ),
    }


def _mixed_failure_holdout() -> list[dict[str, object]]:
    """Reproduce the original 20% stratified test split as snapshot events."""

    data = pd.read_csv(DATA_PATH)
    _, test_indices = train_test_split(
        data.index,
        test_size=0.20,
        stratify=data["Machine failure"],
        random_state=HOLDOUT_RANDOM_STATE,
    )
    holdout = data.loc[sorted(test_indices)]

    rows: list[dict[str, object]] = []
    for run_number, (_, source_row) in enumerate(holdout.iterrows(), start=1):
        active_modes = [
            mode
            for mode in FAILURE_MODE_COLUMNS
            if int(source_row[mode]) == 1
        ]
        actual_failure = int(source_row["Machine failure"])
        if active_modes:
            failure_mode = "+".join(active_modes)
        elif actual_failure:
            failure_mode = "unclassified_failure"
        else:
            failure_mode = "none"

        air_temperature = float(source_row["Air temperature [K]"])
        process_temperature = float(source_row["Process temperature [K]"])

        rows.append(
            _event_row(
                scenario_id=f"mixed_failure_holdout-{int(source_row['UDI']):05d}",
                scenario_type="mixed_failure_holdout",
                run_number=run_number,
                timestep=0,
                sample_interval_minutes=0,
                source="ai4i_holdout",
                source_row_id=int(source_row["UDI"]),
                failure_mode=failure_mode,
                product_type=str(source_row["Type"]),
                air_temperature=air_temperature,
                process_temperature=process_temperature,
                rotational_speed=float(source_row["Rotational speed [rpm]"]),
                torque=float(source_row["Torque [Nm]"]),
                tool_wear=float(source_row["Tool wear [min]"]),
                physical_temperature_gap=(
                    process_temperature - air_temperature
                ),
                actual_failure=actual_failure,
                degradation_active=0,
                sensor_noise_active=0,
            )
        )

    return rows


def _slow_process_drift(
    *,
    rng: np.random.Generator,
    run_number: int,
    steps_per_run: int,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    air_offset = rng.normal(0.0, 0.12)
    speed_offset = rng.normal(0.0, 8.0)
    target_gaps = np.linspace(10.2, 7.8, steps_per_run)

    for timestep, target_gap in enumerate(target_gaps):
        air_temperature = 300.0 + air_offset + rng.normal(0.0, 0.03)
        physical_gap = target_gap + rng.normal(0.0, 0.025)
        process_temperature = air_temperature + physical_gap
        rotational_speed = 1340.0 + speed_offset + rng.normal(0.0, 3.0)
        torque = 48.0 + rng.normal(0.0, 0.6)
        tool_wear = 100.0 + (0.5 * timestep) + rng.normal(0.0, 0.1)

        actual_failure = int(
            physical_gap < HDF_GAP_THRESHOLD_K
            and rotational_speed < HDF_SPEED_THRESHOLD_RPM
        )

        rows.append(
            _event_row(
                scenario_id=f"slow_process_drift-{run_number:03d}",
                scenario_type="slow_process_drift",
                run_number=run_number,
                timestep=timestep,
                sample_interval_minutes=1,
                source="synthetic",
                source_row_id=-1,
                failure_mode="HDF",
                product_type="M",
                air_temperature=air_temperature,
                process_temperature=process_temperature,
                rotational_speed=rotational_speed,
                torque=torque,
                tool_wear=tool_wear,
                physical_temperature_gap=physical_gap,
                actual_failure=actual_failure,
                degradation_active=int(physical_gap < 9.2),
                sensor_noise_active=0,
            )
        )

    return rows


def _sensor_noise(
    *,
    rng: np.random.Generator,
    run_number: int,
    steps_per_run: int,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    candidate_steps = np.arange(2, steps_per_run - 2)
    noise_steps = set(
        int(step)
        for step in rng.choice(candidate_steps, size=3, replace=False)
    )
    air_offset = rng.normal(0.0, 0.1)

    for timestep in range(steps_per_run):
        physical_air_temperature = (
            300.0 + air_offset + rng.normal(0.0, 0.02)
        )
        physical_gap = 10.0 + rng.normal(0.0, 0.02)
        process_temperature = physical_air_temperature + physical_gap
        sensor_noise_active = int(timestep in noise_steps)

        observed_air_temperature = physical_air_temperature
        if sensor_noise_active:
            observed_air_temperature += 2.2 + rng.normal(0.0, 0.05)

        rotational_speed = 1500.0 + rng.normal(0.0, 5.0)
        torque = 40.0 + rng.normal(0.0, 0.5)
        tool_wear = 100.0 + (0.25 * timestep) + rng.normal(0.0, 0.1)

        rows.append(
            _event_row(
                scenario_id=f"sensor_noise-{run_number:03d}",
                scenario_type="sensor_noise",
                run_number=run_number,
                timestep=timestep,
                sample_interval_minutes=1,
                source="synthetic",
                source_row_id=-1,
                failure_mode="none",
                product_type="M",
                air_temperature=observed_air_temperature,
                process_temperature=process_temperature,
                rotational_speed=rotational_speed,
                torque=torque,
                tool_wear=tool_wear,
                physical_temperature_gap=physical_gap,
                actual_failure=0,
                degradation_active=0,
                sensor_noise_active=sensor_noise_active,
            )
        )

    return rows


def generate_scenarios(
    *,
    runs_per_synthetic_scenario: int = (
        DEFAULT_RUNS_PER_SYNTHETIC_SCENARIO
    ),
    steps_per_run: int = DEFAULT_STEPS_PER_RUN,
    seed: int = DEFAULT_SEED,
) -> pd.DataFrame:
    if runs_per_synthetic_scenario < 1:
        raise ValueError("runs_per_synthetic_scenario must be at least 1")
    if steps_per_run < 10:
        raise ValueError("steps_per_run must be at least 10")

    rng = np.random.default_rng(seed)
    rows = _mixed_failure_holdout()

    for generator in (_slow_process_drift, _sensor_noise):
        for run_number in range(1, runs_per_synthetic_scenario + 1):
            rows.extend(
                generator(
                    rng=rng,
                    run_number=run_number,
                    steps_per_run=steps_per_run,
                )
            )

    data = pd.DataFrame(rows)
    onset_by_scenario = (
        data.loc[data["actual_failure"] == 1]
        .groupby("scenario_id")["timestep"]
        .min()
    )
    data["failure_onset_step"] = (
        data["scenario_id"].map(onset_by_scenario).fillna(-1).astype(int)
    )

    return data


def validate_scenarios(
    data: pd.DataFrame,
    *,
    runs_per_synthetic_scenario: int,
    steps_per_run: int,
) -> None:
    expected_rows = (
        2000
        + 2 * runs_per_synthetic_scenario * steps_per_run
    )
    if len(data) != expected_rows:
        raise ValueError(f"Expected {expected_rows} rows, got {len(data)}")
    if data.isna().any().any():
        raise ValueError("Scenario data contains missing values")
    if set(data["scenario_type"].unique()) != set(SCENARIO_TYPES):
        raise ValueError("Scenario types do not match the benchmark design")
    if data.duplicated(["scenario_id", "timestep"]).any():
        raise ValueError("Scenario data contains duplicate event keys")

    mixed = data[data["scenario_type"] == "mixed_failure_holdout"]
    slow = data[data["scenario_type"] == "slow_process_drift"]
    noise = data[data["scenario_type"] == "sensor_noise"]
    expected_synthetic_rows = runs_per_synthetic_scenario * steps_per_run

    if len(mixed) != 2000 or not mixed["timestep"].eq(0).all():
        raise ValueError("Mixed holdout must contain 2,000 snapshot events")
    if mixed["actual_failure"].sum() == 0:
        raise ValueError("Mixed holdout contains no failure events")
    if mixed["actual_failure"].sum() == len(mixed):
        raise ValueError("Mixed holdout contains no normal events")
    if len(slow) != expected_synthetic_rows:
        raise ValueError("Slow-drift event count does not match the design")
    if len(noise) != expected_synthetic_rows:
        raise ValueError("Sensor-noise event count does not match the design")
    if slow.groupby("scenario_id")["actual_failure"].sum().eq(0).any():
        raise ValueError("Each slow-drift run must reach failure onset")
    if noise["actual_failure"].sum() != 0:
        raise ValueError("Sensor-noise runs must remain physically healthy")
    if noise["engineering_threshold_alert"].sum() == 0:
        raise ValueError("Sensor noise must challenge the simple threshold")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the mixed benchmark event table."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--runs-per-synthetic-scenario",
        type=int,
        default=DEFAULT_RUNS_PER_SYNTHETIC_SCENARIO,
    )
    parser.add_argument(
        "--steps-per-run",
        type=int,
        default=DEFAULT_STEPS_PER_RUN,
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    data = generate_scenarios(
        runs_per_synthetic_scenario=(
            args.runs_per_synthetic_scenario
        ),
        steps_per_run=args.steps_per_run,
        seed=args.seed,
    )
    validate_scenarios(
        data,
        runs_per_synthetic_scenario=(
            args.runs_per_synthetic_scenario
        ),
        steps_per_run=args.steps_per_run,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(
        args.output,
        index=False,
        lineterminator="\n",
    )

    print(f"Generated events: {len(data)}")
    print(data.groupby("scenario_type").size().to_string())
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
