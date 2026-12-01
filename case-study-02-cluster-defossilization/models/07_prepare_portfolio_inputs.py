"""Published-input preparation: Tables 5/6 and explicit PSD sensitivity.
Not a bottom-up product price or subsidy reconstruction.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import argparse
IDS=[f'F{i:02}' for i in range(1,7)]+[f'A{i:02}' for i in range(1,7)]
MEAN=[-3.68,6.36,4.55,2.56,3.73,1.36,5.79,1.85,9.90,1.67,2.91,6.76]
SD=[4.07,18.14,1.60,3.72,12.40,1.91,3.62,2.05,9.96,1.24,2.63,2.85]
LOW=[[1],[-.63,1],[.47,-.15,1],[-.37,-.24,-.28,1],[.51,-.26,.53,-.10,1],[-.02,.40,.15,-.25,.16,1],[-.41,.41,.49,-.14,.03,.34,1],[-.67,.57,.18,-.02,-.19,.33,.94,1],[.44,.06,.50,-.45,.03,.19,.18,.02,1],[-.84,.74,-.27,.15,-.41,.27,.62,.82,-.20,1],[-.16,.82,.04,-.25,.02,.49,.44,.49,-.27,.69,1],[-.35,.47,.29,.14,-.14,.30,.74,.74,-.37,.63,.51,1]]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--validation',type=Path,default=Path('results/validation'));p.add_argument('--output',type=Path,default=Path('results/portfolio_inputs'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 market=pd.read_csv(a.validation/'published_statistics.csv').set_index('plant_id').loc[IDS];r=pd.read_csv(a.validation/'published_correlation.csv',index_col=0).loc[IDS,IDS].to_numpy();rr=np.zeros((12,12))
 for i,row in enumerate(LOW):rr[i,:i+1]=row;rr[:i+1,i]=row
 recost=pd.DataFrame({'mean_roi_pct':MEAN,'risk_pct':SD},index=pd.Index(IDS,name='plant_id'))
 recost.assign(mean_roi_change_pp=recost.mean_roi_pct-market.mean_roi_pct).to_csv(a.output/'published_recosted_statistics.csv')
 audit=[]
 for name,stats,corr in [('market',market,r),('recosted',recost,rr)]:
  sd=stats.risk_pct.to_numpy();eig,v=np.linalg.eigh(corr);clipped=(v*np.maximum(eig,1e-8))@v.T;d=np.sqrt(np.diag(clipped));fixed=clipped/np.outer(d,d);fixed=(fixed+fixed.T)/2
  for label,c in [('published',corr),('psd_sensitivity',fixed)]:
   cov=c*np.outer(sd,sd);pd.DataFrame(c,index=IDS,columns=IDS).to_csv(a.output/f'{name}_{label}_correlation.csv');pd.DataFrame(cov,index=IDS,columns=IDS).to_csv(a.output/f'{name}_{label}_covariance.csv');audit.append(dict(case=name,matrix=label,min_corr_eigenvalue=np.linalg.eigvalsh(c).min(),min_cov_eigenvalue=np.linalg.eigvalsh(cov).min(),frobenius_change=np.linalg.norm(c-corr),max_entry_change=np.max(np.abs(c-corr))))
  stats.to_csv(a.output/f'{name}_statistics.csv')
 result=pd.DataFrame(audit);result.to_csv(a.output/'matrix_diagnostics.csv',index=False);print('=== PUBLISHED PORTFOLIO INPUTS ===');print(result.round(8).to_string(index=False));print('NOTE: Tables 5/6 transcribed; 2021 excluded in published recosted statistics. PSD sensitivity uses eigenvalue clipping and diagonal renormalization; not author data or nearest-correlation claim. No product prices or subsidies reconstructed.');print('Output:',a.output.resolve())
if __name__=='__main__':main()
