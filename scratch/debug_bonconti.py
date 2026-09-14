import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cross_searcher import CrossDocumentRepository, build_individual_profiles, calculate_similarity

print("Initializing repository...")
repo = CrossDocumentRepository()
repo.load_all()

query = "Andrea Bonconti"
print(f"\n--- Searching for: '{query}' ---")
attestations = repo.search(query, threshold=45.0)
print(f"Total raw attestations found: {len(attestations)}")

print("\nListing all raw attestations matched:")
for i, a in enumerate(attestations):
    print(f"[{i+1}] Score: {a['score']} | Corpus: {a['corpus']} | Name: '{a['nome']}' | CleanName: '{a['nome_clean']}' | Fam: '{a['famiglia']}' | Anno: {a['anno']}")
    print(f"    Contesto snippet: {a['contesto'][:120]}...")

print("\n--- Building Individual Profiles ---")
profiles = build_individual_profiles(attestations, max_year_gap=20, query=query)
print(f"Total profiles created: {len(profiles)}")

for p in profiles:
    print(f"\n================ PROFILE {p['id']} ================")
    print(f"Canonical Name: '{p['canonical_name']}'")
    print(f"Family: '{p['family']}'")
    print(f"Period: {p['start_year']} - {p['end_year']}")
    print(f"Attestations Count: {p['attestations_count']}")
    print(f"Roles: {p['roles']}")
    print(f"Quarters: {p['quarters']}")
    print("Attestations included:")
    for a in p['attestations']:
        print(f"  - [{a['corpus']}] '{a['nome']}' (Clean: '{a['nome_clean']}') | Anno: {a['anno']} | Score: {a.get('score')}")
