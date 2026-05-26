"""Build a Viking-style 13F holdings spreadsheet from a CSV of parsed rows.

Inputs:
  --csv     Path to CSV produced by parse_info_table.js output (cols:
            nameOfIssuer,titleOfClass,cusip,value,shrsAmt,shrsType,putCall,
            investmentDiscretion,voteSole,voteShared,voteNone)
  --out     Path to write the .xlsx file
  --meta    Path to a JSON file with filing metadata (see meta schema below)

Meta JSON schema:
  {
    "filer": "Viking Global Investors LP",
    "cik": "0001103804",
    "form_type": "13F-HR",
    "period": "Quarter ended 3/31/2026",
    "date_filed": "5/15/2026",
    "accession": "0001103804-26-000004",
    "signed_by": "Scott M. Hendler, Deputy General Counsel",
    "address": "600 Washington Blvd., Floor 11, Stamford, CT 06901",
    "other_managers": 0,
    "filing_index_url": "https://www.sec.gov/Archives/edgar/data/1103804/000110380426000004/",
    "info_table_url": "https://www.sec.gov/Archives/edgar/data/1103804/000110380426000004/MSFS13F033126.XML",
    "value_units": "dollars"   # "dollars" (post-2023) or "thousands" (pre-2023)
  }

Output: two-sheet workbook (Summary, Holdings) with formula-driven percentages
and a total row. All formulas; no hardcoded calc results.

After running, run scripts/recalc.py from the xlsx skill on the output file
to evaluate formulas and verify zero errors.
"""

