import pandas as pd
df = pd.read_csv("data/total_df.csv")
df = df.rename(columns={'altra nota': 'Professione'})
names_profs = df.groupby('nome')['Professione'].unique().reset_index()
multi_profs = []
for idx, row in names_profs.iterrows():
    profs = [p for p in row['Professione'] if pd.notna(p)]
    if len(set(profs)) > 1:
        multi_profs.append((row['nome'], profs))

print("Individuals with multiple distinct professions:", len(multi_profs))
for name, profs in multi_profs[:10]:
    print(f"- {name}: {profs}")
