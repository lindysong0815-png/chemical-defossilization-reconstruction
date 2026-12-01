"""Extract historical prices without imputation; retain source units and candidate mappings."""
from pathlib import Path
import argparse
import pandas as pd
from openpyxl import load_workbook
from datetime import datetime
from numbers import Real


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,default=Path('data/raw/Supplementary_A.xlsx'))
    p.add_argument('--output',type=Path,default=Path('data/processed'))
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    w=load_workbook(a.input,data_only=True)
    dates=pd.date_range('2018-01-01','2024-12-01',freq='MS',name='month')
    raw=pd.DataFrame(index=dates); meta=[]; records=[]
    def extract(name,sheet,col,unit):
        vals={}
        for row in w[sheet].iter_rows():
            d=row[0].value
            if not isinstance(d,datetime) or not 2018<=d.year<=2024: continue
            d=pd.Timestamp(d).to_period('M').to_timestamp()
            if d in vals: raise ValueError(f'Duplicate month: {sheet} {d}')
            c=row[col-1]; v=c.value
            vals[d]=float(v) if isinstance(v,Real) and not isinstance(v,bool) else None
            records.append(dict(series=name,month=d,source_sheet=sheet,source_cell=c.coordinate,source_unit=unit,raw_value=v))
        raw[name]=pd.Series(vals,dtype=float).reindex(dates)
        meta.append(dict(series=name,source_sheet=sheet,source_column=col,source_unit=unit,observed=int(raw[name].count()),missing=int(raw[name].isna().sum())))
    for sheet in list(w.sheetnames)[4:]:
        extract(sheet,sheet,4 if sheet=='EB' else 2,'EUR/MWh' if sheet=='Elec' else 'EUR/kg')
    for name,col in [('HPS',4),('MPS',5),('LPS',6),('LLPS',7)]:
        extract(name,'Steam Prices Calculations',col,'EUR/GJ')
    raw.to_csv(a.output/'market_prices_raw.csv',encoding='utf-8-sig')
    pd.DataFrame(records).to_csv(a.output/'market_price_provenance.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(meta).to_csv(a.output/'market_price_inventory.csv',index=False,encoding='utf-8-sig')
    mapping={'Ethylene oxide':'EO','Ethylene':'C2E','Ethylbenzene':'EB','Benzene':'BZ','Methanol':'MeOH','MTBE':'MTBE','Tert butyl alcohol':'TBA','Isobutane':'iCfourA','Naphtha':'Naphtha','Propylene':'CthreeE','Butane':'nC4A','Propylene oxide':'PO','PGME':'PG','Styrene':'Styrene','O-xylene':'HCHO','P-xylene':'Pxylene','Diesel':'Diesel','Vacuum gas oil':'VGO','Isobutylene':'iCfourE','Polypropylene':'PP','Polyethylene':'PE','Biomass':'Biomass','CO2':None,'O2':'O2','H2':'H2','LLPS':'LLPS','LPS':'LPS','MPS':'MPS','HPS':'HPS','Electricity':'Elec'}
    notes={'PGME':'REVIEW: PG sheet refers to propylene glycol, not PGME','O-xylene':'REVIEW: HCHO sheet name conflicts with reference register','Isobutane':'REVIEW: reference URL points to isobutanol','Isobutylene':'REVIEW: reference URL points to IIR','Polypropylene':'REVIEW: waste feed price ratio 0.75 documented; not applied in raw mapping','Polyethylene':'REVIEW: waste feed price ratio 0.4 documented; not applied in raw mapping','CO2':'REVIEW: fixed price described, numeric value not verified','Methanol':'REVIEW: sheet header and reference register differ on source'}
    candidate=pd.DataFrame(index=dates); mapping_rows=[]
    for resource,series in mapping.items():
        candidate[resource]=raw[series] if series else float('nan')
        mapping_rows.append(dict(resource=resource,source_series=series,status=notes.get(resource,'Mapped by workbook labels'),missing=int(candidate[resource].isna().sum())))
    candidate.to_csv(a.output/'market_prices_candidate.csv',encoding='utf-8-sig')
    pd.DataFrame(mapping_rows).to_csv(a.output/'market_price_mapping.csv',index=False,encoding='utf-8-sig')
    print('=== HISTORICAL MARKET PRICE AUDIT ===')
    print(f'Months: {len(dates)} | Extracted series: {len(raw.columns)} | Observations: {raw.count().sum()} | Missing: {raw.isna().sum().sum()}')
    print(pd.DataFrame(meta)[['series','observed','missing']].to_string(index=False))
    print(f'Candidate resource columns: {len(candidate.columns)}')
    print(f'Complete months excluding unresolved CO2: {len(candidate.drop(columns="CO2").dropna())}')
    print('NOTE: No imputation, FX conversion, waste discounts, or 2021 exclusion. Candidate mappings are not validated economic inputs.')
    print(f'Output: {a.output.resolve()}')
if __name__=='__main__': main()
