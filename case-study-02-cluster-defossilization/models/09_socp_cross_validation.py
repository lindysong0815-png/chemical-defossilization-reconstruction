"""Independent convex reformulation of Stage 08, with objective and feasibility audit."""
from pathlib import Path
import argparse, importlib.util
import numpy as np
import pandas as pd
import cvxpy as cp


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plants',type=Path,default=Path('data/processed/plant_database.csv'))
    p.add_argument('--inputs',type=Path,default=Path('results/portfolio_inputs'))
    p.add_argument('--nlp',type=Path,default=Path('results/nlp/weighted_sum_solutions.csv'))
    p.add_argument('--output',type=Path,default=Path('results/socp'))
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location('stage08',Path(__file__).with_name('08_optimize_portfolios.py')); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    db=pd.read_csv(a.plants).set_index('plant_id'); nlp=pd.read_csv(a.nlp); rows=[]
    for name,ids,fixed,coef,demand,rule,forced in mod.SCENARIOS:
        d=db.loc[ids]; T=d.published_capex_MEUR.to_numpy(); P=d.published_capacity_kt_month.to_numpy(); mask=np.array([i in fixed for i in ids]); n=len(ids)
        budget=1.05*(T.max() if rule=='max' else T.sum() if rule=='sum' else T[mask].sum()+T[~mask].max())
        lo=np.array([1 if i in fixed else .2 if forced and i=='A01' else 0 for i in ids]); A=None if coef is None else np.array(coef)*P
        # q = budget / total capital; w = individual capital / total capital
        w=cp.Variable(n); q=cp.Variable(); lam=cp.Parameter(nonneg=True)
        cons=[cp.sum(w)==1,q>=1,w>=cp.multiply(T*lo/budget,q),w<=cp.multiply(T/budget,q)]
        if A is not None: cons += [(A/T*budget)@w == demand*q]
        for case in ['market','recosted']:
            mu=pd.read_csv(a.inputs/f'{case}_statistics.csv').set_index('plant_id').loc[ids,'mean_roi_pct'].to_numpy()
            for matrix in ['published','psd_sensitivity']:
                C=pd.read_csv(a.inputs/f'{case}_{matrix}_covariance.csv',index_col=0).loc[ids,ids].to_numpy(); C=(C+C.T)/2
                ev,U=np.linalg.eigh(C); subset=nlp[(nlp.scenario==name)&(nlp.case==case)&(nlp.matrix==matrix)]
                if ev.min() < -1e-8:
                    print(name,case,matrix,'SKIPPED: indefinite'); continue
                L=np.sqrt(np.maximum(ev,0))[:,None]*U.T
                # Nonnegative parameters separately preserve disciplined convexity.
                risk_weight=cp.Parameter(nonneg=True)
                problem=cp.Problem(cp.Maximize(lam*(mu@w)-risk_weight*cp.norm(L@w,2)),cons)
                count=0; gaps=[]
                for _,r in subset.iterrows():
                    v=float(r.weight_return);lam.value=v;risk_weight.value=1-v
                    row=dict(scenario=name,case=case,matrix=matrix,weight_return=v,min_eigenvalue=ev.min())
                    try: problem.solve(solver='CLARABEL',tol_gap_abs=1e-9,tol_feas=1e-9,tol_gap_rel=1e-9)
                    except cp.error.SolverError: row['status']='solver_error';rows.append(row);continue
                    row['status']=problem.status
                    if problem.status not in ['optimal','optimal_inaccurate'] or q.value is None or q.value<=0: rows.append(row);continue
                    W=np.asarray(w.value); c=budget*W/(T*float(q.value)); inv=T@c; ret=W@mu; risk=np.linalg.norm(L@W)
                    obj=v*ret-(1-v)*risk; old=v*r.mean_roi_pct-(1-v)*r.risk_pct
                    residual=0 if A is None else abs(A@c-demand)
                    violation=max(0,float(np.max(lo-c)),float(np.max(c-1)),float(inv-budget),float(residual),abs(W.sum()-1))
                    gap=obj-old; passed=violation<=1e-5 and abs(gap)<=1e-5 and problem.status=='optimal'
                    row.update(mean_roi_pct=ret,risk_pct=risk,investment_MEUR=inv,budget_MEUR=budget,demand_residual=residual,max_feasibility_violation=violation,objective_socp=obj,objective_nlp=old,objective_gap=gap,validation_pass=passed)
                    row.update({f'c_{i}':x for i,x in zip(ids,c)});row.update({f'w_{i}':x for i,x in zip(ids,W)});rows.append(row); count+=int(passed);gaps.append(abs(gap))
                print(name,case,matrix,'matched',count,'/',len(subset),'max gap',max(gaps,default=float('nan')),flush=True)
    result=pd.DataFrame(rows);result.to_csv(a.output/'socp_solutions.csv',index=False)
    if 'validation_pass' in result:
        audit=result.groupby(['scenario','case','matrix']).agg(attempted=('status','size'),matched=('validation_pass','sum'),max_abs_gap=('objective_gap',lambda x:x.abs().max()),max_violation=('max_feasibility_violation','max')).reset_index();audit.to_csv(a.output/'cross_validation_audit.csv',index=False)
        print('Matched:',result.validation_pass.sum(),'/',len(nlp),'NLP rows; tolerance 1e-5')
    print('NOTE: Same Stage 08 constraints and assumptions; objective agreement does not imply identical portfolios or validate published economics.');print('Output:',a.output.resolve())
if __name__=='__main__':main()
