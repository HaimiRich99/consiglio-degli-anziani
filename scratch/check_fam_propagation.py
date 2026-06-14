import pandas as pd
df = pd.read_csv("data/total_df.csv")
df = df.rename(columns={'nota': 'Famiglia'})

print("Original non-null families:", df['Famiglia'].dropna().count())
print("Original unique individuals with family:", df[df['Famiglia'].notna()]['nome'].nunique())

# Apply propagation
fam_map = df.dropna(subset=['Famiglia']).drop_duplicates(subset=['nome']).set_index('nome')['Famiglia'].to_dict()
df['Famiglia'] = df['Famiglia'].fillna(df['nome'].map(fam_map))

print("After propagation non-null families:", df['Famiglia'].dropna().count())
print("After propagation unique individuals with family:", df[df['Famiglia'].notna()]['nome'].nunique())
