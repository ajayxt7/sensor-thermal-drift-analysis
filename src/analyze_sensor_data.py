#!/usr/bin/env python3
"""Clean sensor logs and analyze illustrative thermal drift."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import linregress

REQUIRED_COLUMNS = ("time_min", "temperature_c", "voltage_v")


def load_sensor_data(input_path: Path) -> pd.DataFrame:
    """Load and validate the expected CSV columns."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    data = pd.read_csv(input_path)
    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        raise ValueError(f"CSV is missing required column(s): {', '.join(missing)}")

    data = data.loc[:, REQUIRED_COLUMNS].copy()
    for column in REQUIRED_COLUMNS:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.dropna(subset=["time_min"])
    if data.empty:
        raise ValueError("No usable rows found. Check the time_min column.")

    data = data.sort_values("time_min").drop_duplicates("time_min")
    data = data.set_index("time_min")
    data[["temperature_c", "voltage_v"]] = (
        data[["temperature_c", "voltage_v"]]
        .interpolate(method="index", limit_direction="both")
    )
    data = data.dropna(subset=["temperature_c", "voltage_v"])
    if data.empty:
        raise ValueError("No valid temperature/voltage readings remain.")
    return data.reset_index()


def analyze(data: pd.DataFrame, window: int) -> pd.DataFrame:
    """Filter voltage and calculate reference voltage and drift."""
    if window < 1:
        raise ValueError("Filter window must be at least 1.")
    if window % 2 == 0:
        window += 1  # centered odd window keeps the filter symmetric

    result = data.copy()
    result["filtered_voltage_v"] = (
        result["voltage_v"]
        .rolling(window=window, center=True, min_periods=1)
        .median()
    )
    # Illustrative temperature coefficient; replace with sensor calibration data.
    result["reference_voltage_v"] = (
        2.500 - 0.0018 * (result["temperature_c"] - 25.0)
    )
    result["drift_voltage_v"] = (
        result["filtered_voltage_v"] - result["reference_voltage_v"]
    )
    return result


def save_outputs(data: pd.DataFrame, output_dir: Path) -> dict[str, float]:
    """Write CSV, summary and plots; return summary statistics."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_csv = output_dir / "cleaned_sensor_data.csv"
    data.to_csv(output_csv, index=False)

    slope, intercept, r_value, _, _ = linregress(
        data["time_min"], data["drift_voltage_v"]
    )
    stats = {
        "rows": int(len(data)),
        "temperature_min": float(data["temperature_c"].min()),
        "temperature_max": float(data["temperature_c"].max()),
        "mean_filtered_voltage": float(data["filtered_voltage_v"].mean()),
        "mean_drift": float(data["drift_voltage_v"].mean()),
        "drift_slope_per_min": float(slope),
        "r_squared": float(r_value ** 2),
    }

    summary = [
        "SENSOR DATA / THERMAL DRIFT SUMMARY",
        "===================================",
        "Note: Results depend on the illustrative reference model documented in README.md.",
        f"Rows analyzed: {stats['rows']}",
        f"Temperature range (C): {stats['temperature_min']:.3f} to {stats['temperature_max']:.3f}",
        f"Mean filtered voltage (V): {stats['mean_filtered_voltage']:.6f}",
        f"Mean drift (V): {stats['mean_drift']:.6f}",
        f"Linear drift slope (V/min): {stats['drift_slope_per_min']:.8f}",
        f"Linear fit R-squared: {stats['r_squared']:.4f}",
        "",
        "Interpretation: positive drift is above the reference model; negative drift is below it.",
        "This is an educational analysis, not a certified calibration result.",
    ]
    (output_dir / "analysis_summary.txt").write_text(
        "\n".join(summary), encoding="utf-8"
    )

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(data["time_min"], data["voltage_v"], alpha=0.45, label="Raw voltage")
    ax.plot(data["time_min"], data["filtered_voltage_v"], linewidth=2, label="Filtered voltage")
    ax.plot(data["time_min"], data["reference_voltage_v"], linestyle="--", label="Reference model")
    ax.set(title="Sensor voltage: raw, filtered and reference",
           xlabel="Time (minutes)", ylabel="Voltage (V)")
    ax.grid(True, alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "voltage_analysis.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    scatter = ax.scatter(
        data["temperature_c"], data["drift_voltage_v"],
        c=data["time_min"], cmap="viridis", s=24
    )
    ax.set(title="Thermal drift against temperature",
           xlabel="Temperature (°C)", ylabel="Drift (V)")
    ax.grid(True, alpha=0.25)
    fig.colorbar(scatter, ax=ax, label="Time (minutes)")
    fig.tight_layout()
    fig.savefig(output_dir / "thermal_drift.png", dpi=160)
    plt.close(fig)

    return stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clean sensor readings and estimate thermal drift."
    )
    parser.add_argument(
        "--input", type=Path,
        default=Path("data/sample_sensor_readings.csv"),
        help="Path to input CSV."
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("outputs"),
        help="Directory for generated output files."
    )
    parser.add_argument(
        "--window", type=int, default=5,
        help="Rolling-median filter window (even values are rounded up to odd)."
    )
    args = parser.parse_args()

    raw = load_sensor_data(args.input)
    analyzed = analyze(raw, args.window)
    stats = save_outputs(analyzed, args.output_dir)
    print(f"Analysis complete. Processed {stats['rows']} rows.")
    print(f"Mean drift: {stats['mean_drift']:.6f} V")
    print(f"Outputs saved to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
