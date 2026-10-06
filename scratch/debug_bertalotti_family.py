# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, '.')
from cross_searcher import CrossDocumentRepository, get_family_consorteria, FAMILY_MAP

repo = CrossDocumentRepository()
repo.load_all()

print(f"=== TOTAL RECORDS IN REPO: {len(repo.records)} ===")

# Test get_family_consorteria for "Bertalotti"
res_bertalotti = get_family_consorteria("Bertalotti", repo)
print(f"\n--- get_family_consorteria('Bertalotti') ---")
print(f"Total attestations: {res_bertalotti['total_attestations']}, Members count: {res_bertalotti['members_count']}")
for m in res_bertalotti['members']:
    print(f"  - Member: '{m['name']}' ({m['attestations_count']} atts, {m['start_year']}-{m['end_year']})")

# Test get_family_consorteria for "Bartalotti"
res_bartalotti = get_family_consorteria("Bartalotti", repo)
print(f"\n--- get_family_consorteria('Bartalotti') ---")
print(f"Total attestations: {res_bartalotti['total_attestations']}, Members count: {res_bartalotti['members_count']}")
for m in res_bartalotti['members']:
    print(f"  - Member: '{m['name']}' ({m['attestations_count']} atts, {m['start_year']}-{m['end_year']})")

# Search all records for any variant of Bertalotti / Bartalotti / Bertaloctus / Bartaloctus / Barthalotti
variants = ['bertalotti', 'bertalotto', 'bertaloctus', 'bartalotti', 'bartalotto', 'bartaloctus', 'barthalotti', 'bartalocti', 'bertalocti']

matches = []
for r in repo.records:
    full_str = (r['nome'] + " " + r.get('famiglia', '') + " " + r.get('contesto', '')).lower()
    if any(v in full_str for v in variants):
        matches.append(r)

print(f"\n=== DIRECT SEARCH FOR ALL VARIANTS IN ALL RECORDS: {len(matches)} ===")
for idx, r in enumerate(matches, 1):
    print(f"{idx}. [{r['corpus_code']}] Name: '{r['nome']}' | Fam: '{r.get('famiglia', '')}' | Year: {r['anno']} | Loc: {r['location']}")
