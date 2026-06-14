import pandas as pd
df = pd.read_csv("data/total_df.csv")
print("Shape of total_df:", df.shape)
print("\nValue counts of 'altra nota':")
print(df['altra nota'].value_counts(dropna=False).head(30))
