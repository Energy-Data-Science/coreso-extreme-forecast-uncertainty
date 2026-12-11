import numpy as np
import pandas as pd
from coreso_uncertainty.conformal import conformal_quantile,point_interval,weather_conditional_adjustment,wind_transition_flag

def test_finite_rank_and_point_unchanged():
    lo,hi,q=point_interval([100,5],np.arange(1,21),np.zeros(20),.8)
    assert q==17 and conformal_quantile(np.arange(1,21),.9)==19
    np.testing.assert_array_equal(lo,[83,0]);np.testing.assert_array_equal(hi,[117,22])
    assert np.isinf(conformal_quantile([1,2,3],.95))

def test_w_adjustment_uses_only_previous_finished_flags():
    t=pd.date_range('2026-01-01',periods=8*96,freq='15min',tz='UTC')
    issue=t.normalize()-pd.Timedelta(hours=6)
    f=pd.DataFrame(dict(actual=200.,pred=100.,lo=80.,hi=120.,W=True,issue=issue),index=t)
    f.loc[f.index.hour==0,'W']=False
    a,audit=weather_conditional_adjustment(f)
    assert a.iloc[:96].hi.eq(120).all()
    assert a.iloc[-1].hi==200
    np.testing.assert_array_equal(a.pred,f.pred)
    np.testing.assert_array_equal(a.loc[~f.W,['lo','hi']],f.loc[~f.W,['lo','hi']])
    altered=f.copy();altered.loc[t>=pd.Timestamp('2026-01-07',tz='UTC'),'actual']=1e9
    b,_=weather_conditional_adjustment(altered)
    np.testing.assert_array_equal(a.loc[t<pd.Timestamp('2026-01-08',tz='UTC'),'hi'],b.loc[t<pd.Timestamp('2026-01-08',tz='UTC'),'hi'])
    valid=audit.last_label_end.notna()
    assert (pd.to_datetime(audit.loc[valid,'last_label_end'],utc=True)<=pd.to_datetime(audit.loc[valid,'cutoff'],utc=True)).all()

def test_W_respects_production_sensitive_range_and_four_elapsed_hours():
    idx=pd.date_range('2026-01-01',periods=17,freq='15min',tz='UTC')
    x=pd.DataFrame(np.tile(np.linspace(6,10,17)[:,None],(1,7)),index=idx)
    assert wind_transition_flag(x).iloc[-1]
    assert not wind_transition_flag(x+10).any()
