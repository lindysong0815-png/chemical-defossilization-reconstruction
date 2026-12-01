"""Read-only workbook audit: formulas, cached values, and provenance."""
from pathlib import Path
from collections import Counter
import argparse, csv, hashlib, json
from openpyxl import load_workbook

def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=Path('data/raw/Supplementary_A.xlsx'))
    parser.add_argument('--output', type=Path, default=Path('results/audit'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    formulas = load_workbook(args.input, data_only=False)
    cached = load_workbook(args.input, data_only=True)
    summaries, issues = [], []
    for ws in formulas:
        cv = cached[ws.title]
        counts = Counter()
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if val is None: continue
                counts['populated'] += 1
                actual = cv[cell.coordinate]
                if cell.data_type == 'f':
                    counts['formulas'] += 1
                    if actual.value is None:
                        counts['missing_formula_cache'] += 1
                        issues.append(dict(sheet=ws.title,cell=cell.coordinate,issue='MISSING_FORMULA_CACHE',source=str(val),cached=''))
                    if '#REF!' in val:
                        counts['broken_reference_formulas'] += 1
                        issues.append(dict(sheet=ws.title,cell=cell.coordinate,issue='BROKEN_REFERENCE_FORMULA',source=str(val),cached=str(actual.value)))
                if actual.data_type == 'e':
                    counts['cached_errors'] += 1
                    issues.append(dict(sheet=ws.title,cell=cell.coordinate,issue='EXCEL_ERROR',source=str(val),cached=str(actual.value)))
        summaries.append(dict(sheet=ws.title,rows=ws.max_row,columns=ws.max_column,**{k:counts[k] for k in ['populated','formulas','missing_formula_cache','broken_reference_formulas','cached_errors']}))
    write_csv(args.output/'sheet_inventory.csv',summaries,list(summaries[0]))
    write_csv(args.output/'cell_issues.csv',issues,['sheet','cell','issue','source','cached'])
    metadata={'source_file':args.input.name,'sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),'sheets':len(summaries),'issue_records':len(issues),'totals':{k:sum(s[k] for s in summaries) for k in ['populated','formulas','missing_formula_cache','broken_reference_formulas','cached_errors']},'limitations':'Blank cells are not classified as missing observations until table-specific schemas are established. Cached formula values are not recalculated.'}
    (args.output/'audit_metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(json.dumps(metadata,indent=2))
    for s in summaries:
        if s['cached_errors'] or s['missing_formula_cache'] or s['broken_reference_formulas']: print(s)

if __name__ == '__main__': main()
