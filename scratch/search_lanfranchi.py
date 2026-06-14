import pandas as pd
df = pd.read_csv("data/total_df.csv")
lanfranchi = df[df['nome'].str.contains('Lanfranchi', na=False)]
print(lanfranchi['nome'].unique()[:10])
print("\nUnique professions in total_df:")
print(df['altra nota'].dropna().unique()[:30])
