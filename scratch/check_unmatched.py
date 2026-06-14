import sys
import os
sys.path.append(os.path.abspath("."))
import pandas as pd
from savi_process import clean_and_pivot_savi, compute_circles_of_power

excel_path = "data/Lista di Savi e Cerchi di potere.xlsx"
csv_target = "data/total_df.csv"
df_savi_raw = clean_and_pivot_savi(excel_path)
df_anziani_raw = pd.read_csv(csv_target)

res = compute_circles_of_power(df_savi_raw, df_anziani_raw)
df_savi = res['df_savi']
mapping_fuzzy = res['mapping_fuzzy']
nobili_savi = set(df_savi[df_savi['Nobile'] == 'Sì']['nome'].unique())
nomi_savi = set(df_savi['nome'].unique())
nomi_savi_in_entrambi = set(mapping_fuzzy.keys())

unmatched_non_noble_savi = [n for n in nomi_savi if n not in nobili_savi and n not in nomi_savi_in_entrambi]
print("Unmatched non-noble Savi count:", len(unmatched_non_noble_savi))
print("Unmatched non-noble Savi names:", unmatched_non_noble_savi)
