# Sensor Data Cleaning & Thermal Drift Analysis Utility

A small, reproducible Python project for cleaning temperature/voltage sensor logs,
reducing isolated measurement noise, estimating thermal drift, and comparing
measurements with a simple reference model.

> **Dataset note:** `data/sample_sensor_readings.csv` is synthetic demonstration
> data generated for this repository. It is not a real laboratory dataset and
> does not represent work performed for any employer or client.

## Features

- Loads sensor readings from CSV (`time_min`, `temperature_c`, `voltage_v`).
- Validates required columns and reports missing/invalid rows.
- Interpolates missing numeric values and applies a rolling-median filter.
- Calculates a simple temperature-based reference voltage model.
- Estimates drift as measured voltage minus reference voltage.
- Exports cleaned data and a summary report.
- Creates plots for raw/cleaned voltage, temperature, and drift.

## Project structure

```text
sensor-thermal-drift-analysis/
├── data/
│   └── sample_sensor_readings.csv
├── outputs/                  # Generated files appear here
├── src/
│   └── analyze_sensor_data.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Requirements

- Python 3.9+
- pandas
- numpy
- scipy
- matplotlib

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run

From the repository root:

```bash
python src/analyze_sensor_data.py --input data/sample_sensor_readings.csv --output-dir outputs
```

The script generates:

- `outputs/cleaned_sensor_data.csv` — cleaned readings and calculated reference/drift.
- `outputs/analysis_summary.txt` — basic statistics and linear drift estimate.
- `outputs/voltage_analysis.png` — raw and filtered voltage with reference.
- `outputs/thermal_drift.png` — drift against time and temperature.

## Method

1. Parse and validate the CSV columns.
2. Convert columns to numeric values; invalid entries become missing values.
3. Interpolate missing values and apply a centered rolling median filter to the
   voltage series to reduce isolated spikes.
4. Use the illustrative reference model:

   `reference_voltage = 2.500 - 0.0018 * (temperature_c - 25)`

5. Calculate drift:

   `drift_voltage = filtered_voltage - reference_voltage`

6. Fit a first-degree polynomial to drift versus time to report an approximate
   drift slope.

The reference model is a configurable example, not a calibrated model for a
specific sensor. For real measurements, replace its coefficients with values
from the sensor datasheet or calibration procedure.

## Example interpretation

A positive drift means the filtered sensor voltage is above the reference
model; a negative drift means it is below. The fitted slope summarizes the
overall trend in the supplied time window. It should not be treated as a
certified calibration result.

## Limitations

- The rolling median is a simple noise-reduction method; filter window size
  affects the result.
- The reference model is intentionally simple and illustrative.
- This project is for learning and portfolio demonstration, not safety-critical
  measurement or production calibration.

## License

MIT — see `LICENSE`.
