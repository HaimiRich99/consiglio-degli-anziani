import sys
import os
sys.path.append(os.path.abspath("."))
import pandas as pd
from standardize import find_data_sheet

excel_path = "data/Anziani del Comune di Pisa 1344-1392.xlsx"
xls = pd.ExcelFile(excel_path)
sheet_name = find_data_sheet(xls)
print("Sheet name:", sheet_name)

df = pd.read_excel(xls, sheet_name=sheet_name)
print("\nExcel columns:")
print(df.columns.tolist()[:30])

print("\nFirst row of values:")
print(df.iloc[0].to_dict())
