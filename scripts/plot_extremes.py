"""Replot appendix metrics and weather support from recomputed results."""
from pathlib import Path
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results';s=pd.read_csv(OUT/'metrics.csv')
plt.rcParams.update({'font.size':14,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
families=[('Elia published interval','Elia: published P10–P90','#78879a','Published interval'),('Elia point + our conformal interval','Elia point + our conformal interval:80%','#bd9546','Before: raw interval'),('Model without TSO input','Our model without TSO','#277dad','Before: raw interval'),('Model with archived TSO input','Our model + available TSO covariates','#d77c3d','Before: raw interval')]
for adjusted,name in [(False,'reproduced_interval_coverage_width'),(True,'reproduced_before_after_adjustment')]:
 fig,axes=plt.subplots(1,2,figsize=(19,8))
 series=families if not adjusted else families[1:]
 for ax,col,title in zip(axes,['PICP','MPIW_mw'],['Interval coverage','Mean interval width']):
  for i,(family,label,color,before) in enumerate(series):
   variants=[before,'After: W-only separate tails'] if adjusted else [before]
   for j,variant in enumerate(variants):
    vals=[s[s.family.eq(family)&s.variant.eq(variant)&s.subset.eq(subset)][col].iloc[0]*(100 if col=='PICP' else 1) for subset in ['All intervals','Observed ramp periods']]
    offset=(i-(len(series)-1)/2)*(.25 if not adjusted else .29)+(j-.5)*.11 if adjusted else (i-1.5)*.18
    bars=ax.bar(np.array([0,1.8])+offset,vals,.105 if adjusted else .165,color=color,alpha=(.42 if adjusted and j==0 else 1),label=label+(':'+(' before' if j==0 else ' after adjustment') if adjusted else ''))
    ax.bar_label(bars,labels=[f'{v:.1f}'+('%' if col=='PICP' else '') for v in vals],padding=4,fontsize=10)
  ax.set_xticks([0,1.8],['All eligible intervals','Ramp periods']);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);ax.set_title(title,loc='left',weight='bold',fontsize=20)
 axes[0].set_ylim(40,103);axes[0].set_ylabel('Coverage (%)');axes[0].axhline(80,ls='--',color='#68717a');axes[1].set_ylabel('Mean width (MW)');axes[1].set_ylim(0,1000 if not adjusted else 780)
 title='Belgian offshore wind: ramp periods; before & after adjustment' if adjusted else 'Belgian offshore wind: interval coverage and width during ramp periods'
 fig.suptitle(title,x=.065,ha='left',fontsize=24,weight='bold');fig.text(.065,.92,'24 July–30 October2026',fontsize=17,color='#536172');fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.52,.88),ncol=3 if adjusted else 4,frameon=False,fontsize=11)
 fig.text(.065,.03,'Identical matched targets; W-only adjustment retains original startup bounds. TSO covariates include only available archived inputs.',fontsize=12,color='#536172');fig.subplots_adjust(left=.065,right=.985,top=.72,bottom=.15,wspace=.22)
 for ext in ['png','pdf']:fig.savefig(OUT/f'{name}.{ext}',dpi=180,bbox_inches='tight')
 plt.close(fig)
w=pd.read_csv(OUT/'weather_support.csv');A=w['AROME 15min'];D=w['ICON-D2 15min'];counts=[int((A&D).sum()),int((A&~D).sum()),int((D&~A).sum()),int((~A&~D).sum())]
fig,ax=plt.subplots(figsize=(13,7));bars=ax.barh(range(4),counts,color=['#2d8b7e','#7eb2a6','#3985b8','#929eaf']);ax.set_yticks(range(4),['Both AROME and ICON-D2','AROME only','ICON-D2 only','Neither']);ax.invert_yaxis();ax.set_xlim(0,90);ax.set_xlabel('Ramp periods');ax.bar_label(bars,labels=[f'{n} ({100*n/len(w):.1f}%)' for n in counts],padding=8);ax.set_title('Belgian offshore wind: weather support for ramp periods',loc='left',weight='bold',fontsize=22,pad=45);fig.text(.32,.865,'24 July–30 October2026',fontsize=16,color='#536172');fig.text(.03,.025,'Retrospective weather consistency:≥50% of net change in the same direction within±1h; not identified causation.',fontsize=11,color='#536172');fig.subplots_adjust(left=.32,right=.98,top=.8,bottom=.15)
for ext in ['png','pdf']:fig.savefig(OUT/f'reproduced_weather_support.{ext}',dpi=180,bbox_inches='tight')
plt.close(fig)
