# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cross_searcher import CrossDocumentRepository, build_individual_profiles

repo = CrossDocumentRepository()
repo.load_all()

res = repo.search('Lippo Alliata', threshold=50.0)
print(f"Search results for 'Lippo Alliata': {len(res)}")
for r in res[:5]:
    print(f" - {r['nome']} | Famiglia: '{r['famiglia']}'")

profs = build_individual_profiles(res, max_year_gap=20, query='Lippo Alliata')
print(f"\nProfiles for 'Lippo Alliata': {len(profs)}")
for p in profs:
    print(f" - Profile [{p['id']}]: Name: '{p['canonical_name']}' | Famiglia: '{p['family']}'")
