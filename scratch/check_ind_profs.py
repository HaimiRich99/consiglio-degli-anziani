import pandas as pd
df = pd.read_csv("data/total_df.csv")
# Rename column 'altra nota' to 'Professione'
df = df.rename(columns={'altra nota': 'Professione'})
# Count unique names and their professions
names_profs = df.groupby('nome')['Professione'].unique().reset_index()
print("Number of unique individuals:", len(names_profs))

# Let's count how many have at least one non-null profession
with_prof = names_profs[names_profs['Professione'].apply(lambda x: any(pd.notna(y) for y in x))]
print("Individuals with at least one non-null profession:", len(with_prof))

print("\nSample of individuals with their professions:")
for idx, row in with_prof.head(20).iterrows():
    print(f"- {row['nome']}: {row['Professione']}")
