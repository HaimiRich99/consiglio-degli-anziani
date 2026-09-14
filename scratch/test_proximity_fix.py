import sys
import os
import re
from rapidfuzz import fuzz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cross_searcher import (
    CrossDocumentRepository, build_individual_profiles,
    clean_person_name, normalize_historical_name, FIRSTNAME_LOOKUP, FAMILY_VARIANT_LOOKUP
)

def is_person_name_record(nome):
    """Determines if a record's 'nome' field looks like a person's name vs a document title/summary."""
    if not nome:
        return False
    n = str(nome).strip()
    if n.startswith("Pergamena"):
        return False
    # Document title indicators
    title_keywords = [
        "notifica", "controllo sociale", "seduta", "presa decisione", "vengono riassunti",
        "priore degli anziani", "il consiglio degli anziani", "il documento", "attraverso la mediazione",
        "il governo pisano", "i savi", "si continua", "cantiere", "priore degli", "il collegio",
        "l governo", "riforme politiche", "il nuovo priore", "manfredi buzzacarrino", "la commissione",
        "diplomazia", "interessante scelta", "opizzo falcone", "fuoriusciti", "documento molto",
        "pisa -", "gambacorta &", "pietro gambacorta comandante", "cittadinanza e", "comune ha",
        "anziani del comune //", "concessione di", "l'architettura", "verso carlo", "il tribunale",
        "l'ideologia", "la denuncia", "il fabbisogno", "consiglio del senato", "per medio:",
        "provvedimenti", "convocazione", "vinaioli", "articolo", "attori privati", "continuazione"
    ]
    n_lower = n.lower()
    if any(tk in n_lower for tk in title_keywords):
        return False
    if len(n) > 70 and (" | " not in n):
        return False
    return True


def check_context_proximity(context_lower, q_words, max_dist=75):
    """Checks if query words (e.g. first name and family name) appear within close proximity in context."""
    if not q_words or not context_lower:
        return False
    if len(q_words) == 1:
        return q_words[0] in context_lower

    w1 = q_words[0]
    w2 = q_words[-1]

    # Find positions of w1 (or variants)
    pos1 = [m.start() for m in re.finditer(r'\b' + re.escape(w1) + r'\w*', context_lower)]
    pos2 = [m.start() for m in re.finditer(r'\b' + re.escape(w2) + r'\w*', context_lower)]

    if not pos1 or not pos2:
        return False

    for p1 in pos1:
        for p2 in pos2:
            if abs(p1 - p2) <= max_dist:
                return True
    return False


def new_calculate_similarity_fast(q_norm, t_norm):
    if not q_norm or not t_norm:
        return 0.0

    if q_norm == t_norm or q_norm in t_norm:
        return 100.0

    q_words = [w for w in q_norm.split() if len(w) > 2]
    t_words = [w for w in t_norm.split() if len(w) > 2]

    if not q_words or not t_words:
        return 0.0

    if len(q_words) == 1:
        q_w = q_words[0]
        if any(q_w == tw for tw in t_words):
            return 100.0
        best_t = max((float(fuzz.ratio(q_w, tw)) for tw in t_words), default=0.0)
        return round(best_t, 1)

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

    if min_word_score < 60.0:
        return round(min_word_score * 0.5, 1)

    first_name_match = max((float(fuzz.ratio(q_words[0], tw)) for tw in t_words[:2]), default=0.0)
    for tw in t_words[:2]:
        if q_words[0] in tw or tw in q_words[0]:
            first_name_match = max(first_name_match, 100.0)

    if first_name_match < 60.0:
        avg_word_score *= 0.6

    score_ratio = float(fuzz.ratio(q_norm, t_norm))
    score_token_sort = float(fuzz.token_sort_ratio(q_norm, t_norm))

    final_score = max(avg_word_score, score_ratio, score_token_sort)
    return round(final_score, 1)


import cross_searcher
cross_searcher.calculate_similarity_fast = new_calculate_similarity_fast

# Test monkeypatched search
def custom_search(repo, query, threshold=50.0, corpora_filter=None):
    records = repo.load_all()
    if not query or not query.strip():
        return []

    q_strip = query.strip()
    q_norm = normalize_historical_name(q_strip)
    q_clean = clean_person_name(q_strip).lower()
    q_words = [w for w in q_clean.split() if len(w) > 2]
    results = []

    for rec in records:
        if corpora_filter and rec['corpus_code'] not in corpora_filter:
            continue

        score_name = new_calculate_similarity_fast(q_norm, rec['nome_norm'])
        score_clean = new_calculate_similarity_fast(q_norm, rec['nome_clean_norm'])

        context_lower = rec['contesto_lower']
        context_match = check_context_proximity(context_lower, q_words, max_dist=75)

        score_context = 75.0 if context_match else 0.0
        max_score = max(score_name, score_clean, score_context)

        if max_score >= threshold:
            rec_copy = dict(rec)
            rec_copy['score'] = round(max_score, 1)

            # If match came from context and rec['nome'] is a document title or non-person name, set target person's name
            if context_match and not is_person_name_record(rec['nome']):
                # Find position in context
                pos = context_lower.find(q_words[0] if q_words else q_clean)
                if pos != -1:
                    start_pos = max(0, pos - 15)
                    end_pos = min(len(rec['contesto']), pos + 45)
                    extracted_snippet = rec['contesto'][start_pos:end_pos].strip()
                    rec_copy['nome'] = q_strip # Assign the target person name
                    rec_copy['nome_clean'] = clean_person_name(q_strip)
                    rec_copy['dettagli'] += f" | Menzione in testo: '...{extracted_snippet}...'"

            results.append(rec_copy)

    results.sort(key=lambda x: (x['score'], x['anno'] if x['anno'] else 0), reverse=True)
    return results


repo = CrossDocumentRepository()
repo.load_all()

query = "Andrea Bonconti"
attestations = custom_search(repo, query, threshold=50.0)
print(f"Total attestations matched for '{query}': {len(attestations)}")
for i, a in enumerate(attestations):
    print(f"[{i+1}] Score: {a['score']} | Corpus: {a['corpus']} | Name: '{a['nome']}' | Anno: {a['anno']}")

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
        print(f"  - [{a['corpus']}] '{a['nome']}' (Anno: {a['anno']}, Score: {a.get('score')}) | Origine: {a['filename']}")
