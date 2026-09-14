import sys
import os
import re
from rapidfuzz import fuzz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cross_searcher import CrossDocumentRepository, normalize_historical_name, clean_person_name, MAJOR_FAMILIES

def calculate_similarity_fast_fixed(q_norm, t_norm):
    if not q_norm or not t_norm:
        return 0.0

    if q_norm == t_norm or q_norm in t_norm:
        return 100.0

    q_words = [w for w in q_norm.split() if len(w) > 2]
    t_words = [w for w in t_norm.split() if len(w) > 2]

    if not q_words or not t_words:
        return 0.0

    # If single word query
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
        # Check substring match in target tokens if token is longer (e.g. "boncontis", "bonconte")
        for tw in t_words:
            if qw in tw or tw in qw:
                sub_score = (len(min(qw, tw, key=len)) / len(max(qw, tw, key=len))) * 100.0
                best_w = max(best_w, sub_score)
        word_scores.append(best_w)

    min_word_score = min(word_scores)
    avg_word_score = sum(word_scores) / len(word_scores)

    # If any query word has less than 60% match in target name tokens, it's missing a core component
    if min_word_score < 60.0:
        return round(min_word_score * 0.5, 1)

    # Calculate overall string ratios
    score_ratio = float(fuzz.ratio(q_norm, t_norm))
    score_token_sort = float(fuzz.token_sort_ratio(q_norm, t_norm))

    final_score = max(avg_word_score, score_ratio, score_token_sort)
    return round(final_score, 1)

# Test function on sample names
test_pairs = [
    ("andrea bonconti", "andrea bonconti"),
    ("andrea bonconti", "andreas iannis boncontis"),
    ("andrea bonconti", "andreas bonconte"),
    ("andrea bonconti", "andrea da vico"),
    ("andrea bonconti", "andrea gambacorta"),
    ("andrea bonconti", "bonaccorso bonconti"),
    ("andrea bonconti", "francesco bonconti"),
    ("andrea bonconti", "ludovico andrea bonconti"),
    ("andrea bonconti", "tomasus bonuccii"),
]

print("--- TESTING FIXED SIMILARITY FUNCTION ---")
for q, t in test_pairs:
    score = calculate_similarity_fast_fixed(q, t)
    print(f"'{q}' vs '{t}' -> Score: {score}")
