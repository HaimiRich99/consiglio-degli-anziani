import pandas as pd
df = pd.read_csv("data/savi_circles.csv")
print("Shape of savi_circles.csv:", df.shape)
print("Number of unique names in savi_circles.csv:", df['nome'].nunique())
if df.shape[0] != df['nome'].nunique():
    print("WARNING: There are duplicates!")
    print(df[df.duplicated(subset=['nome'], keep=False)].head(10))
else:
    print("No duplicates in savi_circles.csv!")
