"""Provisional ROI reconstruction; no missing-price imputation or benchmark fitting."""
from pathlib import Path
import argparse
import pandas as pd
import numpy as np

BENCH=[(-3.64,3.99),(-1.57,26.94),(4.84,1.77),(4.51,6.12),(8.04,15.97),(-1.18,5.59),(-2.13,3.68),(-3.34,1.67),(.03,11.24),(1.29,.91),(-18.65,7.14),(-9.06,1.45)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path('data/processed'));p.add_argument('--output',type=Path,default=Path('results/roi'));p.add_argument('--co2-eur-t',type=float,default=None,help='Explicit hypothetical CO2 price; not a verified source value');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 db=pd.read_csv(a.input/'plant_database.csv').set_index('plant_id'); m=pd.read_csv(a.input/'material_utility_matrix_published.csv',index_col=0); prices=pd.read_csv(a.input/'market_prices_candidate.csv',index_col=0,parse_dates=True).reindex(columns=m.index); assert list(m.columns)==list(db.index)
 if a.co2_eur_t is not None: prices['CO2']=a.co2_eur_t/1000
 prices['Polypropylene']*=.75; prices['Polyethylene']*=.4
 energy=['LLPS','LPS','MPS','HPS','Electricity']; summary=[]; allseries=[]
 for basis in ['published','workbook']:
  capacity=db['published_capacity_kt_month' if basis=='published' else 'capacity_kt_month']; capex=db['published_capex_MEUR' if basis=='published' else 'capex_MEUR']; fixed=db.fixed_opex_MEUR_y; dep=db.depreciation_MEUR_y
  for units,factor in [('literal_GJ_per_kt',1e-6),('hypothesis_GJ_per_t',1e-3)]:
   # mass: kt * EUR/kg = MEUR; energy: GJ * EUR/GJ / 1e6 = MEUR
   pp=prices.copy(); pp[energy]=pp[energy]*factor; pp['Electricity']/=3.6
   series={}
   for i,plant in enumerate(db.index):
    flow=m[plant]*capacity[plant]; active=flow[flow!=0]; contribution=pp[active.index].mul(active,axis=1); gross=contribution.sum(axis=1,min_count=len(active)); profit=gross-(fixed[plant]+dep[plant])/12; roi=100*profit/capex[plant]; series[plant]=roi
    for period,mask in [('all',np.ones(len(roi),dtype=bool)),('exclude_2021',roi.index.year!=2021)]:
     r=roi[mask]; summary.append(dict(basis=basis,energy_basis=units,period=period,plant_id=plant,months=r.count(),mean_roi=r.mean(),risk=r.std(ddof=1),published_mean=BENCH[i][0],published_risk=BENCH[i][1],mean_error=r.mean()-BENCH[i][0],risk_error=r.std(ddof=1)-BENCH[i][1]))
    allseries.append(pd.DataFrame(dict(month=roi.index,basis=basis,energy_basis=units,plant_id=plant,gross_value_MEUR_month=gross.values,profit_MEUR_month=profit.values,roi_pct=roi.values)))
   r=pd.DataFrame(series);r.corr(min_periods=2).to_csv(a.output/f'correlation_pairwise_{basis}_{units}.csv');r.dropna(axis=1,how='all').dropna().cov().to_csv(a.output/f'covariance_aligned_{basis}_{units}.csv')
 s=pd.DataFrame(summary);s.to_csv(a.output/'roi_diagnostics.csv',index=False);pd.concat(allseries).to_csv(a.output/'roi_time_series.csv',index=False)
 print('=== PROVISIONAL ROI RECONSTRUCTION ===');print(s.query("basis=='workbook' and energy_basis=='hypothesis_GJ_per_t' and period=='all'") [['plant_id','months','mean_roi','risk','published_mean','published_risk']].round(3).to_string(index=False));print('CO2 price scenario EUR/t:',a.co2_eur_t);print('NOTE: Candidate mappings retained; no missing values filled; energy units tested as separate hypotheses, not validated. Published capacity/capital case retains workbook fixed costs and depreciation; MTBE is mixed-basis sensitivity only. Pairwise correlation is diagnostic, not optimization-ready.');print('Output:',a.output.resolve())
if __name__=='__main__':main()
