# app/services/nlp.py
"""
Advanced NLP utilities for CareerCraft backend.

Features:
- clean_text
- parse_sections (heuristic segmentation of resume text)
- extract_contact_info (email, phone)
- extract_experience_years (heuristic)
- load_skill_taxonomy (JSON-driven)
- phrase-matcher skill extraction (spaCy PhraseMatcher)
- fuzzy matching (rapidfuzz) for misspellings
- semantic matching (sentence-transformers) for paraphrase detection
- normalize_skill, canonicalize results
- build_structured_resume (aggregate output for storing & LLM consumption)

Notes:
- Requires spaCy model (en_core_web_sm or larger) and sentence-transformers for embeddings.
- If heavy models aren't available, code falls back to lighter methods (regex + keyword matching).
"""

from __future__ import annotations
import re
import json
import os
from typing import List, Dict, Any, Optional, Tuple, Set

# NLP libs
try:
    import spacy
    from spacy.matcher import PhraseMatcher
except Exception:
    spacy = None
    PhraseMatcher = None

# Fuzzy
try:
    from rapidfuzz import fuzz
except Exception:
    fuzz = None

# Embeddings
try:
    from sentence_transformers import SentenceTransformer, util
except Exception:
    SentenceTransformer = None
    util = None

# ---------- Config ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SKILL_FILE = os.path.join(BASE_DIR, "skill_taxonomy.json")  # create/maintain this
SPACY_MODEL = os.environ.get("SPACY_MODEL", "en_core_web_sm")
EMBEDDING_MODEL_NAME = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")  # small & fast

# Tuning thresholds
FUZZY_RATIO_THRESHOLD = 85       # rapidfuzz threshold for token-level fuzzy
SEMANTIC_SIM_THRESHOLD = 0.60    # cosine similarity threshold for semantic match (tuneable)

# ---------- Load spaCy ----------
_nlp = None
_phrase_matcher = None

def _init_spacy():
    global _nlp, _phrase_matcher
    if spacy is None:
        return
    if _nlp is None:
        try:
            _nlp = spacy.load(SPACY_MODEL)
        except OSError:
            # if model not present, instruct user to download
            print(f"⚠️ spaCy model '{SPACY_MODEL}' not found. Run: python -m spacy download {SPACY_MODEL}")
            _nlp = None
            return
    if _phrase_matcher is None:
        _phrase_matcher = PhraseMatcher(_nlp.vocab, attr="LOWER")

_init_spacy()

# ---------- Load embedding model ----------
_embedding_model = None

def _init_embeddings():
    global _embedding_model
    if SentenceTransformer is None:
        return
    if _embedding_model is None:
        try:
            _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        except Exception as e:
            print("⚠️ Could not load embedding model:", e)
            _embedding_model = None

_init_embeddings()

# ---------- Utility helpers ----------
def clean_text(text: Optional[str]) -> str:
    """Clean and normalize whitespace, remove weird unicode and repetitive newlines."""
    if not text:
        return ""
    # Normalize newlines and carriage returns
    text = text.replace("\r", "\n")
    # Remove multiple newlines/tabs/spaces
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n\n", text)
    text = text.strip()
    return text

EMAIL_RE = re.compile(r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)")
PHONE_RE = re.compile(r"(\+?\d{1,3}[-.\s]?)?(\(?\d{2,4}\)?[-.\s]?)?\d{6,10}")

def extract_contact_info(text: str) -> Dict[str, Optional[str]]:
    """Extract email and phone heuristically from text."""
    text = text or ""
    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)
    email = email_match.group(1) if email_match else None
    phone = phone_match.group(0) if phone_match else None
    # Clean phone
    if phone:
        phone = re.sub(r"[^\d+]", "", phone)
    return {"email": email, "phone": phone}

def extract_experience_years(text: str) -> Optional[float]:
    """
    Very naive heuristic: look for patterns like 'X years' or date ranges '2019 - 2022'.
    Returns estimated total years (float) or None.
    """
    if not text:
        return None
    # look for explicit 'X years'
    m = re.search(r"(\d+(?:\.\d+)?)\s+years?", text.lower())
    if m:
        try:
            return float(m.group(1))
        except Exception:
            pass
    # look for date ranges - count distinct years
    years = re.findall(r"(19|20)\d{2}", text)
    if years:
        years_int = [int(y) for y in years]
        if len(years_int) >= 2:
            span = max(years_int) - min(years_int)
            return float(span)
    return None

