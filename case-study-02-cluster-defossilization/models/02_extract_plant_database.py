"""Extract cached plant data and compare with published Table 1 without overwriting discrepancies."""
from pathlib import Path
import argparse
import csv
import math
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, default=ROOT/'data/raw/Supplementary_A.xlsx')
parser.add_argument('--output', type=Path, default=ROOT/'data/processed')
a = parser.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
s = load_workbook(a.source, data_only=True)['Plant Costs | CAPEX and OPEX']
# Published Table 1, page 6: capacity kt/month, capital expenditure MEUR.
benchmarks = [(65.32,32.87),(33.21,30.67),(73.18,1031.93),(21.13,193.01),(7.47,20.12),(24.63,284.07),(26.20,322.04),(44.36,2796.31),(87.50,788.16),(29.87,2004.00),(33.61,431.45),(27.35,646.92)]
rows = []
for i,(pub_p,pub_c) in enumerate(benchmarks):
    col = i+2
    letter = get_column_letter(col)
    def num(r):
        x = s.cell(r,col).value
        if not isinstance(x,(int,float)) or not math.isfinite(x):
            raise ValueError(f'Invalid numeric source: {letter}{r}: {x!r}')
        return x
    annual = num(16); capex = num(25); opex = num(35); dep = num(26)
    capex_sum = sum(num(r) for r in range(20,25))
    opex_sum = sum(num(r) for r in range(29,35))
    p_diff = annual/12-pub_p; c_diff = capex-pub_c
    row = dict(plant_id=f'F{i+1:02}' if i<6 else f'A{i-5:02}',plant_name=str(s.cell(15,col).value).strip(),reference_product=s.cell(14,col).value,capacity_kt_y=annual,capacity_kt_month=annual/12,published_capacity_kt_month=pub_p,capacity_difference_kt_month=p_diff,equipment_cost_EUR=num(17),ISBL_MEUR=num(20),OSBL_MEUR=num(21),engineering_MEUR=num(22),contingency_MEUR=num(23),working_capital_MEUR=num(24),capex_MEUR=capex,published_capex_MEUR=pub_c,capex_difference_MEUR=c_diff,capex_difference_pct=100*c_diff/pub_c,capex_breakdown_residual_MEUR=capex-capex_sum,fixed_opex_MEUR_y=opex,fixed_opex_breakdown_residual_MEUR_y=opex-opex_sum,depreciation_MEUR_y=dep,depreciation_residual_MEUR_y=dep-capex/20,fixed_opex_EUR_t_recomputed=opex*1000/annual,capacity_check='REVIEW' if abs(p_diff)>0.01 else 'PASS',capex_check='REVIEW' if abs(c_diff)>0.01 else 'PASS',internal_capex_check='REVIEW' if abs(capex-capex_sum)>1e-6 else 'PASS',source_sheet=s.title,source_column=letter,source_rows='14-35; row 36 excluded')
    rows.append(row)
with (a.output/'plant_database.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('=== PLANT DATABASE VALIDATION ===')
print(f'{"ID":5} {"CAPEX workbook":>15} {"Table 1":>12} {"Delta":>12} {"Capacity":>10} {"CAPEX":>8} {"Sum":>8}')
for r in rows:
    print(f'{r["plant_id"]:5} {r["capex_MEUR"]:15.4f} {r["published_capex_MEUR"]:12.2f} {r["capex_difference_MEUR"]:12.4f} {r["capacity_check"]:>10} {r["capex_check"]:>8} {r["internal_capex_check"]:>8}')
print('Plants extracted:',len(rows))
print('Published CAPEX matches:',sum(r['capex_check']=='PASS' for r in rows),'of 12')
print('Published capacity matches:',sum(r['capacity_check']=='PASS' for r in rows),'of 12')
print('Internal CAPEX breakdown matches:',sum(r['internal_capex_check']=='PASS' for r in rows),'of 12')
print('Output:',a.output/'plant_database.csv')
print('NOTE: Cached values only; no source corrections. REVIEW threshold = 0.01 in published units.')
