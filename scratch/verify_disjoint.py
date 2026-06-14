import pandas as pd

df = pd.read_csv("data/savi_circles.csv")

# 1. Check for duplicates in the entire file
duplicated_names = df[df.duplicated(subset=['nome'], keep=False)]
if not duplicated_names.empty:
    print("WARNING: Found duplicate names in the circles database:")
    print(duplicated_names)
else:
    print("SUCCESS: No duplicate names in the entire savi_circles.csv database.")

# 2. Check if the sets of names in each circle are disjoint
circles = ['C0', 'C1', 'C2', 'C3', 'C4']
name_sets = {}
for c in circles:
    name_sets[c] = set(df[df['cerchio'] == c]['nome'].dropna())

overlap_found = False
for i in range(len(circles)):
    for j in range(i + 1, len(circles)):
        c1, c2 = circles[i], circles[j]
        intersection = name_sets[c1].intersection(name_sets[c2])
        if intersection:
            print(f"WARNING: Overlap found between {c1} and {c2}:")
            print(intersection)
            overlap_found = True

if not overlap_found:
    print("SUCCESS: All circles of power are completely disjoint.")
