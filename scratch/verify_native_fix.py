import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cross_searcher import CrossDocumentRepository, build_individual_profiles

print("Loading CrossDocumentRepository...")
repo = CrossDocumentRepository()
repo.load_all()

query = "Andrea Bonconti"
print(f"\n--- Testing Search for: '{query}' ---")
attestations = repo.search(query, threshold=50.0)
print(f"Total attestations found: {len(attestations)}")

profiles = build_individual_profiles(attestations, max_year_gap=20, query=query)
print(f"\nTotal profiles created: {len(profiles)}")

for p in profiles:
    print(f"\n================ PROFILE {p['id']} ================")
    print(f"Canonical Name: '{p['canonical_name']}'")
    print(f"Family: '{p['family']}'")
    print(f"Period: {p['start_year']} - {p['end_year']}")
    print(f"Attestations Count: {p['attestations_count']}")
    print(f"Roles: {p['roles']}")
    for a in p['attestations'][:5]:
        print(f"  - [{a['corpus']}] '{a['nome']}' (Anno: {a['anno']}, Score: {a.get('score')}) | Origine: {a['filename']}")
    if len(p['attestations']) > 5:
        print(f"  ... and {len(p['attestations']) - 5} more attestations.")
