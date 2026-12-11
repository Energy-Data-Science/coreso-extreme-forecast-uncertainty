# Frozen data provenance

`data/SHA256SUMS.json` records every bundled input's SHA256. These are frozen study snapshots, not a live feed.

| File | Meaning |
| --- | --- |
| `belgium_dashboard_conformal_snapshot.csv.gz` | Belgian hourly published forecast instances and saved80/90/95% conformal bounds; model subsetTSO/Timestral/TimesFM3/Chronos2; all available history2September–30November2026 retained for calibration |
| `dashboard_coverage_width_summary.csv` | Original eight scores for the50-day four-task comparison |
| `dashboard_matched_runs.csv` | Original task-specific shared run dates |
| `dashboard_methodology.json` | Frozen model selection and scope from the original export |
| `elia_reference.csv.gz` | Elia ODS031 federal offshore generation and18h day-ahead point/P10/P90,20June–17November2026; raw and zero-clipped actuals retained |
| `model_forecasts.csv.gz` | Raw matched TimesFM3 without/with available archived TSO covariates; originalfloat32 forecast precision restored during reproduction |
| `expected_elia_point_cp.csv.gz` | Original30-day point-CP bounds to independently check reproduction |
| `weather_risk_flags.csv` | Frozen W flags and issue identifiers, derived from blended seven-point forecast winds |
| `weather_power_proxies.csv.gz` | Independent AROME/ICON-D2 empirical wind-to-power proxy series |
| `regional_wind_speeds.csv.gz` | Seven-point regional cubic-mean80m speeds, two models; source inputs for the empirical curves |
| `weather_curve_actuals.csv.gz` | Elia measured generation used for the pre-July empirical power curves, including negative measured estimates |
| `expected_ramp_periods.csv`, `expected_weather_support.csv`, `expected_metrics.csv` | Original analysis outputs used as regression references, not substituted for recomputation |
| `available_TSO_input_audit.csv` | Research issue/input availability audit; local absolute source paths reduced to snapshot basenames |

Public upstream sources: [Elia ODS031](https://opendata.elia.be/explore/dataset/ods031/), [Open-Meteo Historical Forecast API](https://open-meteo.com/en/docs/historical-forecast-api). The original larger dashboard export uses archived ENTSO-E/TSO actual/forecast data and model outputs; inclusion here does not certify publication/revision vintages. Native Elia probabilistic bounds are not mixed with hourly dashboard targets by averaging marginal quantiles.

Private source deck:24November2026 project update, appendix slides148–151. The deck is not distributed with this package. Source graphics and derived analysis datasets are included separately. Maintainers should retain appropriate upstream attribution and specify redistribution terms when publishing.
