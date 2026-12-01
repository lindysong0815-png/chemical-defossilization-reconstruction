"""Published-input weighted-sum NLP reconstruction, equations 1,2,4,9,20-24.
Raw covariance results are diagnostic if the scenario submatrix is indefinite.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize

# IDs, fixed plants, demand coefficients, demand, budget rule, forced MTO
SCENARIOS=[('S1_low',['F03','A01','A06'],[],[1,1,1],53.55,'max',False),('S1_high',['F03','A01','A06'],[],[1,1,1],73.18,'max',False),('S2',['F03','A01','A02'],[],[.78,.25,1],57.08,'max',False),('S3',['F04','F05','A02','A05'],['F04','F05'],None,None,'sum',False),('S4',['F02','F04','A02','A04'],['F02','F04'],None,None,'max',False),('S5',['F01','F03','F06','A02','A01'],['F01','F06'],[-.75,.78,0,1,.25],0,'fixed_plus_max',False),('S5_MTO20',['F01','F03','F06','A02','A01'],['F01','F06'],[-.75,.78,0,1,.25],0,'fixed_plus_max',True)]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plants',type=Path,default=Path('data/processed/plant_database.csv'));p.add_argument('--inputs',type=Path,default=Path('results/portfolio_inputs'));p.add_argument('--output',type=Path,default=Path('results/nlp'));p.add_argument('--points',type=int,default=21);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 db=pd.read_csv(a.plants).set_index('plant_id'); rows=[]; audit=[]
 for name,ids,fixed,coef,demand,rule,forced in SCENARIOS:
  d=db.loc[ids]; T=d.published_capex_MEUR.to_numpy(); P=d.published_capacity_kt_month.to_numpy(); mask=np.array([i in fixed for i in ids]); n=len(ids)
  budget=1.05*(T.max() if rule=='max' else T.sum() if rule=='sum' else T[mask].sum()+T[~mask].max()); bnds=[(1,1) if i in fixed else (.2,1) if forced and i=='A01' else (0,1) for i in ids]; A=None if coef is None else np.array(coef)*P
  def feasible(obj): return linprog(obj,A_ub=[T/budget],b_ub=[1],A_eq=None if A is None else [A],b_eq=None if A is None else [demand],bounds=bnds,method='highs')
  base=feasible(np.zeros(n));
  if not base.success: raise RuntimeError(f'{name}: {base.message}')
  starts=[base.x]; rng=np.random.default_rng(42)
  for v in np.vstack([np.eye(n),-np.eye(n),rng.normal(size=(4,n))]):
   z=feasible(v)
   if z.success: starts.append(z.x)
  starts.append(np.mean(starts,axis=0)); cons=[{'type':'ineq','fun':lambda c:1-T@c/budget}]
  if A is not None: cons.append({'type':'eq','fun':lambda c:(A@c-demand)/max(1,np.max(np.abs(A)))})
  for case in ['market','recosted']:
   mu=pd.read_csv(a.inputs/f'{case}_statistics.csv').set_index('plant_id').loc[ids,'mean_roi_pct'].to_numpy()
   for matrix in ['published','psd_sensitivity']:
    C=pd.read_csv(a.inputs/f'{case}_{matrix}_covariance.csv',index_col=0).loc[ids,ids].to_numpy(); eig=np.linalg.eigvalsh(C).min(); count=0
    def metrics(c):
     inv=T*c; total=inv.sum(); w=inv/max(total,1e-12); return float(w@mu),float(w@C@w),total,w
    def objective(c,l):
     r,var,_,_=metrics(c);return -l*r+(1-l)*np.sqrt(max(var,0))+1e4*max(-var,0)
    for lam in np.linspace(0,1,a.points):
     candidates=[]
     for x in starts:
      z=minimize(objective,x,args=(lam,),method='SLSQP',bounds=bnds,constraints=cons,options={'ftol':1e-9,'maxiter':250}); r,var,inv,w=metrics(z.x); residual=0 if A is None else abs(A@z.x-demand)
      if z.success and var>=-1e-8 and inv<=budget+1e-5 and residual<=1e-5: candidates.append((z,r,var,inv,w,residual))
     if not candidates: continue
     z,r,var,inv,w,residual=min(candidates,key=lambda k:k[0].fun);count+=1
     row=dict(scenario=name,case=case,matrix=matrix,weight_return=lam,mean_roi_pct=r,risk_pct=np.sqrt(max(var,0)),investment_MEUR=inv,budget_MEUR=budget,demand_residual=residual,min_eigenvalue=eig,successful_starts=len(candidates));row.update({f'c_{i}':v for i,v in zip(ids,z.x)});row.update({f'w_{i}':v for i,v in zip(ids,w)});rows.append(row)
    audit.append(dict(scenario=name,case=case,matrix=matrix,min_eigenvalue=eig,solved=count,requested=a.points));print(name,case,matrix,'solved',count,'/',a.points,flush=True)
 pd.DataFrame(rows).to_csv(a.output/'weighted_sum_solutions.csv',index=False);pd.DataFrame(audit).to_csv(a.output/'solver_audit.csv',index=False)
 print('NOTE: Eq.2 risk convention; S5 follows Eq.24b printed coefficients by term order (A01 coefficient 0.25, A02 coefficient 1 based on Table 2). Fixed downstream plants assumed at scale 1. S4 uses stated fixed plants, no additional internal equality. Raw indefinite matrices are diagnostic only. Local multistart, not global certificate. A03 is supplementary S.3, not included in five main scenarios.');print('Output:',a.output.resolve())
if __name__=='__main__':main()
