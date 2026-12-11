"""Sliding min-max detector and same-direction overlap consolidation."""
import numpy as np
import pandas as pd

def minmax_events(y,capacity,*,hours=3,fraction=.3):
    """Return windows' extrema and merged same-direction event episodes.

    A 3h elapsed window contains 13 quarter-hour observations (12 changes).
    Tied extrema use the closest ordered pair in each available direction, so
    a flat plateau does not artificially extend a sudden change backwards.
    Windows containing missing values are not used; missing spans cannot bridge.
    """
    assert y.index.is_monotonic_increasing and y.index.is_unique
    assert y.index.to_series().diff().dropna().eq(pd.Timedelta(minutes=15)).all()
    cap=capacity.reindex(y.index) if isinstance(capacity,pd.Series) else pd.Series(capacity,index=y.index)
    z=(y/cap).to_numpy();a=y.to_numpy();steps=int(hours*4);candidates=[]
    for end in range(steps,len(z)):
        start=end-steps;v=z[start:end+1]
        if not np.isfinite(v).all() or v.max()-v.min()<fraction:continue
        lows=np.flatnonzero(v==v.min())+start;highs=np.flatnonzero(v==v.max())+start
        for direction in [1,-1]:
            pairs=[(int(lo),int(hi)) if direction==1 else (int(hi),int(lo)) for lo in lows for hi in highs if (hi-lo)*direction>0]
            if not pairs:continue
            i,j=min(pairs,key=lambda pair:(pair[1]-pair[0],pair[0]))
            candidates.append((i,j,direction))
    candidates=sorted(set(candidates));merged=[]
    for direction in [-1,1]:
        runs=[]
        for start,end,sign in candidates:
            if sign!=direction:continue
            if runs and start<=runs[-1][1]:runs[-1][1]=max(runs[-1][1],end);runs[-1][2]+=1
            else:runs.append([start,end,1])
        for start,end,n in runs:
            delta=a[end]-a[start]
            merged.append(dict(start_pos=start,end_pos=end,start_utc=y.index[start],end_utc=y.index[end],direction='Up' if direction==1 else 'Down',duration_hours=(end-start)/4,change_mw=delta,magnitude_mw=abs(delta),normalized_change=float(z[end]-z[start]),average_rate_mw_per_hour=delta/((end-start)/4),qualifying_extrema_pairs=n,window_hours=hours,threshold_capacity_fraction=fraction))
    columns=['start_pos','end_pos','start_utc','end_utc','direction','duration_hours','change_mw','magnitude_mw','normalized_change','average_rate_mw_per_hour','qualifying_extrema_pairs','window_hours','threshold_capacity_fraction']
    return pd.DataFrame(merged,columns=columns).sort_values(['start_utc','end_utc']).reset_index(drop=True),pd.DataFrame(candidates,columns=['start_pos','end_pos','direction_sign'])


def mask_events(index,events):
    # Every sample after the initial baseline through the episode end, inclusive.
    mask=pd.Series(False,index=index)
    for e in events.itertuples():mask|=(index>e.start_utc)&(index<=e.end_utc)
    return mask

