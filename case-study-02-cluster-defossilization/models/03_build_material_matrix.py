"""Reconstruct published Table 2 exactly; preserve questionable coefficients for audit."""
from pathlib import Path
import argparse
import pandas as pd
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--plants', type=Path, default=ROOT/'data/processed/plant_database.csv')
p.add_argument('--output', type=Path, default=ROOT/'data/processed')
a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
ids=[f'F{i:02}' for i in range(1,7)]+[f'A{i:02}' for i in range(1,7)]
# Source: Moradvandi & Ramirez Ramirez (2026), Table 2, page 7.
# Dashes are represented as zero (no listed net flow), not measured zero.
rows={
'Ethylene oxide':{},
'Ethylene':{'F01':-.26798,'F03':1,'A01':1,'A02':.03861,'A06':1},
'Ethylbenzene':{'F01':1,'F06':-2.65177},
'Benzene':{'F01':-.74826,'F03':.77993,'A01':.25362,'A02':1,'A03':.00420},
'Methanol':{'F02':-.38,'F05':-.40173,'A01':-7.31732,'A02':-16.53196,'A05':1},
'MTBE':{'F02':1},
'Tert butyl alcohol':{'F02':-1.25750,'F04':2.30789},
'Isobutane':{'F03':-3.41606},
'Naphtha':{'F03':.56643,'A03':1},
'Propylene':{'F04':-.74318,'F06':-.84896,'A01':1.26493,'A02':.12731},
'Butane':{'F04':-2.15824,'A02':1.55805},
'Propylene oxide':{'F04':1,'F05':-.79679,'F06':1},
'PGME':{'F05':1},
'Styrene':{'F06':2.25449},
'O-xylene':{'A02':.00907},
'P-xylene':{'A02':1.82582},
'Diesel':{'A03':1.38708},
'Vacuum gas oil':{'A03':1.26970},
'Isobutylene':{'F02':.24250,'A04':1},
'Polypropylene':{'A03':-2.33338},
'Polyethylene':{'A03':-2.38100},
'Biomass':{'A04':-2.90994},
'CO2':{'A05':-1.98374,'A06':-4.60022},
'O2':{'F04':-1.03107,'A06':5.58698},
'H2':{'F03':-.00133,'F06':-.01217,'A02':-.03246,'A03':-.01536,'A05':-.027276},
'LLPS':{'F01':1.24086,'F02':.78250,'F04':-23.07980,'F05':-.44470,'F06':-10.49823,'A04':-8.08701,'A05':1.88858,'A06':-.97581},
'LPS':{'F01':.38878,'F02':-.09500,'F03':-5.92988,'F04':-5.39475,'F06':-2.27701,'A01':-20.67963,'A02':22.58158,'A03':4.63983,'A05':4.69890,'A06':1.77642},
'MPS':{'F01':-.08449,'F02':-1.54500,'F03':4.08823,'F04':-2.58761,'F05':-6.14103,'F06':-25.19211,'A01':3.51221,'A02':-8.43788,'A03':2.83657,'A04':-18.68382,'A05':.66650,'A06':3.75182},
'HPS':{'F01':-1.50830,'F03':8.75022,'F05':-.05503,'A01':.21690,'A02':.02893,'A03':29.49219},
'Electricity':dict(zip(ids,[-.01099,-.10500,-1.54629,-.60832,-.01398,-.91655,-.24013,-.56288,-.00797,-35.69446,-4.35690,-12.20588]))}
M=pd.DataFrame.from_dict(rows,orient='index').reindex(index=list(rows),columns=ids).fillna(0.0)
M.index.name='resource'; assert M.shape==(30,12)
refs=['Ethylbenzene','MTBE','Ethylene','Propylene oxide','PGME','Propylene oxide','Ethylene','Benzene','Naphtha','Isobutylene','Methanol','Ethylene']
assert all(M.loc[r,i]==1 for r,i in zip(refs,ids))
plants=pd.read_csv(a.plants).set_index('plant_id').loc[ids]
M.to_csv(a.output/'material_utility_matrix_published.csv',encoding='utf-8-sig')
for basis,column in [('published','published_capacity_kt_month'),('workbook','capacity_kt_month')]:
    F=M.mul(plants[column],axis=1)
    F.to_csv(a.output/f'net_flows_{basis}.csv',encoding='utf-8-sig')
    # No energy conversion until the ambiguous printed unit is resolved.
    pd.DataFrame({'net_flow_in_source_units':F.sum(axis=1)}).to_csv(a.output/f'cluster_net_flows_{basis}.csv',encoding='utf-8-sig')
utilities={'LLPS','LPS','MPS','HPS','Electricity'}
meta=pd.DataFrame([{'resource':r,'category':'energy' if r in utilities else 'material','printed_coefficient_unit':'GJ/kt reference product' if r in utilities else 'kt/kt reference product','unit_status':'REVIEW' if r in utilities else 'AS_PUBLISHED','source':'Table 2, p. 7','dash_treatment':'zero listed net flow'} for r in M.index])
meta.to_csv(a.output/'resource_metadata.csv',index=False,encoding='utf-8-sig')
issues=[('DA-008','A05','H2','Published consumption 0.027276 t/t is below ideal CO2 hydrogenation stoichiometry (~0.189 t/t); verify boundary and source.'),('DA-013','F03','Naphtha / Isobutane','Printed rows conflict with Table 1 and Eq. S.7 (naphtha consumption ~3.42 t/t). Preserve printed matrix.'),('DA-014','F03','Propylene','Table 1 lists propylene coproduct, Table 2 has dash.'),('DA-007','ALL','Energy','Printed GJ/kt unit is suspicious in magnitude; no conversion assumed.')]
pd.DataFrame(issues,columns=['audit_id','plant_id','resource','finding']).to_csv(a.output/'matrix_audit_issues.csv',index=False,encoding='utf-8-sig')
print('=== MATERIAL AND UTILITY MATRIX ===')
print('Plants:',M.shape[1]); print('Resources:',M.shape[0]); print('Nonzero coefficients:',np.count_nonzero(M.to_numpy())); print('Reference-product coefficients: 12/12 PASS')
print('Material rows:',len(M)-len(utilities)); print('Energy rows:',len(utilities)); print('Review records:',len(issues))
print('Published and workbook capacity bases retained separately.')
print('NOTE: Published coefficients preserved. Energy units and physical inconsistencies unresolved. Net flows are not a closed plant mass balance.')
print('Output:',a.output)
