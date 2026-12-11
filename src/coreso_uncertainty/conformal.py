"""Readable conformal primitives used by the frozen Belgian offshore study.

These are empirical rolling time-series intervals. Finite-sample ranks alone do
not guarantee future or conditional coverage for dependent, changing wind errors.
"""
from math import ceil
import numpy as np
import pandas as pd


def conformal_quantile(scores, coverage):
    """Finite-sample rank ceil((n+1)*coverage), with the mass at +infinity."""
    if not 0 < coverage < 1:
        raise ValueError('coverage must lie strictly between zero and one')
    values = np.asarray(scores, dtype=float)
    values = values[np.isfinite(values)]
    if not len(values):
        raise ValueError('no finite calibration scores')
    rank = ceil((len(values) + 1) * coverage)
    return float(np.sort(values)[rank - 1]) if rank <= len(values) else float('inf')


def point_interval(point_forecast, past_actual, past_point_forecast, coverage=0.8):
    """Symmetric conformal interval around a fixed, unchanged point forecast."""
    scores = np.abs(np.asarray(past_actual) - np.asarray(past_point_forecast))
    radius = conformal_quantile(scores, coverage)
    point = np.asarray(point_forecast, dtype=float)
    return np.maximum(0, point - radius), point + radius, radius


def quantile_interval(lower, median, upper, past_lower, past_upper, past_actual,
                      coverage=0.8):
    """CQR primitive for native quantiles; distinct from the point baseline.

The configurable runner uses separate configuration/horizon histories, normally
60d. This primitive is supplied for explanation; the appendix own-model 'before'
series are RAW P10/P90, not newly recalibrated 60d CQR intervals.
"""
    scores = np.maximum(np.asarray(past_lower) - np.asarray(past_actual),
                        np.asarray(past_actual) - np.asarray(past_upper))
    adjustment = conformal_quantile(scores, coverage)
    lo = np.maximum(0, np.minimum(np.asarray(lower) - adjustment, median))
    hi = np.maximum(np.asarray(upper) + adjustment, median)
    return lo, hi, adjustment


def rolling_point_intervals(targets, history, days=30, lag_hours=2, coverage=0.8):
    """Reproduce the appendix's Elia point + OUR conformal intervals.

Frames have UTC target-time index and actual/pred columns. Targets also contain
issue, the preceding research forecast issue. A label becomes eligible only
when its quarter-hour has ended plus the assumed publication lag.
"""
    result = targets.copy()
    audit = []
    for issue, group in targets.groupby(pd.to_datetime(targets.issue, utc=True)):
        cutoff = issue - pd.Timedelta(hours=lag_hours)
        start = cutoff - pd.Timedelta(days=days)
        eligible = history.loc[(history.index >= start) &
                               (history.index + pd.Timedelta(minutes=15) <= cutoff)]
        eligible = eligible.dropna(subset=['actual', 'pred'])
        if history.index.min() > start or len(eligible) < .9 * days * 96:
            raise ValueError(f'insufficient full {days}-day history at {issue}')
        lo, hi, radius = point_interval(group.pred, eligible.actual,
                                       eligible.pred, coverage)
        result.loc[group.index, 'lo'] = lo
        result.loc[group.index, 'hi'] = hi
        audit.append(dict(issue=str(issue),cutoff=str(cutoff),samples=len(eligible),
                          last_label_end=str(eligible.index.max()+pd.Timedelta(minutes=15)),
                          radius_mw=radius))
    return result, pd.DataFrame(audit)


def weather_conditional_adjustment(base, days=30, lag_hours=2,
                                   minimum_samples=96, minimum_dates=3):
    """Expansion-only adjustment using PREVIOUS W-flagged errors, per tail.

W is a forecast-weather flag, never an observed-ramp gate. At nominal80%, each
one-sided tail uses the90th empirical conformal percentile. Original intervals
are retained when earlier W history is insufficient. Every point is unchanged.
"""
    result = base.copy()
    result['status'] = 'unflagged unchanged'
    origins = pd.to_datetime(base.issue, utc=True)
    audit = []
    for issue, group in base.groupby(origins):
        cutoff = issue - pd.Timedelta(hours=lag_hours)
        eligible = base.loc[base.W & (origins < issue) &
                            (base.index + pd.Timedelta(minutes=15) <= cutoff) &
                            (base.index >= cutoff-pd.Timedelta(days=days))]
        date_count = eligible.index.tz_convert('Europe/Brussels').normalize().nunique()
        ready = len(eligible) >= minimum_samples and date_count >= minimum_dates
        lower_expansion = upper_expansion = 0.
        if ready:
            lower_expansion = max(0., conformal_quantile(eligible.lo-eligible.actual, .9))
            upper_expansion = max(0., conformal_quantile(eligible.actual-eligible.hi, .9))
        flagged = group.index[group.W]
        result.loc[flagged, 'lo'] = (group.loc[flagged,'lo']-lower_expansion).clip(lower=0)
        result.loc[flagged, 'hi'] = group.loc[flagged,'hi']+upper_expansion
        result.loc[flagged,'status'] = 'ready' if ready else 'startup: original unchanged'
        audit.append(dict(issue=str(issue),samples=len(eligible),dates=date_count,
                          ready=ready,flagged_targets=len(flagged),
                          lower_expansion_mw=lower_expansion,upper_expansion_mw=upper_expansion,
                          last_label_end=str(eligible.index.max()+pd.Timedelta(minutes=15)) if len(eligible) else None,
                          cutoff=str(cutoff)))
    return result, pd.DataFrame(audit)


def wind_transition_flag(blended_wind_at_points):
    """W: median pointwise trailing4h range of winds clipped to6–12m/s >3m/s.

Input is quarter-hour blended forecast wind, with enough forecast bridge before
D+1. A separate trailing window is evaluated within EACH forecast issue.
"""
    bounded = blended_wind_at_points.clip(lower=6, upper=12)
    window = bounded.rolling('4h',min_periods=17,closed='both')
    return (window.max()-window.min()).median(axis=1).gt(3)
