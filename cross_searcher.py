# -*- coding: utf-8 -*-
"""
Cross-Document Search & Entity Resolution Engine for Pisa Medieval Database.
Integrates:
- Anzianati del Comune (total_df.csv -> "Registro Anzianati (1344-1392)")
- Consiglio dei Savi (savi_standardized.csv -> "Registri Consiglio dei Savi (1370-1380)")
- Schedature Registri del Comune (Excel files in dati/schedature -> "Registro di Cancelleria [...]")
- Pergamene ASPi Digitalizzate (Word docx in dati/analisi -> "Pergamene Archivio di Stato di Pisa")
"""

import os
import glob
import re
import pandas as pd
import numpy as np
import docx

try:
    from rapidfuzz import fuzz
    HAS_RAPIDFUZZ = True
except ImportError:
    HAS_RAPIDFUZZ = False

# Honorifics and patronymic stopwords to ignore/strip during name matching
HONORIFICS_REGEX = re.compile(
    r'\b(ser|dompnus|don|maestro|magister|frate|del\s+fu|quondam|qm\.?|q\.?|d\.|leg\.?\s*doct\.?|notarius|notaro|cittadino\s+pisano)\b',
    re.IGNORECASE
)

# Known major Pisan families and Latin / dialectal variants
FAMILY_MAP = {
    'Gambacorta': ['gambacorta', 'gambacorti', 'gambacurtis', 'gambacurte'],
    'Galletti': ['galletti', 'galletto'],
    'Alliata': ['alliata', 'alliate', 'agliata', 'agliate', 'aliata'],
    'Visconti': ['visconti', 'viscontibus'],
    'Lanfranchi': ['lanfranchi', 'lanfrancis'],
    'Santoro': ['santoro', 'santori'],
    'Astarii': ['astarii', 'astaio', 'astarius'],
    'Bonconti': ['bonconti', 'buonconti'],
    'de Cascina': ['cascina', 'de cascina'],
    'de Vico': ['de vico', 'da vico'],
    'Da San Casciano': ['san casciano', 'casciano'],
    'Rosselmini': ['rosselmini', 'rosselminus'],
    'Bertalotti': ['bertalotti', 'bertalotto', 'bertaloctus', 'bertalocti', 'bartalotti', 'bartalotto', 'bartaloctus', 'bartalocti', 'barthalotti'],
    'Gatti': ['gatti', 'gactus'],
    'Papa': ['papa', 'pape'],
    'Albizzi': ['albizzi', 'albizo'],
    'Scorno': ['scorno', 'da scorno'],
    'Pugliesi': ['pugliesi'],
    'Falcone': ['falcone', 'falconis'],
    'Gaetani': ['gaetani', 'gaetanis']
}

MAJOR_FAMILIES = list(FAMILY_MAP.keys())

# Official political / institutional offices filter
OFFICIAL_OFFICES = [
    'priore', 'anziano', 'notaio', 'canc', 'savi', 'capitano', 'defensor', 'operaio', 'vicario', 'potesta', 'podesta', 'ambasciatore'
]


from urllib.parse import unquote

# Latin vs Volgare / Italian first name variants
FIRSTNAME_VARIANTS = {
    'filippus': 'filippo', 'philippus': 'filippo', 'philippo': 'filippo', 'filipus': 'filippo', 'filippi': 'filippo',
    'petrus': 'piero', 'petro': 'piero', 'pierus': 'piero', 'pietro': 'piero', 'petri': 'piero',
    'iohannes': 'giovanni', 'ihoannes': 'giovanni', 'johannes': 'giovanni', 'zane': 'giovanni', 'iohannis': 'giovanni', 'iohanni': 'giovanni',
    'andreas': 'andrea', 'andreus': 'andrea',
    'nicholaus': 'nicola', 'nicolaus': 'nicola', 'niccolò': 'nicola', 'niccolo': 'nicola',
    'laurentius': 'lorenzo', 'lorentius': 'lorenzo',
    'benedictus': 'benedetto', 'benedicti': 'benedetto',
    'bartholomeus': 'bartolomeo', 'bartolo': 'bartolomeo', 'bartalus': 'bartolomeo', 'bartholomei': 'bartolomeo',
    'iacobus': 'iacopo', 'jacobus': 'iacopo', 'jacopo': 'iacopo',
    'franciscus': 'francesco', 'francescus': 'francesco',
    'antonius': 'antonio',
    'ginus': 'gino', 'ghinus': 'gino',
    'nerius': 'nerio',
    'paulus': 'paolo',
    'cinus': 'cino', 'cynus': 'cino',
    'guilelmus': 'guglielmo', 'guglielmus': 'guglielmo',
    'mattheus': 'matteo', 'mateus': 'matteo',
    'stephanus': 'stefano',
    'lupus': 'luppo',
}


