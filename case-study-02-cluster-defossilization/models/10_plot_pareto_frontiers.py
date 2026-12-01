"""Plot sampled efficient portfolios and audit independent solver agreement."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

KEY=['scenario','case','matrix','weight_return']

def efficient(d,tol=1e-7):
    r=d.mean_roi_pct.to_numpy(); s=d.risk_pct.to_numpy()
    return np.array([not np.any((r>=a-tol)&(s<=b+tol)&((r>a+tol)|(s<b-tol))) for a,b in zip(r,s)])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--nlp',type=Path,default=Path('results/nlp/weighted_sum_solutions.csv'))
    p.add_argument('--socp',type=Path,default=Path('results/socp/socp_solutions.csv'))
    p.add_argument('--output',type=Path,default=Path('results/pareto'))
    p.add_argument('--figures',type=Path,default=Path('figures/pareto'))
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True); a.figures.mkdir(parents=True,exist_ok=True)
    n=pd.read_csv(a.nlp); n=n[n.min_eigenvalue>=-1e-8].copy(); n['weight_return']=n.weight_return.round(10)
    n['sampled_efficient']=False
    for _,g in n.groupby(KEY[:3]): n.loc[g.index,'sampled_efficient']=efficient(g)
    n['socp_validated']=False
    if a.socp.exists():
        s=pd.read_csv(a.socp); s['weight_return']=s.weight_return.round(10)
        s['socp_validated']=s.validation_pass.astype(str).str.lower().eq('true')
        s['review_reason']=np.select([s.socp_validated,s.status.ne('optimal'),s.max_feasibility_violation.gt(1e-5),s.objective_gap.abs().gt(1e-5)],['passed','solver_status','feasibility','objective_gap'],default='other_or_missing')
        s.loc[~s.socp_validated].to_csv(a.output/'socp_review_cases.csv',index=False)
        print('SOCP review reasons:\n'+s.review_reason.value_counts().to_string())
        n=n.drop(columns='socp_validated').merge(s[KEY+['socp_validated']],on=KEY,how='left',validate='one_to_one'); n['socp_validated']=n.socp_validated.fillna(False)
    else: print('NOTE: SOCP file absent; plotting NLP only.')
    n.to_csv(a.output/'sampled_portfolios.csv',index=False)
    e=n[n.sampled_efficient]; e.to_csv(a.output/'sampled_efficient_portfolios.csv',index=False)
    summary=[]
    for (name,case,matrix),g in e.groupby(KEY[:3]):
        for endpoint,idx in [('minimum_risk',g.risk_pct.idxmin()),('maximum_return',g.mean_roi_pct.idxmax())]:
            summary.append(dict(endpoint=endpoint,**g.loc[idx].to_dict()))
    endpoints=pd.DataFrame(summary); endpoints.to_csv(a.output/'portfolio_endpoints.csv',index=False)
    for name,g in e.groupby('scenario',sort=False):
        fig,ax=plt.subplots(figsize=(7,4.6),layout='constrained')
        for (case,matrix),h in g.groupby(['case','matrix']):
            h=h.sort_values('risk_pct'); line,=ax.plot(h.risk_pct,h.mean_roi_pct,marker='o',ms=3,linestyle='-' if matrix=='published' else '--',label=f'{case} / {matrix}')
            u=h[~h.socp_validated]; ax.scatter(u.risk_pct,u.mean_roi_pct,facecolors='none',edgecolors=line.get_color(),s=55)
        ax.set(title=f'{name} | Sampled efficient portfolios',xlabel='ROI standard deviation (%)',ylabel='Mean ROI (%)'); ax.grid(alpha=.2); ax.legend(fontsize=8); fig.savefig(a.figures/f'{name}_frontier.png',dpi=220); plt.close(fig)
        h=endpoints[(endpoints.scenario==name)&(endpoints.matrix=='published')].copy(); cols=[c for c in h if c.startswith('w_') and h[c].notna().any()]
        if len(h) and cols:
            h['label']=h['case']+' / '+h.endpoint; fig,ax=plt.subplots(figsize=(8,4.5),layout='constrained'); h.set_index('label')[cols].fillna(0).rename(columns=lambda c:c[2:]).mul(100).plot.barh(stacked=True,ax=ax); ax.set(xlabel='Capital allocation (%)',ylabel='',title=f'{name} | Published-input endpoint portfolios'); ax.legend(fontsize=8,loc='upper center',bbox_to_anchor=(.5,-.15),ncol=4); fig.savefig(a.figures/f'{name}_allocation.png',dpi=220); plt.close(fig)
    print('NLP rows:',len(n),'| Sampled efficient rows:',len(e),'| SOCP validated:',int(n.socp_validated.sum()))
    print('Figures:',a.figures.resolve()); print('Output:',a.output.resolve())
    print('NOTE: Sampled nondominance only; not a continuous frontier certificate. Open circles denote cases without strict SOCP validation. Published economics and Stage 08 assumptions retained.')
if __name__=='__main__': main()
