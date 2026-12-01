"""Validate provisional statistics and test independently motivated row mapping.
No benchmark fitting. Published and diagnostic cases remain separate.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

IDS=[f'F{i:02}' for i in range(1,7)]+[f'A{i:02}' for i in range(1,7)]
MEAN=np.array([-3.64,-1.57,4.84,4.51,8.04,-1.18,-2.13,-3.34,.03,1.29,-18.65,-9.06])
SD=np.array([3.99,26.94,1.77,6.12,15.97,5.59,3.68,1.67,11.24,.91,7.14,1.45])
LOW=[[1],[-.43,1],[.44,-.22,1],[-.35,-.24,-.24,1],[.36,-.18,.68,-.07,1],[-.95,.48,-.56,.30,-.47,1],[-.27,.02,-.28,.55,-.19,.27,1],[-.15,-.03,-.48,.45,-.46,.18,.79,1],[.70,-.30,.15,-.26,-.29,-.60,-.03,.31,1],[-.93,.57,-.28,.21,-.35,.89,.13,.01,-.09,1],[-.96,.54,-.46,.40,-.38,.94,.25,.14,-.15,.93,1],[.58,-.82,.19,.19,.21,-.65,.11,.24,-.12,-.76,-.66,1]]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,default=Path('data/processed'));p.add_argument('--roi',type=Path,default=Path('results/roi'));p.add_argument('--output',type=Path,default=Path('results/validation'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 db=pd.read_csv(a.input/'plant_database.csv').set_index('plant_id').loc[IDS]; m=pd.read_csv(a.input/'material_utility_matrix_published.csv',index_col=0).loc[:,IDS]; prices=pd.read_csv(a.input/'market_prices_candidate.csv',index_col=0,parse_dates=True).reindex(columns=m.index)
 d=pd.read_csv(a.roi/'roi_diagnostics.csv'); d['abs_mean_error']=d.mean_error.abs();d['abs_risk_error']=d.risk_error.abs(); d.groupby(['basis','energy_basis','period']).agg(plants=('mean_roi','count'),mean_MAE_pp=('abs_mean_error','mean'),risk_MAE_pp=('abs_risk_error','mean')).to_csv(a.output/'case_comparison.csv')
 corr=np.zeros((12,12));
 for i,row in enumerate(LOW):
  corr[i,:i+1]=row;corr[:i+1,i]=row
 cov=corr*np.outer(SD,SD); pd.DataFrame(corr,index=IDS,columns=IDS).to_csv(a.output/'published_correlation.csv');pd.DataFrame(cov,index=IDS,columns=IDS).to_csv(a.output/'published_covariance.csv');pd.DataFrame({'plant_id':IDS,'mean_roi_pct':MEAN,'risk_pct':SD}).to_csv(a.output/'published_statistics.csv',index=False)
 print('=== STATISTICAL VALIDATION ===');print('Published correlation minimum eigenvalue:',np.linalg.eigvalsh(corr).min()); print('Published covariance minimum eigenvalue:',np.linalg.eigvalsh(cov).min())
 # Eq. S.7 and Table 1 support naphtha consumption and propylene coproduct;
 # exact reassignment of 0.56643 is a hypothesis, not a verified correction.
 corrected=m.copy(); corrected.loc['Isobutane','F03']=0;corrected.loc['Naphtha','F03']=-3.41606;corrected.loc['Propylene','F03']=.56643
 corrected.to_csv(a.output/'material_matrix_row_mapping_hypothesis.csv')
 pp=prices.copy();pp[['LLPS','LPS','MPS','HPS','Electricity']]*=.001;pp['Electricity']/=3.6
 rows=[]
 for label,mat in [('published_rows',m),('row_mapping_hypothesis',corrected)]:
  flow=mat['F03']*db.loc['F03','capacity_kt_month'];active=flow[flow!=0]; gross=pp[active.index].mul(active,axis=1).sum(axis=1,min_count=len(active));roi=100*(gross-(db.loc['F03','fixed_opex_MEUR_y']+db.loc['F03','depreciation_MEUR_y'])/12)/db.loc['F03','capex_MEUR'];rows.append(dict(case=label,months=roi.count(),mean_roi=roi.mean(),risk=roi.std(),mean_error=roi.mean()-MEAN[2],risk_error=roi.std()-SD[2]))
 r=pd.DataFrame(rows);r.to_csv(a.output/'olefins_row_mapping_test.csv',index=False);print(r.round(4).to_string(index=False));print('NOTE: No CO2 price inferred; no fitted parameters. Rounded published correlation may not be PSD; inspect before optimization. Row mapping remains a hypothesis.');print('Output:',a.output.resolve())
if __name__=='__main__':main()