import argparse
import csv
import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def build(csv_path: str, out_path: str, meta: dict) -> dict:
    with open(csv_path) as f:
        rows = list(csv.DictReader(f))

    # Sort by value descending — top holdings first
    rows.sort(key=lambda r: -int(r['value']))

    wb = Workbook()

    # ---- Styling ----
    hdr_font = Font(name='Arial', bold=True, size=12, color='FFFFFF')
    hdr_fill = PatternFill('solid', start_color='1F3864')
    label_font = Font(name='Arial', bold=True, size=11)
    val_font = Font(name='Arial', size=11)
    title_font = Font(name='Arial', bold=True, size=14)
    body_font = Font(name='Arial', size=10)
    total_font = Font(name='Arial', bold=True, size=11)
    total_fill = PatternFill('solid', start_color='D9E1F2')
    thin = Side(border_style='thin', color='BFBFBF')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # ---- Summary sheet ----
    s = wb.active
    s.title = 'Summary'

    title = f"{meta['filer']} — Form {meta['form_type']}"
    s['A1'] = title
    s['A1'].font = title_font
    s.merge_cells('A1:D1')

    value_unit_label = '$' if meta.get('value_units', 'dollars') == 'dollars' else '$000s'
    total_value = sum(int(r['value']) for r in rows)

    facts = [
        ('Filer', meta['filer']),
        ('CIK', meta['cik']),
        ('Form type', meta['form_type']),
        ('Reporting period', meta['period']),
        ('Date filed', meta['date_filed']),
        ('Accession number', meta['accession']),
        ('Signed by', meta.get('signed_by', '')),
        ('Address', meta.get('address', '')),
        ('Number of holdings', len(rows)),
        (f'Total portfolio value ({value_unit_label})', total_value),
        ('Other included managers', meta.get('other_managers', 0)),
        ('Value reported in', meta.get('value_units', 'dollars')),
        ('Filing index URL', meta.get('filing_index_url', '')),
        ('Information table URL', meta.get('info_table_url', '')),
    ]
    for i, (k, v) in enumerate(facts, start=3):
        s.cell(row=i, column=1, value=k).font = label_font
        c = s.cell(row=i, column=2, value=v)
        c.font = val_font
        if k.startswith('Total portfolio value'):
            c.number_format = '$#,##0'
        elif k == 'Number of holdings':
            c.number_format = '#,##0'

    s.column_dimensions['A'].width = 28
    s.column_dimensions['B'].width = 70

    # Top 10 holdings table
    top_start = 3 + len(facts) + 2
    s.cell(row=top_start, column=1, value='Top 10 Holdings by Value').font = title_font
    s.merge_cells(start_row=top_start, start_column=1, end_row=top_start, end_column=4)

    top_hdr_row = top_start + 1
    top_headers = ['Rank', 'Issuer', f'Value ({value_unit_label})', '% of Portfolio']
    for j, h in enumerate(top_headers, start=1):
        c = s.cell(row=top_hdr_row, column=j, value=h)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal='center')

    n_top = min(10, len(rows))
    total_row = len(rows) + 2  # row in Holdings sheet where SUM lives
    for i in range(n_top):
        r = rows[i]
        excel_row = top_hdr_row + 1 + i
        s.cell(row=excel_row, column=1, value=i + 1).number_format = '0'
        s.cell(row=excel_row, column=2, value=r['nameOfIssuer'])
        c_val = s.cell(row=excel_row, column=3, value=int(r['value']))
        c_val.number_format = '$#,##0'
        c_pct = s.cell(row=excel_row, column=4,
                       value=f"=C{excel_row}/Holdings!D{total_row}")
        c_pct.number_format = '0.00%'

    # ---- Holdings sheet ----
    h = wb.create_sheet('Holdings')

    headers = [
        'Name of Issuer',
        'Title of Class',
        'CUSIP',
        f'Value ({value_unit_label})',
        '% of Portfolio',
        'Shares/Principal Amount',
        'SH/PRN Type',
        'Put/Call',
        'Investment Discretion',
        'Voting Authority — Sole',
        'Voting Authority — Shared',
        'Voting Authority — None',
    ]
    for j, hdr in enumerate(headers, start=1):
        c = h.cell(row=1, column=j, value=hdr)
        c.font = hdr_font
        c.fill = hdr_fill
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

    for i, r in enumerate(rows, start=2):
        h.cell(row=i, column=1, value=r['nameOfIssuer'])
        h.cell(row=i, column=2, value=r['titleOfClass'])
        h.cell(row=i, column=3, value=r['cusip'])
        h.cell(row=i, column=4, value=int(r['value'])).number_format = '$#,##0'
        h.cell(row=i, column=5, value=f"=D{i}/D{total_row}").number_format = '0.00%'
        h.cell(row=i, column=6, value=int(r['shrsAmt'])).number_format = '#,##0'
        h.cell(row=i, column=7, value=r['shrsType'])
        h.cell(row=i, column=8, value=r['putCall'] or '')
        h.cell(row=i, column=9, value=r['investmentDiscretion'])
        h.cell(row=i, column=10, value=int(r['voteSole'] or 0)).number_format = '#,##0'
        h.cell(row=i, column=11, value=int(r['voteShared'] or 0)).number_format = '#,##0'
        h.cell(row=i, column=12, value=int(r['voteNone'] or 0)).number_format = '#,##0'
        for j in range(1, 13):
            cell = h.cell(row=i, column=j)
            cell.font = body_font
            cell.border = border

    # Total row
    h.cell(row=total_row, column=1, value='TOTAL').font = total_font
    h.cell(row=total_row, column=4,
           value=f"=SUM(D2:D{total_row-1})").number_format = '$#,##0'
    h.cell(row=total_row, column=4).font = total_font
    h.cell(row=total_row, column=5,
           value=f"=SUM(E2:E{total_row-1})").number_format = '0.00%'
    h.cell(row=total_row, column=5).font = total_font
    for j in range(1, 13):
        h.cell(row=total_row, column=j).fill = total_fill
        h.cell(row=total_row, column=j).border = border

    h.freeze_panes = 'A2'

    widths = {1: 36, 2: 18, 3: 13, 4: 18, 5: 14, 6: 22, 7: 12, 8: 10,
              9: 18, 10: 22, 11: 22, 12: 22}
    for j, w in widths.items():
        h.column_dimensions[get_column_letter(j)].width = w

    h.row_dimensions[1].height = 32
    h.auto_filter.ref = f"A1:L{total_row-1}"

    wb.save(out_path)

    return {
        'out': out_path,
        'rows': len(rows),
        'total_value': total_value,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--meta', required=True)
    args = ap.parse_args()

    with open(args.meta) as f:
        meta = json.load(f)

    result = build(args.csv, args.out, meta)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
