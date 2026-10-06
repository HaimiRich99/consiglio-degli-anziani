# -*- coding: utf-8 -*-
import pandas as pd

excel_path = 'data/Anziani del Comune di Pisa 1344-1392.xlsx'
xl = pd.ExcelFile(excel_path)
print("=== SHEETS IN EXCEL ===")
print(xl.sheet_names)

df = xl.parse('1344-1392')
print(f"Sheet '1344-1392' shape: {df.shape}")

print("\n=== ALL OCCURRENCES OF BERTALOTTI/BARTALOTTI/BARTALOCTI IN EXCEL SHEET '1344-1392' ===")
for r_idx, row in df.iterrows():
    for c_idx, col_name in enumerate(df.columns):
        val = str(row[col_name])
        if any(term in val.lower() for term in ['bartal', 'bertal', 'bartaloct', 'bertaloct']):
            excel_row_num = r_idx + 2  # +1 for header, +1 for 1-based indexing in Excel
            col_letter = chr(65 + c_idx) if c_idx < 26 else f"A{chr(65 + c_idx - 26)}"
            anno = row.get('ANNO', '')
            mesi = row.get('MESI', '')
            print(f"Excel Riga {excel_row_num} | Cella {col_letter}{excel_row_num} (Colonna: '{col_name}') | Anno {anno}, Mesi {mesi} -> Valore: '{val}'")
