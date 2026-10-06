# -*- coding: utf-8 -*-
import os
import glob
import pandas as pd

app_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
xlsx_files = glob.glob(os.path.join(app_dir, "**", "*.xlsx"), recursive=True)

print(f"=== FOUND {len(xlsx_files)} EXCEL FILES ===")
for f in xlsx_files:
    rel_p = os.path.relpath(f, app_dir)
    print(f"\nEXCEL FILE: {rel_p}")
    try:
        xl = pd.ExcelFile(f)
        for sname in xl.sheet_names:
            df = xl.parse(sname)
            matches = []
            for r_idx, row in df.iterrows():
                for c_idx, col in enumerate(df.columns):
                    val = str(row[col])
                    if any(term in val.lower() for term in ['bartal', 'bertal', 'bartaloct', 'bertaloct']):
                        col_let = chr(65+c_idx) if c_idx < 26 else f"A{chr(65+c_idx-26)}"
                        matches.append((r_idx + 2, col_let, str(col), val))
            if matches:
                print(f"  Sheet '{sname}' ({len(matches)} matches):")
                for r_num, c_let, c_name, val_str in matches[:15]:
                    print(f"     Row {r_num} | Cell {c_let}{r_num} ('{c_name}') -> '{val_str}'")
                if len(matches) > 15:
                    print(f"     ... and {len(matches)-15} more matches.")
    except Exception as e:
        print(f"  Error reading {rel_p}: {e}")
