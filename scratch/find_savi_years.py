import pandas as pd
import re

excel_path = "data/Lista di Savi e Cerchi di potere.xlsx"
df = pd.read_excel(excel_path, sheet_name=0)

all_years = set()
for col in df.columns:
    if "savi" in col.lower():
        for val in df[col].dropna():
            years = re.findall(r'\b(13\d{2})\b', str(val))
            all_years.update(years)

print("Years found in SAVI columns:", sorted(list(all_years)))
