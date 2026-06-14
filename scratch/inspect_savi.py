import sys
import os
sys.path.append(os.path.abspath("."))
import pandas as pd
from savi_process import clean_and_pivot_savi

excel_path = "data/Lista di Savi e Cerchi di potere.xlsx"
df_savi_raw = clean_and_pivot_savi(excel_path)
print("Columns in df_savi_raw:")
print(df_savi_raw.columns.tolist())
print("\nFirst 3 rows:")
print(df_savi_raw.head(3))
