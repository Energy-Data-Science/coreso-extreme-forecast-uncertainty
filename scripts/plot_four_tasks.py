"""Regenerate stored dashboard CP bounds and plot matched four-task scores."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from coreso_uncertainty.dashboard_conformal import conformal_intervals
from coreso_uncertainty.time_utils import forecast_delivery_grid
TASKS={'load':('Load','o','timestral_online','Timestral'),'solar':('Solar','s','timestral_online','Timestral'),'wind_onshore':('Onshore wind','^','timestral_online','Timestral'),'wind_offshore':('Offshore wind','D','timesfm3_online','TimesFM3')}

def main():
    out=ROOT/'results';raw=pd.read_csv(ROOT/'data/belgium_dashboard_conformal_snapshot.csv.gz');raw.timestamp=pd.to_datetime(raw.timestamp,utc=True)
    recalculated=conformal_intervals(raw)
    keys=['zone','target','model','run_date','timestamp'];old=raw.set_index(keys).sort_index();new=recalculated.set_index(keys).sort_index()
    for c in ['lower_80','upper_80','lower_90','upper_90','lower_95','upper_95']:
        np.testing.assert_allclose(new[c],old[c],rtol=1e-10,atol=1e-7,equal_nan=True)
    assert np.array_equal(new.calibration_runs,old.calibration_runs)
    rows=[];matched=[]
    for task,(title,marker,best,label) in TASKS.items():
        groups={}
        p=recalculated[recalculated.target.eq(task)&recalculated.model.isin(['tso_reference',best])&recalculated.run_date.between('2026-10-11','2026-11-29')]
        for (model,day),g in p.groupby(['model','run_date']):
            idx=forecast_delivery_grid(day)
            if len(g)==len(idx) and set(g.timestamp)==set(idx) and np.isfinite(g[['actual_mw','forecast_mw','lower_80','upper_80']]).all().all():groups[(model,day)]=g.set_index('timestamp').sort_index()
        days=[]
        for day in sorted(p.run_date.unique()):
            if all((model,day) in groups for model in ['tso_reference',best]) and np.allclose(groups[(best,day)].actual_mw,groups[('tso_reference',day)].actual_mw,rtol=1e-6,atol=1e-6):days.append(day)
        for model in ['tso_reference',best]:
            g=pd.concat([groups[(model,day)] for day in days]);y=g.actual_mw;lo=g.lower_80;hi=g.upper_80
            rows.append(dict(target=task,task=title,model=model,model_label='TSO' if model=='tso_reference' else label,PICP=y.between(lo,hi).mean(),MPIW_mw=(hi-lo).mean(),runs=len(days),hours=len(g),first_run=min(days),last_run=max(days),interval_score80=((hi-lo)+10*((lo-y).clip(lower=0)+(y-hi).clip(lower=0))).mean()))
        matched.extend(dict(target=task,run_date=day) for day in days)
    s=pd.DataFrame(rows);s.to_csv(out/'four_task_coverage_width.csv',index=False);pd.DataFrame(matched).to_csv(out/'four_task_matched_runs.csv',index=False)
    expected=pd.read_csv(ROOT/'data/dashboard_coverage_width_summary.csv')
    for r in s.itertuples():
        e=expected[expected.target.eq(r.target)&expected.model.eq(r.model)].iloc[0];np.testing.assert_allclose([r.PICP,r.MPIW_mw,r.interval_score80],[e.coverage,e.mean_width_mw,e.winkler_mw],rtol=1e-10,atol=1e-7)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':15,'axes.spines.top':False,'axes.spines.right':False})
    fig,ax=plt.subplots(figsize=(16,9.5));colors={'TSO':'#287fb5','TSFM':'#159c7a'};ax.grid(alpha=.18);ax.set_axisbelow(True);ax.axhline(.8,color='#68717a',ls='--',lw=1.5)
    pos={'load':[(790,.735),(675,.88)],'solar':[(480,.925),(425,.875)],'wind_onshore':[(220,.744),(205,.858)],'wind_offshore':[(520,.765),(485,.834)]}
    for task,(title,marker,best,label) in TASKS.items():
        a=s[s.target.eq(task)&s.model.eq('tso_reference')].iloc[0];b=s[s.target.eq(task)&s.model.eq(best)].iloc[0]
        ax.annotate('',xy=(b.MPIW_mw,b.PICP),xytext=(a.MPIW_mw,a.PICP),arrowprops=dict(arrowstyle='->',color='#8c9ba5',lw=1.6,linestyle='--'))
        for i,(r,key) in enumerate([(a,'TSO'),(b,'TSFM')]):
            c=colors[key];ax.scatter(r.MPIW_mw,r.PICP,marker=marker,s=180,color=c,edgecolor='white',linewidth=1.5,zorder=5)
            text=f'{title}: '+('TSO + conformal' if key=='TSO' else label+' + conformal')+f'\nPICP {r.PICP:.3f}; MPIW {r.MPIW_mw:.0f} MW'
            ax.annotate(text,xy=(r.MPIW_mw,r.PICP),xytext=pos[task][i],fontsize=12,weight='bold',color=c,bbox=dict(boxstyle='round,pad=.4',fc='white',ec=c,lw=1.2),arrowprops=dict(arrowstyle='-',color=c,lw=1),zorder=6)
    ax.set_xlim(190,955);ax.set_ylim(.72,.955);ax.set_xlabel('Mean prediction interval width: MPIW (MW)',fontsize=18);ax.set_ylabel('Prediction interval coverage probability: PICP',fontsize=18)
    fig.suptitle('Belgian forecast uncertainty: conformal interval performance',x=.08,ha='left',fontsize=25,weight='bold',y=.99);fig.text(.08,.935,'11 October–29 November 2026',fontsize=17,color='#536172')
    fig.legend(handles=[Line2D([],[],marker='o',color=c,lw=0,markersize=11,label=label) for c,label in [(colors['TSO'],'TSO point forecast + conformal'),(colors['TSFM'],'Selected TSFM + weather + TSO + conformal')]],loc='upper center',bbox_to_anchor=(.52,.91),ncol=2,frameon=False,fontsize=15)
    fig.legend(handles=[Line2D([],[],marker=marker,color='#3f4852',lw=0,markersize=10,label=title) for title,marker,_,_ in TASKS.values()],loc='lower center',bbox_to_anchor=(.52,.06),ncol=4,frameon=False,fontsize=15)
    fig.text(.08,.035,'80% intervals; coverage closer to 0.80 and narrower width are desirable. Each task uses matched complete runs.',fontsize=11,color='#536172')
    fig.text(.08,.013,'TSFM selection uses MAE over this same window: descriptive, not a held-out ranking. Official Elia intervals are not shown.',fontsize=11,color='#536172')
    fig.subplots_adjust(left=.08,right=.985,top=.81,bottom=.18)
    for ext in ['png','pdf','svg']:fig.savefig(out/f'four_task_conformal_performance.{ext}',dpi=180,bbox_inches='tight',facecolor='white')
    (out/'four_task_validation.json').write_text(json.dumps(dict(all_passed=True,all_saved_CP_bounds_80_90_95_reproduced=True,calibration_runs_exact=True,all_eight_scores_match_saved_export=True,period=['2026-10-11','2026-11-29'],calibration='per model/zone/task; latest60 complete eligible runs; minimum20; six-hour horizon buckets; whole-run label lag2h; clipped at zero',official_TSO_intervals_included=False),indent=2));print(s.to_string(index=False))
if __name__=='__main__':main()