# Fast O(1) Lookups for Family and First Name Variants
FAMILY_VARIANT_LOOKUP = {}
for std_fam, variants in FAMILY_MAP.items():
    for var in variants:
        FAMILY_VARIANT_LOOKUP[var.lower()] = std_fam.lower()

FIRSTNAME_LOOKUP = {k.lower(): v.lower() for k, v in FIRSTNAME_VARIANTS.items()}


def clean_filename_display(path_or_str):
    """Returns only the basename of a file, converting %20 to spaces."""
    if not path_or_str:
        return ""
    fname = os.path.basename(str(path_or_str))
    fname = unquote(fname)
    return fname.replace('%20', ' ')


def clean_person_name(name_str):
    """Cleans honorifics, parentheses, and standardizes spaces for string comparison."""
    if pd.isna(name_str) or not str(name_str).strip():
        return ""
    cleaned = str(name_str).strip()
    cleaned = HONORIFICS_REGEX.sub('', cleaned)
    # Strip non-alphanumeric punctuation except hyphen and space
    cleaned = re.sub(r'[()\[\]{},;:]', ' ', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


def normalize_historical_name(name_str):
    """Normalizes Latin name variants and family variants to standardized Italian form using O(1) lookups."""
    if not name_str:
        return ""
    cleaned = clean_person_name(name_str).lower()
    words = cleaned.split()
    norm_words = [FIRSTNAME_LOOKUP.get(w, FAMILY_VARIANT_LOOKUP.get(w, w)) for w in words]
    return " ".join(norm_words)


def format_canonical_title(name_str):
    """Formats a raw Latin or Italian historical name into a clean, capitalized Italian canonical title."""
    if not name_str or str(name_str).startswith("Pergamena"):
        return name_str
    
    cleaned = clean_person_name(name_str)
    words = cleaned.split()
    if not words:
        return name_str
    
    first_w = words[0].lower()
    std_first = FIRSTNAME_LOOKUP.get(first_w, words[0]).capitalize()
    
    new_words = [std_first]
    for idx, w in enumerate(words[1:], 1):
        w_lower = w.lower()
        if w_lower in FIRSTNAME_LOOKUP and idx < len(words) - 1:
            pat_name = FIRSTNAME_LOOKUP[w_lower].capitalize()
            new_words.append(f"di {pat_name}")
        else:
            std_w = FAMILY_VARIANT_LOOKUP.get(w_lower, w_lower).capitalize()
            new_words.append(std_w)
            
    return " ".join(new_words)


def extract_year_from_text(text_str):
    """Attempts to find a 4-digit year (e.g. 1375) in text string."""
    if pd.isna(text_str):
        return None
    matches = re.findall(r'\b(13\d{2}|14\d{2})\b', str(text_str))
    if matches:
        try:
            return int(matches[0])
        except ValueError:
            return None
    return None


def calculate_similarity(query, target):
    """Computes fuzzy similarity percentage between query and target string using historical normalization."""
    if not query or not target:
        return 0.0
    
    q_norm = normalize_historical_name(query)
    t_norm = normalize_historical_name(target)
    return calculate_similarity_fast(q_norm, t_norm)


def is_person_name_record(nome):
    """Determines if a record's 'nome' field looks like a person's name vs a document title/summary."""
    if not nome:
        return False
    n = str(nome).strip()
    if n.startswith("Pergamena"):
        return False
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

    pos1 = [m.start() for m in re.finditer(r'\b' + re.escape(w1) + r'\w*', context_lower)]
    pos2 = [m.start() for m in re.finditer(r'\b' + re.escape(w2) + r'\w*', context_lower)]

    if not pos1 or not pos2:
        return False

    for p1 in pos1:
        for p2 in pos2:
            if abs(p1 - p2) <= max_dist:
                return True
    return False


def calculate_similarity_fast(q_norm, t_norm):
    """Fast similarity check between two pre-normalized name strings."""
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
        if HAS_RAPIDFUZZ:
            best_t = max((float(fuzz.ratio(q_w, tw)) for tw in t_words), default=0.0)
        else:
            from difflib import SequenceMatcher
            best_t = max((SequenceMatcher(None, q_w, tw).ratio() * 100.0 for tw in t_words), default=0.0)
        return round(best_t, 1)

    # Multi-word query matching (e.g. "bartolomeo bertalotti")
    # Match query words to candidate words using greedy 1-to-1 matching
    unused_t_indices = set(range(len(t_words)))
    word_scores = []
    for qw in q_words:
        best_w = 0.0
        best_t_idx = -1
        for idx in list(unused_t_indices):
            tw = t_words[idx]
            if qw == tw:
                sim = 100.0
            elif qw in tw or tw in qw:
                sim = (len(min(qw, tw, key=len)) / len(max(qw, tw, key=len))) * 100.0
            else:
                if HAS_RAPIDFUZZ:
                    raw_sim = float(fuzz.ratio(qw, tw))
                else:
                    from difflib import SequenceMatcher
                    raw_sim = SequenceMatcher(None, qw, tw).ratio() * 100.0
                
                # Apply length penalty if word length difference is significant
                l_min = len(min(qw, tw, key=len))
                l_max = len(max(qw, tw, key=len))
                if l_max - l_min >= 2:
                    sim = raw_sim * (l_min / l_max)
                else:
                    sim = raw_sim
            
            if sim > best_w:
                best_w = sim
                best_t_idx = idx

        if best_t_idx != -1:
            unused_t_indices.remove(best_t_idx)
        word_scores.append(best_w)

    min_word_score = min(word_scores)
    avg_word_score = sum(word_scores) / len(word_scores)

    # If any query word (e.g. surname) has a low match (< 60%), penalize heavily
    if min_word_score < 60.0:
        return round(min_word_score * 0.5, 1)

    first_name_match = word_scores[0]
    if first_name_match < 60.0:
        avg_word_score *= 0.6

    if HAS_RAPIDFUZZ:
        score_ratio = float(fuzz.ratio(q_norm, t_norm))
        score_token_sort = float(fuzz.token_sort_ratio(q_norm, t_norm))
        final_score = max(avg_word_score, score_ratio, score_token_sort)
    else:
        from difflib import SequenceMatcher
        final_score = max(avg_word_score, SequenceMatcher(None, q_norm, t_norm).ratio() * 100.0)

    if min_word_score < 75.0:
        final_score = min(final_score, min_word_score + 10.0)

    return round(final_score, 1)


def detect_family_from_name(canonical_name, raw_family=''):
    """Extracts a clean, valid family name without parentheses or punctuation."""
    if raw_family and pd.notna(raw_family):
        fam_clean = re.sub(r'[^\w\s]', '', str(raw_family)).strip()
        if len(fam_clean) > 1 and not fam_clean.isdigit():
            return fam_clean.capitalize()

    clean_n = re.sub(r'[^\w\s]', ' ', canonical_name.lower())

    for standard_fam, variants in FAMILY_MAP.items():
        for var in variants:
            if var in clean_n:
                return standard_fam

    raw_words = re.sub(r'[^\w\s]', ' ', canonical_name).split()
    if len(raw_words) >= 2:
        last_word = raw_words[-1].strip()
        if len(last_word) > 2 and last_word[0].isupper() and not last_word.isdigit():
            return last_word

    return "N.D."


class CrossDocumentRepository:
    def __init__(self, base_dir=None):
        if base_dir is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        self.base_dir = base_dir
        self.records = []
        self._is_loaded = False
        self._search_cache = {}
        self._consorteria_cache = {}

    def load_all(self):
        """Loads and unifies all 4 corpora into a single search index with detailed file locations."""
        if self._is_loaded and len(self.records) > 0:
            return self.records

        records = []

        # 1. Corpora 1: Anzianati del Comune di Pisa
        path_anziani = os.path.join(self.base_dir, 'total_df.csv')
        if os.path.exists(path_anziani):
            try:
                df_a = pd.read_csv(path_anziani)
                for idx, row in df_a.iterrows():
                    name = str(row.get('nome', '')).strip()
                    if not name or name.lower() == 'nan':
                        continue
                    year = row.get('anno', None)
                    try:
                        year = int(float(year)) if pd.notna(year) else None
                    except ValueError:
                        year = None

                    mandato_num = row.get('numero mandato', idx + 1)
                    records.append({
                        'id': f"ANZ_{idx}",
                        'corpus': 'Anzianati del Comune',
                        'corpus_code': 'ANZ',
                        'nome': name,
                        'nome_clean': clean_person_name(name),
                        'anno': year,
                        'ruolo': str(row.get('ruolo', 'Anziano/Priore')).strip(),
                        'quartiere': str(row.get('quartiere', '')).strip() if pd.notna(row.get('quartiere')) else '',
                        'famiglia': str(row.get('Famiglia', '')).strip() if 'Famiglia' in row and pd.notna(row.get('Famiglia')) else '',
                        'dettagli': f"Mandato {mandato_num} - Mesi: {row.get('mesi', '')}",
                        'note': str(row.get('nota', '')).strip() if pd.notna(row.get('nota')) else '',
                        'contesto': f"Attestato come {row.get('ruolo', '')} per {row.get('quartiere', '')} nel mandato {mandato_num} ({row.get('anno', '')}).",
                        'fonte': 'Registro degli Anzianati del Comune (1344-1392)',
                        'filename': 'Anziani del Comune di Pisa 1344-1392.xlsx',
                        'location': f"Mandato n. {mandato_num} ({row.get('anno', '')} {row.get('mesi', '')})"
                    })
            except Exception as e:
                print(f"Error loading Anzianati: {e}")

        # 2. Corpora 2: Consiglio dei Savi
        path_savi = os.path.join(self.base_dir, 'data', 'savi_standardized.csv')
        if os.path.exists(path_savi):
            try:
                df_s = pd.read_csv(path_savi)
                for idx, row in df_s.iterrows():
                    name = str(row.get('nome', '')).strip()
                    if not name or name.lower() == 'nan':
                        continue
                    year = row.get('anno', None)
                    try:
                        year = int(float(year)) if pd.notna(year) else None
                    except ValueError:
                        year = None

                    records.append({
                        'id': f"SAV_{idx}",
                        'corpus': 'Consiglio dei Savi',
                        'corpus_code': 'SAV',
                        'nome': name,
                        'nome_clean': clean_person_name(name),
                        'anno': year,
                        'ruolo': 'Membro Consiglio dei Savi',
                        'quartiere': str(row.get('quartiere', '')).strip() if pd.notna(row.get('quartiere')) else '',
                        'famiglia': str(row.get('famiglia', '')).strip() if pd.notna(row.get('famiglia')) else '',
                        'dettagli': f"Attestazioni Savi: {row.get('attestazioni_savi', 1)} - Mesi: {row.get('mesi', '')}",
                        'note': f"Nobile: {row.get('Nobile', 'No')}",
                        'contesto': f"Membro del Consiglio dei Savi nell'anno {year} per il quartiere {row.get('quartiere', '')}.",
                        'fonte': 'Registri Consiglio dei Savi (1370-1380)',
                        'filename': 'Consiglio dei Savi.xlsx',
                        'location': f"Anno {year} (Riga {idx + 2})"
                    })
            except Exception as e:
                print(f"Error loading Savi: {e}")

        # 3. Corpora 3: Schedature Registri del Comune
        path_schedature = os.path.join(self.base_dir, 'data', 'schedature')
        if not os.path.exists(path_schedature):
            path_schedature = os.path.join(self.base_dir, 'materiale aggiornamento cercatore', 'requisito', 'dati', 'schedature')
        
        if os.path.exists(path_schedature):
            excel_files = glob.glob(os.path.join(path_schedature, '*.xlsx'))
            for fpath in excel_files:
                clean_fname = clean_filename_display(fpath)
                display_title = clean_fname.replace('.xlsx', '')
                try:
                    xl = pd.ExcelFile(fpath)
                    for sheet in xl.sheet_names:
                        df_sched = xl.parse(sheet)
                        for idx, row in df_sched.iterrows():
                            regesto = str(row.get('Regesto', '')).strip() if pd.notna(row.get('Regesto')) else ''
                            attori = str(row.get('Attori', '')).strip() if pd.notna(row.get('Attori')) else ''
                            autore = str(row.get('Autore', '')).strip() if pd.notna(row.get('Autore')) else ''
                            dest = str(row.get('Destinatario Nome', '')).strip() if pd.notna(row.get('Destinatario Nome')) else ''
                            notaio = str(row.get('Notaio', '')).strip() if pd.notna(row.get('Notaio')) else ''
                            
                            date_str = str(row.get('Data IN STILE PISANO', row.get('Data', ''))).strip()
                            year = extract_year_from_text(date_str) or extract_year_from_text(regesto) or extract_year_from_text(clean_fname)

                            people_found = []
                            for f_val in [attori, autore, dest, notaio]:
                                if f_val and len(f_val) > 2 and f_val.lower() != 'nan':
                                    people_found.append(f_val)
                            
                            person_name = " | ".join(people_found) if people_found else (regesto[:60] if regesto else display_title)
                            pag_carta = str(row.get('Pagina', row.get('N. Carta', ''))).strip()

                            raw_role = str(row.get('Carica / Ufficio', '')).strip() if pd.notna(row.get('Carica / Ufficio')) else ''
                            if not raw_role or raw_role.lower() == 'nan':
                                raw_role = 'Attestazione in Registro di Cancelleria'

                            records.append({
                                'id': f"REG_{clean_fname}_{sheet}_{idx}",
                                'corpus': 'Registri Cancelleria',
                                'corpus_code': 'REG',
                                'nome': person_name,
                                'nome_clean': clean_person_name(person_name),
                                'anno': year,
                                'ruolo': raw_role,
                                'quartiere': '',
                                'famiglia': '',
                                'dettagli': f"{display_title} ({sheet}) - Pag./Carta: {pag_carta}",
                                'note': str(row.get('Note Documento', row.get('Note Pagina / Documento', ''))).strip() if pd.notna(row.get('Note Documento')) else '',
                                'contesto': regesto if regesto else str(row.get('Trascrizione', ''))[:200],
                                'fonte': f"Registro di Cancelleria ({display_title})",
                                'filename': clean_fname,
                                'location': f"Foglio '{sheet}' - Pag./Carta {pag_carta if pag_carta else idx + 2}"
                            })
                except Exception as e:
                    print(f"Error loading Schedatura Excel {clean_fname}: {e}")

        # 4. Corpora 4: Pergamene ASPi Digitalizzate
        path_pergamene = os.path.join(self.base_dir, 'data', 'analisi', 'Segnature pergamene ASPi digitalizzate.docx')
        if not os.path.exists(path_pergamene):
            path_pergamene = os.path.join(self.base_dir, 'materiale aggiornamento cercatore', 'requisito', 'dati', 'analisi', 'Segnature pergamene ASPi digitalizzate.docx')
        
        if os.path.exists(path_pergamene):
            try:
                doc = docx.Document(path_pergamene)
                curr_rec = None
                p_idx = 0
                for p in doc.paragraphs:
                    text = p.text.strip()
                    if not text:
                        continue
                    m = re.match(r'^(\d{5}[A-Z_]+)\s+(\d{4})?\s*(.*)', text)
                    if m:
                        if curr_rec:
                            records.append(curr_rec)
                        p_idx += 1
                        sig = m.group(1)
                        yr_str = m.group(2)
                        yr = int(yr_str) if yr_str else extract_year_from_text(text)
                        
                        header_text = m.group(3) if m.group(3) else text
                        curr_rec = {
                            'id': f"PERG_{sig}_{p_idx}",
                            'corpus': 'Pergamene ASPi',
                            'corpus_code': 'PERG',
                            'nome': f"Pergamena {sig}",
                            'nome_clean': clean_person_name(header_text),
                            'anno': yr,
                            'ruolo': 'Attestazione Diplomatica ASPi',
                            'quartiere': '',
                            'famiglia': '',
                            'dettagli': f"Segnatura ASPi: {sig}",
                            'note': '',
                            'contesto': text,
                            'fonte': f"Pergamene ASPi (Segnatura {sig})",
                            'filename': 'Segnature pergamene ASPi digitalizzate.docx',
                            'location': f"Segnatura: {sig} (Paragrafo {p_idx})"
                        }
                    else:
                        if curr_rec:
                            curr_rec['contesto'] += " " + text
                            names_found = re.findall(r'\b(?:ser|don|maestro|qm\.?|del fu)?\s*([A-Z][a-z]+(?:\s+(?:dei|de\'|de|di|da|del fu|qm\.?)\s+[A-Z][a-z]+){1,3})\b', text)
                            if names_found:
                                current_names = curr_rec['nome'].split(" | ") if not curr_rec['nome'].startswith("Pergamena") else []
                                for nf in names_found:
                                    if len(nf) > 4 and nf not in current_names and not nf.startswith("Ministero"):
                                        current_names.append(nf)
                                if current_names:
                                    curr_rec['nome'] = " | ".join(current_names[:5])
                                    curr_rec['nome_clean'] = clean_person_name(curr_rec['nome'])

                if curr_rec:
                    records.append(curr_rec)
            except Exception as e:
                print(f"Error loading Pergamene docx: {e}")

        # Precompute normalized names and lowercased context for fast search
        for rec in records:
            rec['nome_norm'] = normalize_historical_name(rec['nome'])
            rec['nome_clean_norm'] = normalize_historical_name(rec['nome_clean'])
            rec['contesto_lower'] = rec['contesto'].lower()

        self.records = records
        self._is_loaded = True
        return self.records

    def search(self, query, threshold=50.0, corpora_filter=None):
        """Executes a global cross-document search for query with caching."""
        records = self.load_all()
        if not query or not query.strip():
            return []

        q_strip = query.strip()
        cache_key = (q_strip.lower(), float(threshold), tuple(sorted(corpora_filter)) if corpora_filter else None)
        if cache_key in self._search_cache:
            return self._search_cache[cache_key]

        q_norm = normalize_historical_name(q_strip)
        q_clean = clean_person_name(q_strip).lower()
        q_words = [w for w in q_clean.split() if len(w) > 2]
        results = []

        for rec in records:
            if corpora_filter and rec['corpus_code'] not in corpora_filter:
                continue

            score_name = calculate_similarity_fast(q_norm, rec['nome_norm'])
            score_clean = calculate_similarity_fast(q_norm, rec['nome_clean_norm'])
            
            context_lower = rec['contesto_lower']
            context_match = check_context_proximity(context_lower, q_words, max_dist=75)

            score_context = 75.0 if context_match else 0.0
            max_score = max(score_name, score_clean, score_context)

            if max_score >= threshold:
                rec_copy = dict(rec)
                rec_copy['score'] = round(max_score, 1)

                if context_match and not is_person_name_record(rec['nome']):
                    pos = context_lower.find(q_words[0] if q_words else q_clean)
                    if pos != -1:
                        start_pos = max(0, pos - 15)
                        end_pos = min(len(rec['contesto']), pos + 45)
                        extracted_snippet = rec['contesto'][start_pos:end_pos].strip()
                        rec_copy['nome'] = q_strip
                        rec_copy['nome_clean'] = clean_person_name(q_strip)
                        rec_copy['dettagli'] += f" | Menzione in testo: '...{extracted_snippet}...'"

                results.append(rec_copy)

        results.sort(key=lambda x: (x['score'], x['anno'] if x['anno'] else 0), reverse=True)
        self._search_cache[cache_key] = results
        return results


def build_individual_profiles(attestations, max_year_gap=20, query=""):
    """Groups search attestations into coherent 'Individuo' entities."""
    if not attestations:
        return []

    q_clean = clean_person_name(query).lower() if query else ""
    q_words = [w for w in q_clean.split() if len(w) > 2]

    filtered_att = []
    for att in attestations:
        n_clean = att['nome_clean'].lower()
        n_norm = att.get('nome_norm', '').lower()
        if len(q_words) >= 2:
            target_text = (n_clean + " " + n_norm + " " + att['famiglia'].lower()).strip()
            q_fam = q_words[-1]
            q_fam_norm = FAMILY_VARIANT_LOOKUP.get(q_fam, q_fam)
            fam_match = (q_fam in target_text or q_fam_norm in target_text)
            if not fam_match:
                has_other_fam = any(fam.lower() in target_text for fam in MAJOR_FAMILIES if fam.lower() not in [q_fam, q_fam_norm])
                if has_other_fam:
                    continue
        filtered_att.append(att)

    if not filtered_att:
        filtered_att = attestations

    name_clusters = []
    for att in filtered_att:
        n_clean = att['nome_clean'].lower()
        matched_cluster = None
        
        for cluster in name_clusters:
            rep_clean = cluster[0]['nome_clean'].lower()
            sim = calculate_similarity(n_clean, rep_clean)
            if sim >= 75.0:
                matched_cluster = cluster
                break
        
        if matched_cluster is not None:
            matched_cluster.append(att)
        else:
            name_clusters.append([att])

    profiles = []
    for cluster in name_clusters:
        sorted_att = sorted(cluster, key=lambda x: (x['anno'] if x['anno'] is not None else 9999))
        
        current_gap_cluster = []
        for att in sorted_att:
            if not current_gap_cluster:
                current_gap_cluster.append(att)
                continue

            prev_year = current_gap_cluster[-1]['anno']
            curr_year = att['anno']

            if prev_year is not None and curr_year is not None:
                gap = abs(curr_year - prev_year)
                if gap > max_year_gap:
                    profiles.append(create_profile_object(current_gap_cluster, len(profiles) + 1, query))
                    current_gap_cluster = [att]
                    continue

            current_gap_cluster.append(att)

        if current_gap_cluster:
            profiles.append(create_profile_object(current_gap_cluster, len(profiles) + 1, query))

    profiles.sort(key=lambda p: (max((a.get('score', 0) for a in p['attestations']), default=0), p['attestations_count']), reverse=True)
    
    for idx, p in enumerate(profiles, 1):
        p['id'] = f"IND_{idx:02d}"

    return profiles


def create_profile_object(attestations_cluster, profile_index, query=""):
    """Formulates a structured Individuo entity card with warnings and metrics."""
    years = [a['anno'] for a in attestations_cluster if a['anno'] is not None]
    min_year = min(years) if years else None
    max_year = max(years) if years else None

    raw_roles = [a['ruolo'] for a in attestations_cluster if a['ruolo']]
    
    official_roles = []
    generic_roles = []
    for r in raw_roles:
        r_clean = str(r).strip()
        if not r_clean or r_clean.lower() in ['nan', 'none']:
            continue
        r_lower = r_clean.lower()
        if any(off in r_lower for off in OFFICIAL_OFFICES):
            if r_clean not in official_roles:
                official_roles.append(r_clean)
        else:
            if r_clean not in generic_roles:
                generic_roles.append(r_clean)

    roles = official_roles if official_roles else generic_roles

    quarters = sorted(list(set([a['quartiere'] for a in attestations_cluster if a['quartiere'] and a['quartiere'].strip()])))
    families = sorted(list(set([a['famiglia'] for a in attestations_cluster if a['famiglia'] and a['famiglia'].strip()])))

    names = [a['nome'] for a in attestations_cluster if a['nome']]
    canonical_name = ""
    if query:
        q_clean = query.lower().strip()
        for n in names:
            if q_clean in n.lower():
                canonical_name = n
                break
    if not canonical_name and names:
        valid_names = [n for n in names if not n.startswith("Pergamena")]
        canonical_name = valid_names[0] if valid_names else names[0]

    # Clean canonical_name of trailing parentheses or orphan punctuation and format into clean Italian
    canonical_name = clean_person_name(canonical_name)
    if canonical_name and not canonical_name.startswith("Pergamena"):
        canonical_name = format_canonical_title(canonical_name)
    if not canonical_name:
        canonical_name = f"Individuo {profile_index}"

    raw_fam = families[0] if families else ""
    detected_family = detect_family_from_name(canonical_name, raw_fam)

    warnings = []
    if min_year and max_year and (max_year - min_year) > 25:
        warnings.append(f"⚠️ Gap temporale esteso ({min_year}-{max_year}): possibile omonimia generazionale (es. padre e figlio).")
    
    if len(quarters) > 1:
        warnings.append(f"⚠️ Attestazioni in quartieri differenti: {', '.join(quarters)}.")

    confidence = 90.0
    if len(warnings) > 0:
        confidence -= len(warnings) * 15.0
    confidence = max(40.0, round(confidence, 1))

    return {
        'id': f"IND_{profile_index:02d}",
        'canonical_name': canonical_name,
        'family': detected_family,
        'start_year': min_year,
        'end_year': max_year,
        'attestations_count': len(attestations_cluster),
        'roles': roles,
        'quarters': quarters,
        'confidence_score': confidence,
        'warnings': warnings,
        'attestations': attestations_cluster
    }


def get_family_consorteria(family_name, repository):
    """Extracts all members and attestations belonging to a given family consorteria with caching."""
    if not family_name or not family_name.strip() or family_name == "N.D.":
        return {'family_name': '', 'total_attestations': 0, 'members': []}

    fam_clean = family_name.strip().lower()
    if hasattr(repository, '_consorteria_cache') and fam_clean in repository._consorteria_cache:
        return repository._consorteria_cache[fam_clean]

    # Collect all known variants for the requested family
    target_variants = {fam_clean}
    std_fam_name = FAMILY_VARIANT_LOOKUP.get(fam_clean, None)
    if std_fam_name:
        target_variants.add(std_fam_name.lower())
    for s_fam, vars_list in FAMILY_MAP.items():
        if s_fam.lower() == fam_clean or fam_clean in [v.lower() for v in vars_list]:
            target_variants.add(s_fam.lower())
            target_variants.update([v.lower() for v in vars_list])

    all_records = repository.load_all()

    matching_records = []
    for rec in all_records:
        rec_fam = rec.get('famiglia', '').lower()
        rec_name = rec.get('nome', '').lower()
        rec_norm = rec.get('nome_norm', '').lower()
        
        matched = False
        for v in target_variants:
            if v in rec_fam or v in rec_name or v in rec_norm:
                matched = True
                break
        if matched:
            matching_records.append(rec)

    member_map = {}
    for rec in matching_records:
        cname = rec['nome_clean']
        if not cname or len(cname) < 3:
            cname = rec['nome']
        if cname not in member_map:
            member_map[cname] = []
        member_map[cname].append(rec)

    members_summary = []
    for mname, atts in member_map.items():
        yrs = [a['anno'] for a in atts if a['anno'] is not None]
        m_min = min(yrs) if yrs else None
        m_max = max(yrs) if yrs else None
        
        raw_r = [a['ruolo'] for a in atts if a['ruolo']]
        clean_r = []
        for r in raw_r:
            if r and any(off in r.lower() for off in OFFICIAL_OFFICES):
                if r not in clean_r: clean_r.append(r)
        if not clean_r:
            clean_r = sorted(list(set(raw_r)))[:3]

        members_summary.append({
            'name': mname,
            'attestations_count': len(atts),
            'start_year': m_min,
            'end_year': m_max,
            'roles': clean_r,
            'sample_context': atts[0]['contesto'] if atts else ''
        })

    members_summary.sort(key=lambda x: x['attestations_count'], reverse=True)

    result = {
        'family_name': family_name,
        'total_attestations': len(matching_records),
        'members_count': len(members_summary),
        'members': members_summary,
        'records': matching_records
    }
    if hasattr(repository, '_consorteria_cache'):
        repository._consorteria_cache[fam_clean] = result
    return result


def compare_individuals(ind1, ind2):
    """Calculates parallel metrics and overlaps between two individuals."""
    if not ind1 or not ind2:
        return None

    overlap_start = None
    overlap_end = None
    if ind1['start_year'] and ind1['end_year'] and ind2['start_year'] and ind2['end_year']:
        overlap_start = max(ind1['start_year'], ind2['start_year'])
        overlap_end = min(ind1['end_year'], ind2['end_year'])

    has_overlap = (overlap_start is not None and overlap_end is not None and overlap_start <= overlap_end)

    common_roles = sorted(list(set(ind1['roles']) & set(ind2['roles'])))
    common_quarters = sorted(list(set(ind1['quarters']) & set(ind2['quarters'])))

    return {
        'has_temporal_overlap': has_overlap,
        'overlap_start': overlap_start if has_overlap else None,
        'overlap_end': overlap_end if has_overlap else None,
        'common_roles': common_roles,
        'common_quarters': common_quarters
    }
