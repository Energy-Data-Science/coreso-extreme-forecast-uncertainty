"""Recompute conformal forecasts, adjustments, metrics and116 ramp periods."""
from pathlib import Path
import sys,json,hashlib
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from coreso_uncertainty.conformal import rolling_point_intervals,weather_conditional_adjustment
from coreso_uncertainty.ramps import minmax_events,mask_events

def load(name):
    f=pd.read_csv(ROOT/'data'/name);f.index=pd.to_datetime(f.pop('timestamp_utc'),utc=True)
    return f.sort_index()

def score(g):
    y=g.actual;l=g.lo;u=g.hi
    return dict(n=len(g),PICP=y.between(l,u).mean(),MPIW_mw=(u-l).mean(),
                MAE_mw=(g.pred-y).abs().mean(),
                interval_score80=((u-l)+10*((l-y).clip(lower=0)+(y-u).clip(lower=0))).mean())

def main():
    out=ROOT/'results';out.mkdir(exist_ok=True)
    manifest=json.loads((ROOT/'data/SHA256SUMS.json').read_text())
    for name,digest in manifest.items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    history=load('elia_reference.csv.gz');own=load('model_forecasts.csv.gz')
    families={name:g.copy() for name,g in own.groupby('family')}
    for frame in families.values():frame[['pred','lo','hi']]=frame[['pred','lo','hi']].astype('float32')
    target=next(iter(families.values())).copy();idx=target.index
    # The published Elia bounds and our point-CP use the same Elia point forecast.
    reference=history.reindex(idx)[['actual','pred','lo','hi']].copy()
    for c in ['issue','W','observed_ramp']:reference[c]=target[c]
    cp,audit=rolling_point_intervals(reference,history)
    audit.to_csv(out/'point_cp_calibration_audit.csv',index=False)
    expected=load('expected_elia_point_cp.csv.gz')
    np.testing.assert_allclose(cp[['pred','lo','hi']],expected[['pred','lo','hi']],rtol=0,atol=1e-10)
    families={'Elia point + our conformal interval':cp,**families}
    pieces=[]
    reference['family']='Elia published interval';reference['variant']='Published interval';pieces.append(reference)
    for family,before in families.items():
        before=before.copy();before['family']=family;before['variant']='Before: raw interval'
        after,audit=weather_conditional_adjustment(before);after['variant']='After: W-only separate tails'
        np.testing.assert_array_equal(before.pred,after.pred)
        np.testing.assert_array_equal(before.loc[~before.W,['lo','hi']],after.loc[~before.W,['lo','hi']])
        assert after.lo.le(before.lo+1e-10).all() and after.hi.ge(before.hi-1e-10).all()
        audit.to_csv(out/(family.replace(' ','_')+'_adjustment_audit.csv'),index=False)
        pieces.extend([before,after])
    data=pd.concat(pieces);data.to_csv(out/'reproduced_forecasts.csv.gz',index_label='timestamp_utc',compression='gzip')
    expected_scores=pd.read_csv(ROOT/'data/expected_metrics.csv');rows=[]
    for (family,variant),g in data.groupby(['family','variant'],sort=False):
        pd.testing.assert_index_equal(g.index,idx,check_names=False)
        for subset,take in [('All intervals',np.ones(len(g),dtype=bool)),('Observed ramp periods',g.observed_ramp),('W-flagged forecast risk',g.W)]:
            m=score(g.loc[take]);rows.append(dict(family=family,variant=variant,subset=subset,**m))
            # The CP before baseline had a different legacy variant name.
            v='Our point CP' if family=='Elia point + our conformal interval' and variant.startswith('Before:') else variant
            prev=expected_scores[expected_scores.family.eq(family)&expected_scores.variant.eq(v)&expected_scores.subset.eq(subset)].iloc[0]
            np.testing.assert_allclose([m['PICP']*100,m['MPIW_mw'],m['MAE_mw'],m['interval_score80']],prev[['coverage_pct','mean_width_mw','MAE_mw','interval_score80']].to_numpy(float),rtol=1e-10,atol=1e-8)
    metrics=pd.DataFrame(rows);metrics.to_csv(out/'metrics.csv',index=False)
    # Detect on the surrounding full history to retain complete boundary events.
    actual=history.measured.asfreq('15min');periods,_=minmax_events(actual,history.monitoredcapacity.reindex(actual.index))
    periods=periods[(periods.start_utc>=idx.min())&(periods.end_utc<=idx.max())].copy()
    assert len(periods)==116 and int(mask_events(idx,periods).sum())==1642
    periods.to_csv(out/'ramp_periods.csv',index=False)
    weather=load('weather_power_proxies.csv.gz');details=periods.copy()
    for model in weather:
        support=[]
        for e in periods.itertuples():
            ratios=[(weather.at[e.end_utc+pd.Timedelta(minutes=k),model]-weather.at[e.start_utc+pd.Timedelta(minutes=k),model])*np.sign(e.change_mw)/e.magnitude_mw for k in range(-60,61,15)]
            support.append(max(ratios)>=.5)
        details[model]=support
    support=details[list(weather.columns)].to_numpy(bool);assert support.any(axis=1).sum()==98 and support.all(axis=1).sum()==72
    details.to_csv(out/'weather_support.csv',index=False)
    result=dict(all_passed=True,matched_targets=9508,variants=7,metric_rows=len(metrics),ramp_periods=116,ramp_quarters=1642,weather_supported_n=98,weather_supported_pct=100*98/116,both_weather_models_n=72,all_metrics_match_appendix_source=True,point_CP_bounds_reproduced=True,medians_and_nonW_bounds_unchanged=True)
    (out/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
