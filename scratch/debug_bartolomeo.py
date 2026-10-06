# -*- coding: utf-8 -*-
import os
import sys

from cross_searcher import CrossDocumentRepository, build_individual_profiles

repo = CrossDocumentRepository()
repo.load_all()

query = "Bartolomeo Bartalotti"
atts = repo.search(query, threshold=45.0)
print(f"=== TOTAL ATTESTATIONS FOUND FOR '{query}': {len(atts)} ===")
for i, a in enumerate(atts):
    print(f"{i+1}. [Score: {a['score']}] Corpus: {a['corpus_code']} | Name: '{a['nome']}' | Clean: '{a['nome_clean']}' | Year: {a['anno']} | Location: {a['location']}")

profiles = build_individual_profiles(atts, max_year_gap=20, query=query)
print(f"\n=== PROFILES GENERATED FOR '{query}': {len(profiles)} ===")
for p in profiles:
    print(f"\nID: {p['id']} | Name: {p['canonical_name']} | Family: {p['family']} | Period: {p['start_year']}-{p['end_year']} | Atts: {p['attestations_count']}")
    print(f"   Roles: {p['roles']}")
    print(f"   Warnings: {p['warnings']}")
    print("   Sample attestations:")
    for a in p['attestations'][:3]:
        print(f"     - [{a['corpus_code']}] {a['nome']} ({a['anno']}) in {a['location']}")
