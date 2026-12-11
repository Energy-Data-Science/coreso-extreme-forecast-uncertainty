"""Run from the repository root after installing the package."""
from pathlib import Path
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from coreso_uncertainty.dashboard_conformal import conformal_intervals

stored = pd.read_csv(ROOT/'data/belgium_dashboard_conformal_snapshot.csv.gz')
point_forecasts = stored[
    stored.target.eq('wind_offshore') & stored.model.eq('tso_reference')
]
# Input columns: zone, target, model, run_date, timestamp, model_label,
# forecast_mw, actual_mw. Every run must have its full DST-aware hourly grid.
bands = conformal_intervals(
    point_forecasts,
    levels=(0.80, 0.90, 0.95),
    window_runs=60,
    min_runs=20,
    reporting_lag_hours=2,
)
print(bands.loc[bands.run_date.eq('2026-11-15'),
               ['timestamp','forecast_mw','lower_80','upper_80','calibration_runs']].head())
