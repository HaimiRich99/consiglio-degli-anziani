import sys
import os
sys.path.append(os.path.abspath("."))
import pandas as pd
from savi_process import precompute_and_save_savi_data

savi_excel = "data/Lista di Savi e Cerchi di potere.xlsx"
csv_target = "data/total_df.csv"

print("Running precomputation...")
precompute_and_save_savi_data(savi_excel, csv_target)

print("\nLoading new circles data...")
df = pd.read_csv("data/savi_circles.csv")
print("New shape of savi_circles.csv:", df.shape)
print("Unique names in savi_circles.csv:", df['nome'].nunique())
print("\nCircle sizes:")
print(df['cerchio'].value_counts())
