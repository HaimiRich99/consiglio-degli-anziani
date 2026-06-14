with open("app.py", "r", encoding="utf-8") as f:
    content = f.read()

for year in ["1372", "1377", "attestazioni_"]:
    count = content.count(year)
    print(f"Occurrences of '{year}' in app.py: {count}")