# ---------- Skill taxonomy loader ----------
def load_skill_taxonomy(skill_file: str = DEFAULT_SKILL_FILE) -> Set[str]:
    """Load skill taxonomy from JSON or fallback to a small default set."""
    if os.path.exists(skill_file):
        try:
            with open(skill_file, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                # accept list or dict
                if isinstance(data, dict):
                    skills = set(k.lower() for k in data.keys())
                elif isinstance(data, list):
                    skills = set(s.lower() for s in data)
                else:
                    skills = set()
                return skills
        except Exception as e:
            print("⚠️ Failed to load skill taxonomy:", e)
    # fallback minimal set
    return {
        "python", "java", "c++", "javascript", "typescript", "html", "css",
        "react", "angular", "node.js", "django", "fastapi", "flask",
        "sql", "postgresql", "mongodb", "docker", "kubernetes", "aws",
        "azure", "gcp", "git", "linux", "machine learning", "deep learning",
        "nlp", "tensorflow", "pytorch", "pandas", "numpy", "scikit-learn"
    }

_SKILL_TAXONOMY = load_skill_taxonomy()

# ---------- PhraseMatcher setup ----------
def _register_phrase_matcher(skills: Optional[Set[str]] = None):
    """Add skills to spaCy PhraseMatcher for multi-word phrase matching."""
    global _phrase_matcher, _nlp
    if spacy is None or _nlp is None:
        return
    skills = skills or _SKILL_TAXONOMY
    patterns = []
    for skill in skills:
        # create phrase doc
        doc = _nlp.make_doc(skill)
        patterns.append(doc)
    _phrase_matcher = PhraseMatcher(_nlp.vocab, attr="LOWER")
    _phrase_matcher.add("SKILL", patterns)

_register_phrase_matcher()

# ---------- Embedding helpers ----------
def embed_texts(texts: List[str]) -> Optional[List[List[float]]]:
    """Compute embeddings for a list of texts. Returns None if model unavailable."""
    if _embedding_model is None:
        _init_embeddings()
    if _embedding_model is None:
        return None
    return _embedding_model.encode(texts, convert_to_numpy=True, show_progress_bar=False)

def semantic_similarity(a: str, b: str) -> Optional[float]:
    """Return cosine similarity between two strings if embedding model available."""
    if _embedding_model is None:
        _init_embeddings()
    if _embedding_model is None:
        return None
    emb = _embedding_model.encode([a, b], convert_to_numpy=True, show_progress_bar=False)
    sim = util.cos_sim(emb[0], emb[1]).item()
    return float(sim)

# ---------- Skill extraction core ----------
def normalize_skill(skill: str) -> str:
    """Normalize a detected skill to lower-case trimmed form."""
    return skill.lower().strip()

def fuzzy_match_tokens(text_tokens: Set[str], skills: Set[str], threshold: int = FUZZY_RATIO_THRESHOLD) -> Set[str]:
    """Token-level fuzzy matching using rapidfuzz."""
    found = set()
    if fuzz is None:
        return found
    for token in text_tokens:
        for skill in skills:
            # compare token to skill; for multi-word skills, skip here
            if " " in skill:
                continue
            score = fuzz.ratio(token, skill)
            if score >= threshold:
                found.add(skill)
    return found

def phrase_match(text: str, skills: Set[str]) -> Set[str]:
    """Use spaCy PhraseMatcher to find skills (multi-word and exact phrases)."""
    found = set()
    if _phrase_matcher is None or _nlp is None:
        return found
    doc = _nlp(text)
    matches = _phrase_matcher(doc)
    for _, start, end in matches:
        span = doc[start:end].text
        found.add(normalize_skill(span))
    return found

def keyword_regex_match(text: str, skills: Set[str]) -> Set[str]:
    """Regex whole-word matching for skills (handles multi-word via \b)."""
    found = set()
    text_lower = text.lower()
    for skill in skills:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, text_lower):
            found.add(skill)
    return found

def semantic_skill_match(text: str, skills: Set[str], top_k: int = 5) -> Set[str]:
    """
    Compute semantic similarity between text and each skill phrase; return those above threshold.
    This is slower and optional; use when embedding model is available.
    """
    if _embedding_model is None:
        return set()
    # create short contexts: compare entire text to each skill phrase
    # compute embeddings for skills in batch to be efficient
    try:
        skill_list = list(skills)
        text_emb = _embedding_model.encode([text], convert_to_numpy=True, show_progress_bar=False)[0]
        skill_embs = _embedding_model.encode(skill_list, convert_to_numpy=True, show_progress_bar=False)
        sims = util.cos_sim(text_emb, skill_embs)[0].cpu().tolist()
        matched = {skill_list[i] for i, s in enumerate(sims) if s >= SEMANTIC_SIM_THRESHOLD}
        return matched
    except Exception:
        return set()

