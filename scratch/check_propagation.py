import sys
import os
sys.path.append(os.path.abspath("."))
import pandas as pd

df = pd.read_csv("data/total_df.csv")

print("Original non-null professions:", df['altra nota'].dropna().count())
print("Original unique individuals with profession:", df[df['altra nota'].notna()]['nome'].nunique())

# 1. Apply role-based defaults
df.loc[(df['ruolo'] == 'notaio anziani') & (df['altra nota'].isna()), 'altra nota'] = 'Notaio'
df.loc[(df['ruolo'] == 'canc. maior') & (df['altra nota'].isna()), 'altra nota'] = 'Cancelliere'

print("\nAfter role-based defaults non-null professions:", df['altra nota'].dropna().count())

# 2. Apply propagation
prof_map = df.dropna(subset=['altra nota']).drop_duplicates(subset=['nome']).set_index('nome')['altra nota'].to_dict()
df['altra nota'] = df['altra nota'].fillna(df['nome'].map(prof_map))

print("After propagation non-null professions:", df['altra nota'].dropna().count())
print("After propagation unique individuals with profession:", df[df['altra nota'].notna()]['nome'].nunique())
