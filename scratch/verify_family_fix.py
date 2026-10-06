# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, '.')
from cross_searcher import CrossDocumentRepository, get_family_consorteria

repo = CrossDocumentRepository()
repo.load_all()

res_bertalotti = get_family_consorteria("Bertalotti", repo)
print("=== get_family_consorteria('Bertalotti') ===")
print(f"Total attestations: {res_bertalotti['total_attestations']}, Members count: {res_bertalotti['members_count']}")
for m in res_bertalotti['members']:
    print(f"  - {m['name']} ({m['attestations_count']} atts, {m['start_year']}-{m['end_year']})")

repo._consorteria_cache.clear()
res_bartalotti = get_family_consorteria("Bartalotti", repo)
print("\n=== get_family_consorteria('Bartalotti') ===")
print(f"Total attestations: {res_bartalotti['total_attestations']}, Members count: {res_bartalotti['members_count']}")
for m in res_bartalotti['members']:
    print(f"  - {m['name']} ({m['attestations_count']} atts, {m['start_year']}-{m['end_year']})")