def extract_skills_advanced(text: str, skill_taxonomy: Optional[Set[str]] = None,
                            use_fuzzy: bool = True, use_semantic: bool = True) -> List[str]:
    """
    Advanced skill extraction pipeline that combines:
    1) phrase matcher (spaCy) for multiword skills
    2) regex keyword matching
    3) fuzzy token matching
    4) semantic matching (embedding-based)
    Returns unique normalized skills.
    """
    text = clean_text(text)
    skills = skill_taxonomy or _SKILL_TAXONOMY
    result: Set[str] = set()

    # 1) phrase matching (multi-word)
    try:
        result |= phrase_match(text, skills)
    except Exception:
        pass

    # 2) keyword regex (covers single & multi-word)
    try:
        result |= {normalize_skill(s) for s in keyword_regex_match(text, skills)}
    except Exception:
        pass

    # 3) token-level fuzzy matching
    if use_fuzzy and fuzz is not None:
        tokens = set(re.findall(r"\b[a-zA-Z+#+.0-9\-]+\b", text.lower()))
        result |= fuzzy_match_tokens(tokens, skills)

    # 4) semantic matching (optional)
    if use_semantic and _embedding_model is not None:
        try:
            sem_matches = semantic_skill_match(text, skills)
            result |= {normalize_skill(s) for s in sem_matches}
        except Exception:
            pass

    # Normalize and return sorted list
    normalized = sorted({normalize_skill(s) for s in result})
    return normalized

# ---------- Section segmentation ----------
# app/services/nlp.py

SECTION_HEADERS = [
    "experience", "work experience", "professional experience",
    "internships", "internship experience",  # <--- ADD THESE
    "projects", "academic projects",
    "skills", "technical skills",
    "education", "qualifications",
    "certifications", "achievements",
    "summary", "objective"
]

def parse_sections(text: str) -> Dict[str, str]:
    """
    Heuristic segmentation of resume into sections. Returns dict header->content.
    It looks for common section headers and splits accordingly.
    """
    text = clean_text(text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    lower = [ln.lower() for ln in lines]
    sections = {}
    cur_header = "header"
    sections[cur_header] = []
    for idx, ln in enumerate(lines):
        low = lower[idx]
        matched_header = None
        for header in SECTION_HEADERS:
            if re.match(rf"^{re.escape(header)}\b", low):
                matched_header = header
                break
        if matched_header:
            cur_header = matched_header
            sections[cur_header] = []
        else:
            sections[cur_header].append(ln)
    # join lines
    return {k: "\n".join(v) for k, v in sections.items()}

# ---------- Build structured resume ----------
def build_structured_resume(raw_text: str, skill_taxonomy: Optional[Set[str]] = None) -> Dict[str, Any]:
    """
    Run full pipeline and return structured JSON:
    {
      name, email, phone, summary, sections: {...},
      skills: [...], experience_years: float or None, embeddings(optional)
    }
    """
    text = clean_text(raw_text)
    contact = extract_contact_info(text)
    sections = parse_sections(text)
    # name detection via spaCy NER (PERSON) first line fallback
    name = None
    if _nlp is not None:
        try:
            doc = _nlp(text[:500])  # scan first 500 chars
            persons = [ent.text for ent in doc.ents if ent.label_ == "PERSON"]
            if persons:
                name = persons[0]
        except Exception:
            name = None
    if not name:
        # heuristic: first non-empty line with 2 words
        first_lines = [ln for ln in text.splitlines() if ln.strip()]
        if first_lines:
            cand = first_lines[0]
            if len(cand.split()) <= 5:
                name = cand.strip()
    # skills: combine sections['skills'] and global extraction
    skills_section = sections.get("skills", "")
    skills_from_section = extract_skills_advanced(skills_section or "", skill_taxonomy, use_fuzzy=True, use_semantic=False)
    skills_from_body = extract_skills_advanced(text, skill_taxonomy, use_fuzzy=True, use_semantic=True)
    skills = sorted(set(skills_from_section) | set(skills_from_body))

    experience_years = extract_experience_years(text)
    summary = sections.get("summary", "") or "\n".join((sections.get("header", "")).split("\n")[:5])

    # compute an overall embedding for resume summary if model exists
    embedding = None
    try:
        if _embedding_model is not None:
            emb = _embedding_model.encode([summary], convert_to_numpy=True, show_progress_bar=False)
            embedding = emb[0].tolist()
    except Exception:
        embedding = None

    return {
        "name": name,
        "email": contact.get("email"),
        "phone": contact.get("phone"),
        "summary": summary,
        "sections": sections,
        "skills": skills,
        "experience_years": experience_years,
        "embedding": embedding,
    }

# ---------- Example usage helper ----------
if __name__ == "__main__":
    SAMPLE = """
    John Doe
    Email: john.doe@example.com | +91 98765 43210
    Summary:
    Data Scientist with 3 years experience in Python, pandas and machine learning.
    Experience:
    Software Engineer at Acme (2019-2021)
    Projects:
    - Forecasting with tensorflow and keras
    Skills:
    Python, Pandas, Machine Learning, TensorFlow, SQL
    """
    print("Loading taxonomy with", len(_SKILL_TAXONOMY), "skills")
    data = build_structured_resume(SAMPLE)
    import pprint
    pprint.pprint(data, width=120)
