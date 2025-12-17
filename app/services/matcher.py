from typing import List, Dict, Set, Optional

# Synonyms map (expand this list as you grow!)
_SKILL_SYNONYMS = {
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "tf": "tensorflow",
    "reactjs": "react",
    "nodejs": "node.js"
}

def _normalize(skill: str) -> str:
    if not skill:
        return ""
    s = skill.lower().strip()
    # remove extra punctuation
    s = s.replace("’", "'").replace("“", '"')
    s = s.strip(" .,-")
    # map synonyms
    return _SKILL_SYNONYMS.get(s, s)

def _normalize_list(skills: Optional[List[str]]) -> List[str]:
    if not skills:
        return []
    return sorted({_normalize(s) for s in skills if isinstance(s, str) and s.strip()})

def calculate_match(
    resume_skills: Optional[List[str]],
    job_skills: Optional[List[str]],
    priority_top_k: int = 0,
    priority_weight: float = 1.5
) -> Dict:
    """
    Enhanced matching logic with normalization and weighting.
    """
    r_list = _normalize_list(resume_skills)
    j_list = _normalize_list(job_skills)

    r_set: Set[str] = set(r_list)
    j_set: List[str] = list(j_list)  # keep order for priority

    if not j_set:
        return {"score": 0.0, "matched": [], "missing": [], "total": 0, "weighted_score": 0.0}

    matched = sorted(list(r_set.intersection(set(j_set))))
    missing = sorted(list(set(j_set).difference(r_set)))
    total = len(j_set)

    # Basic percent score
    score = round((len(matched) / total) * 100, 2)

    # Weighted score logic
    weighted_score = score
    if priority_top_k and priority_top_k > 0:
        points_total = 0.0
        points_earned = 0.0
        for idx, skill in enumerate(j_set):
            weight = priority_weight if idx < priority_top_k else 1.0
            points_total += weight
            if skill in r_set:
                points_earned += weight
        weighted_score = round((points_earned / points_total) * 100, 2)

    return {
        "score": score,
        "matched": matched,
        "missing": missing,
        "total": total,
        "weighted_score": weighted_score
    }