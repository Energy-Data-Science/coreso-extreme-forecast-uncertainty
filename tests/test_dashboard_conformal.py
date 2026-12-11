import numpy as np
import pandas as pd
from coreso_uncertainty.dashboard_conformal import conformal_intervals, conformal_radius, interval_diagnostics
from coreso_uncertainty.dashboard_conformal import interval_leaderboard


def forecasts(days=32, model='persistence', error=2.):
    rows = []
    for index, day in enumerate(pd.date_range('2026-07-24', periods=days)):
        for hour, timestamp in enumerate(pd.date_range(day.tz_localize('UTC')+pd.Timedelta(hours=16), periods=30, freq='h')):
            rows.append(dict(run_date=str(day.date()), zone='BE', target='load', model=model,
                             model_label=model, timestamp=timestamp, forecast_mw=100.,
                             actual_mw=100.+(error(index, hour) if callable(error) else error)))
    return pd.DataFrame(rows)


def test_finite_sample_order_statistic():
    assert conformal_radius(np.arange(1, 21), .9) == 19
    assert np.isinf(conformal_radius([1, 2, 3], .95))


def test_no_current_future_or_unfinished_run_leakage():
    original = forecasts()
    bands = conformal_intervals(original)
    days = sorted(original.run_date.unique())
    assert bands[bands.run_date.eq(days[20])].lower_90.isna().all()
    ready = bands[bands.run_date.eq(days[21])]
    assert ready.calibration_runs.eq(20).all()
    assert ready.lower_90.eq(98.).all()
    assert ready.calibration_last_delivery.max()+pd.Timedelta(hours=3) <= ready.timestamp.min()
    altered = original.copy()
    altered.loc[altered.run_date.ge(days[25]), 'actual_mw'] = 1e9
    recalculated = conformal_intervals(altered)
    pd.testing.assert_frame_equal(bands.loc[bands.run_date.le(days[25]), ['lower_90','upper_90']],
                                  recalculated.loc[recalculated.run_date.le(days[25]), ['lower_90','upper_90']])
    altered = original.copy()
    altered.loc[0, 'actual_mw'] = np.nan
    missing = conformal_intervals(altered)
    assert missing[missing.run_date.eq(days[21])].lower_90.isna().all()


def test_models_and_horizon_buckets_calibrate_separately():
    a = forecasts(model='a', error=lambda day, h: h//6+1)
    b = forecasts(model='b', error=50.)
    result = conformal_intervals(pd.concat([a,b], ignore_index=True))
    latest = result[result.run_date.eq(result.run_date.max())]
    np.testing.assert_array_equal(latest[latest.model.eq('a')].upper_90.to_numpy(), np.repeat([101.,102.,103.,104.,105.],6))
    assert latest[latest.model.eq('b')].upper_90.eq(150.).all()


def test_rolling_window_clipping_and_nested_bands():
    frame = forecasts(error=lambda day, h: day+1.)
    result = conformal_intervals(frame, window_runs=3, min_runs=3)
    sample = result[result.run_date.eq(sorted(result.run_date.unique())[10])]
    assert sample.upper_90.eq(109.).all()  # Only runs 6, 7, 8 are eligible.
    assert sample.lower_95.isna().all()  # 18 scores cannot support the corrected 95% rank.
    nested = conformal_intervals(frame).dropna(subset=["lower_95"])
    assert (nested.lower_95 <= nested.lower_90).all()
    assert (nested.lower_90 <= nested.lower_80).all()
    assert (nested.upper_95 >= nested.upper_90).all()
    assert (nested.upper_90 >= nested.upper_80).all()
    frame.forecast_mw = 1.
    clipped = conformal_intervals(frame)
    assert clipped.lower_95.dropna().ge(0).all()


def test_coverage_scores_only_realized_banded_hours():
    result = conformal_intervals(forecasts())
    last = result.run_date.max()
    result.loc[result.run_date.eq(last), 'actual_mw'] = np.nan
    metrics = interval_diagnostics(result)
    assert metrics['Observed coverage (%)'].eq(100.).all()
    assert metrics['Scored hours'].eq(10*30).all()


def test_interval_leaderboard_matches_complete_observed_calibrated_runs():
    a=forecasts(days=5,model='a',error=lambda day,h:100. if h<6 else 0.)
    b=forecasts(days=5,model='b',error=lambda day,h:100. if h<6 else 0.)
    a['lower_80']=90.;a['upper_80']=110.
    b['lower_80']=80.;b['upper_80']=120.
    # One missing interval excludes the entire run for both models.
    a.loc[23,'upper_80']=np.nan
    # Unobserved future outcomes cannot contribute.
    a.loc[a.run_date.eq(a.run_date.max()),'actual_mw']=np.nan
    b.loc[b.run_date.eq(b.run_date.max()),'actual_mw']=np.nan
    result=interval_leaderboard(pd.concat([a,b],ignore_index=True)).set_index('model')
    assert result.coverage_pct.eq(80.).all()
    assert result.scored_runs.eq(3).all() and result.scored_hours.eq(90).all()
    assert result.loc['a','mean_interval_width_mw']==20.
    assert result.loc['b','mean_interval_width_mw']==40.
    np.testing.assert_allclose(result.winkler_score_mw, 200.)
    # A mismatched realized truth excludes that whole run from both models.
    b.loc[b.run_date.eq(sorted(b.run_date.unique())[1]),'actual_mw']+=1.
    result=interval_leaderboard(pd.concat([a,b],ignore_index=True))
    assert result.scored_runs.eq(2).all()


def test_interval_leaderboard_preserves_dst_windows():
    from coreso_uncertainty.time_utils import brussels_cutoff_timestamp
    parts=[]
    for model in ('tso_reference','ensemble_selected'):
        for day,hours in (('2026-03-28',29),('2026-10-24',31)):
            part=pd.DataFrame(dict(zone='BE',target='load',model=model,model_label=model,
                run_date=day,actual_mw=100.,timestamp=pd.date_range(
                    brussels_cutoff_timestamp(pd.Timestamp(day).date()),periods=hours,freq='h')))
            part['lower_80']=0.;part['upper_80']=200.
            parts.append(part)
    result=interval_leaderboard(pd.concat(parts,ignore_index=True))
    assert result.scored_hours.eq(60).all() and result.scored_runs.eq(2).all()
    assert result.coverage_pct.eq(100.).all()

