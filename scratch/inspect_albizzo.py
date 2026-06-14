import pandas as pd
df = pd.read_csv("data/total_df.csv")
sub = df[df['nome'] == 'Albizzo de Lanfranchi']
print(sub[['nome', 'ruolo', 'nota', 'altra nota', 'anno', 'mesi']])
