# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, '.')
from cross_searcher import CrossDocumentRepository, build_individual_profiles

repo = CrossDocumentRepository()
repo.load_all()

atts = repo.search("Bartolomeo Bertalotti", threshold=45.0)
print(f"=== ALL ATTESTATIONS FOR 'Bartolomeo Bertalotti' ({len(atts)}) ===")
for a in atts:
    print(f"[{a['corpus_code']}] raw_nome: '{a['nome']}' | clean: '{a['nome_clean']}' | norm: '{a['nome_norm']}' | anno: {a['anno']} | loc: {a['location']}")

profs = build_individual_profiles(atts, query="Bartolomeo Bertalotti")
print(f"\n=== PROFILES GENERATED ({len(profs)}) ===")
for p in profs:
    print(f"ID: {p['id']} | canonical_name: '{p['canonical_name']}' | period: {p['start_year']}-{p['end_year']} | atts: {p['attestations_count']}")
    for a in p['attestations']:
        print(f"   - [{a['corpus_code']}] '{a['nome']}' ({a['anno']})")
