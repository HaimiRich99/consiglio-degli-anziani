import sys
import os
sys.path.append(os.path.abspath("."))
import pandas as pd
from standardize import robust_standardize_excel
from savi_process import precompute_and_save_savi_data

DEFAULT_EXCEL_PATH = "data/Anziani del Comune di Pisa 1344-1392.xlsx"
csv_target = "data/total_df.csv"
SAVI_EXCEL_PATH = "data/Lista di Savi e Cerchi di potere.xlsx"

print("Regenerating total_df.csv...")
std_df = robust_standardize_excel(DEFAULT_EXCEL_PATH)
std_df.to_csv(csv_target, index=False)
print("total_df.csv generated successfully!")

print("Regenerating Savi precomputed circles data...")
precompute_and_save_savi_data(SAVI_EXCEL_PATH, csv_target)
print("Savi data regenerated successfully!")
