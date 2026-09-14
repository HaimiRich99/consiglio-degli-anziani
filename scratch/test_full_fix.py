import sys
import os
import re
from rapidfuzz import fuzz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cross_searcher import CrossDocumentRepository, build_individual_profiles, calculate_similarity_fast

# Let's test monkeypatching calculate_similarity_fast in cross_searcher
def new_calculate_similarity_fast(q_norm, t_norm):
    if not q_norm or not t_norm:
        return 0.0

    if q_norm == t_norm or q_norm in t_norm:
        return 100.0

    q_words = [w for w in q_norm.split() if len(w) > 2]
    t_words = [w for w in t_norm.split() if len(w) > 2]

    if not q_words or not t_words:
        return 0.0

    # Single word query
    if len(q_words) == 1:
        q_w = q_words[0]
        if any(q_w == tw for tw in t_words):
            return 100.0
        best_t = max((float(fuzz.ratio(q_w, tw)) for tw in t_words), default=0.0)
        return round(best_t, 1)

    # Multi-word query (e.g. "andrea bonconti")
    word_scores = []
    for qw in q_words:
        best_w = max((float(fuzz.ratio(qw, tw)) for tw in t_words), default=0.0)
        for tw in t_words:
            if qw in tw or tw in qw:
                sub_score = (len(min(qw, tw, key=len)) / len(max(qw, tw, key=len))) * 100.0
                best_w = max(best_w, sub_score)
        word_scores.append(best_w)

    min_word_score = min(word_scores)
    avg_word_score = sum(word_scores) / len(word_scores)

    # If any query word is not matched well in target tokens, heavily penalize
    if min_word_score < 60.0:
        return round(min_word_score * 0.5, 1)

    # If primary first name differs (e.g., Ludovico vs Andrea)
    first_name_match = max((float(fuzz.ratio(q_words[0], tw)) for tw in t_words[:2]), default=0.0)
    for tw in t_words[:2]:
        if q_words[0] in tw or tw in q_words[0]:
            first_name_match = max(first_name_match, 100.0)

    if first_name_match < 60.0:
        # Penalize if target has a different primary first name (e.g. Ludovicus Andree Boncontis)
        avg_word_score *= 0.6

    score_ratio = float(fuzz.ratio(q_norm, t_norm))
    score_token_sort = float(fuzz.token_sort_ratio(q_norm, t_norm))

    final_score = max(avg_word_score, score_ratio, score_token_sort)
    return round(final_score, 1)


import cross_searcher
cross_searcher.calculate_similarity_fast = new_calculate_similarity_fast

repo = CrossDocumentRepository()
repo.load_all()

query = "Andrea Bonconti"
attestations = repo.search(query, threshold=45.0)
print(f"Total attestations matched for '{query}': {len(attestations)}")
for i, a in enumerate(attestations):
    print(f"[{i+1}] Score: {a['score']} | Corpus: {a['corpus']} | Name: '{a['nome']}' | CleanName: '{a['nome_clean']}' | Anno: {a['anno']}")

profiles = build_individual_profiles(attestations, max_year_gap=20, query=query)
print(f"\nTotal profiles created for '{query}': {len(profiles)}")
for p in profiles:
    print(f"\n=== PROFILE {p['id']} ===")
    print(f"Canonical Name: '{p['canonical_name']}'")
    print(f"Family: '{p['family']}'")
    print(f"Period: {p['start_year']} - {p['end_year']}")
    print(f"Attestations Count: {p['attestations_count']}")
    print(f"Roles: {p['roles']}")
    for a in p['attestations']:
        print(f"  - [{a['corpus']}] '{a['nome']}' (Anno: {a['anno']}, Score: {a.get('score')})")
