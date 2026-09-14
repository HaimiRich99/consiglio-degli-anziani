import sys
import os
import re
from rapidfuzz import fuzz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scratch.test_proximity_fix import custom_search, new_calculate_similarity_fast, repo
from cross_searcher import build_individual_profiles, calculate_similarity

for q in ["Benedetto Gambacorta", "Pietro Gambacorta", "Bonconti", "Gambacorta"]:
    atts = custom_search(repo, q, threshold=50.0)
    profs = build_individual_profiles(atts, max_year_gap=20, query=q)
    print(f"\n================ QUERY: '{q}' ================")
    print(f"Matched attestations: {len(atts)} | Created profiles: {len(profs)}")
    for p in profs[:5]:
        print(f"  - [{p['id']}] {p['canonical_name']} ({p['start_year'] or '?'}-{p['end_year'] or '?'}, {p['attestations_count']} atts)")
