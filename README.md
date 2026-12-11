# Coreso: conformal prediction and uncertainty during wind ramps

An offline-reproducible analysis package in [Energy-Data-Science/coreso-extreme-forecast-uncertainty](https://github.com/Energy-Data-Science/coreso-extreme-forecast-uncertainty). It contains two explicitly separate studies:

- **Four Belgian forecasting tasks**: explain the dashboard's conformal prediction code and reproduce a coverage-versus-width chart for load, solar, onshore wind and offshore wind,11October–29November2026.
- **Belgian offshore extremes**: reproduce the late-November presentation appendix's24July–30October2026 ramp, interval and weather-consistency analysis.

## Start here: conformal prediction

Read [`src/coreso_uncertainty/dashboard_conformal.py`](src/coreso_uncertainty/dashboard_conformal.py). It is the dashboard implementation, with only its internal time-utility import changed for this standalone package. Run [`examples/conformal_prediction.py`](examples/conformal_prediction.py) for actual saved Belgian inputs.

```python
bands = conformal_intervals(
    point_forecasts,
    levels=(0.80, 0.90, 0.95),
    window_runs=60,
    min_runs=20,
    reporting_lag_hours=2,
)
```

Within each model/task/horizon bucket, compute previous absolute errors `abs(actual-point)`. Let `n` be their count; the radius is sorted error number `ceil((n+1)*coverage)`. Apply `[max(0, point-radius), point+radius]`. Only earlier fully completed runs are eligible. See [methods](docs/METHODS.md) for calendar/DST, clipping, lag and time-series limitations.

![Four-task conformal performance](results/four_task_conformal_performance.png)

Unlike the old Chronos2 reference illustration, this plot uses the actual saved Timestral/TimesFM3 comparison and current exported metrics. It does not label our constructed TSO-point intervals as Elia-issued probabilistic forecasts.

## Reproduce offline

```sh
python -m venv .venv
. .venv/bin/activate
pip install '.[test]'
pytest -q
python examples/conformal_prediction.py
python scripts/plot_four_tasks.py
python scripts/reproduce.py
python scripts/plot_extremes.py
```

No network, credential, external disk, model download or parent dashboard checkout is required. `plot_four_tasks.py` rebuilds all saved80/90/95% CP bounds before scoring the50-day window. `reproduce.py` verifies frozen input hashes, rebuilds the appendix30-day point CP and weather adjustments, recomputes scores/ramp periods/weather-support counts, and checks them against the original analysis. CSV inputs are gzip compressed. Forecast-instance rows from different issues may overlap in target time.

### Important outputs

- `results/four_task_conformal_performance.{png,pdf,svg}` and `four_task_coverage_width.csv`.
- `results/metrics.csv`: all-period, observed-ramp and forecast-weather-risk appendix scores.
- `results/validation.json`, `four_task_validation.json`: reproduction checks.
- `results/*_audit.csv`: calibration samples, cutoffs and adjustments.
- `results/appendix_*.png`: the presentation source graphics retained for reference.

The two experiments use different calibration protocols and periods. Keep them separate when reporting results. The weather84.5% statement is a weather-consistency screen; it should not be described as a measured causal share.

## Data, sources and publication

See [data provenance](docs/DATA.md), [methods](docs/METHODS.md) and [appendix mapping](docs/APPENDIX.md). Frozen model outputs, regional weather inputs, Elia fields and reference scores are included; the confidential meeting deck, credentials, full foundation-model checkpoints and unrelated dashboard data are excluded. The repository is private for organization review; no public disclosure is implied. Code/data licensing and attribution should be set by the repository maintainers; this package does not assign a new license to third-party inputs.
