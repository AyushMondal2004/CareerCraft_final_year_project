from typing import List, Dict, Set, Optional
import logging
import re

logger = logging.getLogger("careercraft.matcher")

# ---------- Expanded Synonyms Map ----------
# Maps common abbreviations/aliases → canonical form
_SKILL_SYNONYMS = {
    # Languages
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "golang": "go",
    "c sharp": "c#",
    "csharp": "c#",
    # Frameworks & Libraries
    "tf": "tensorflow",
    "reactjs": "react",
    "react.js": "react",
    "react js": "react",
    "nodejs": "node.js",
    "node": "node.js",
    "nextjs": "next.js",
    "next": "next.js",
    "vuejs": "vue.js",
    "vue": "vue.js",
    "expressjs": "express",
    "express.js": "express",
    "spring boot": "springboot",
    "sklearn": "scikit-learn",
    "sk-learn": "scikit-learn",
    # DevOps & Cloud
    "k8s": "kubernetes",
    "amazon web services": "aws",
    "google cloud platform": "gcp",
    "google cloud": "gcp",
    "microsoft azure": "azure",
    "ci/cd pipelines": "ci/cd",
    "continuous integration": "ci/cd",
    "continuous deployment": "ci/cd",
    # Databases
    "postgres": "postgresql",
    "mongo": "mongodb",
    "dynamodb": "aws dynamodb",
    "mysql": "mysql",
    "mssql": "sql server",
    # Other
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "rest api": "rest",
    "restful": "rest",
    "graphql api": "graphql",
}


def _normalize(skill: str) -> str:
    if not skill:
        return ""
    s = skill.lower().strip()
    # remove smart quotes and trailing punctuation
    s = s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.strip(" .,-")
    # map synonyms
    return _SKILL_SYNONYMS.get(s, s)


def _normalize_list(skills: Optional[List[str]]) -> List[str]:
    if not skills:
        return []
    return sorted({_normalize(s) for s in skills if isinstance(s, str) and s.strip()})


# ---------- Fuzzy comparison helper ----------
def _fuzzy_skill_match(resume_skill: str, job_skill: str, threshold: int = 80) -> bool:
    """
    Check if two normalized skill strings are a close-enough match.
    Uses rapidfuzz if available, otherwise falls back to exact match.
    Handles word-boundary containment for compound skills (e.g. 'react native' contains 'react').
    """
    if resume_skill == job_skill:
        return True

    # Word-boundary containment: check if one skill appears as a complete word
    # inside the other (e.g., "react" in "react native", "sql" in "postgresql" should NOT match)
    r_words = set(resume_skill.split())
    j_words = set(job_skill.split())
    # If the shorter skill's words are a subset of the longer skill's words, it's a match
    if j_words and j_words.issubset(r_words):
        return True
    if r_words and r_words.issubset(j_words):
        return True

    try:
        from rapidfuzz import fuzz
        score = fuzz.ratio(resume_skill, job_skill)
        return score >= threshold
    except ImportError:
        return False


def calculate_match(
    resume_skills: Optional[List[str]],
    job_skills: Optional[List[str]],
    priority_top_k: int = 0,
    priority_weight: float = 1.5
) -> Dict:
    """
    Enhanced matching logic with normalization, fuzzy comparison, and weighting.
    """
    r_list = _normalize_list(resume_skills)
    j_list = _normalize_list(job_skills)

    r_set: Set[str] = set(r_list)
    j_ordered: List[str] = list(j_list)  # keep order for priority

    if not j_ordered:
        return {"score": 0.0, "matched": [], "missing": [], "total": 0, "weighted_score": 0.0}

    matched = []
    missing = []

    for jskill in j_ordered:
        found = False
        for rskill in r_set:
            if _fuzzy_skill_match(rskill, jskill):
                found = True
                break
        if found:
            matched.append(jskill)
        else:
            missing.append(jskill)

    matched = sorted(matched)
    missing = sorted(missing)
    total = len(j_ordered)

    # Basic percent score
    score = round((len(matched) / total) * 100, 2)

    # Weighted score logic
    weighted_score = score
    if priority_top_k and priority_top_k > 0:
        points_total = 0.0
        points_earned = 0.0
        for idx, skill in enumerate(j_ordered):
            weight = priority_weight if idx < priority_top_k else 1.0
            points_total += weight
            if skill in matched:
                points_earned += weight
        weighted_score = round((points_earned / points_total) * 100, 2)

    return {
        "score": score,
        "matched": matched,
        "missing": missing,
        "total": total,
        "weighted_score": weighted_score
    }


# ---------- LLM-Powered JD Skill Extraction ----------
async def extract_jd_skills_llm(jd_text: str) -> List[str]:
    """
    Use the Groq LLM to extract all required/preferred skills from a job description.
    Falls back to the NLP pipeline (extract_skills_advanced) if the LLM call fails.
    """
    from app.services.llm_client import llm_client
    from app.services.nlp import extract_skills_advanced

    if not jd_text or not jd_text.strip():
        return []

    prompt = (
        "You are an expert technical recruiter matching resumes to job descriptions. "
        "Extract the KEY technical skills from the following job description.\n\n"
        "CRITICAL RULES:\n"
        "- Extract only skills that a candidate would realistically list on their resume\n"
        "- Each skill MUST be 1-3 words maximum (e.g., 'python', 'computer vision', 'deep learning')\n"
        "- Use standard, widely-recognized skill names only\n"
        "- Use lowercase for all skill names\n"
        "- Normalize to canonical short forms (e.g., 'aws' not 'amazon web services', "
        "'react' not 'react.js', 'k8s' or 'kubernetes')\n"
        "- Split compound items (e.g., 'Python/Java' → two separate skills)\n"
        "- Consolidate sub-topics into parent skills when appropriate:\n"
        "  * 'image segmentation', 'object detection', 'image processing' → just 'computer vision'\n"
        "  * 'model training', 'model evaluation', 'model optimization' → just 'machine learning'\n"
        "  * 'data preprocessing', 'data augmentation' → just 'data engineering'\n"
        "- Include soft skills only if they are prominent (e.g., 'leadership', 'communication')\n"
        "- Do NOT extract:\n"
        "  * Vague terms: 'coding', 'programming', 'research', 'generalists', 'stem'\n"
        "  * Workflow descriptions: 'annotation workflows', 'data pipelines', 'real-time vision pipelines'\n"
        "  * Job responsibilities or duties\n"
        "  * Degree names or years of experience\n"
        "  * Overly specific compound phrases (4+ words)\n\n"
        "Return a JSON object: {\"skills\": [\"python\", \"docker\", \"kubernetes\", \"computer vision\"]}\n\n"
        "--- JOB DESCRIPTION ---\n"
        f"{jd_text}\n"
        "--- END ---"
    )

    try:
        result = await llm_client.generate_json(
            prompt=prompt,
            system_role="You are a skill extraction engine. Extract only concise, resume-matchable skill names. Output valid JSON only.",
            max_tokens=1024,
            temperature=0.0
        )

        raw_skills = result.get("skills", [])

        if not raw_skills or not isinstance(raw_skills, list):
            logger.warning("LLM returned empty or invalid skills, falling back to NLP pipeline")
            return extract_skills_advanced(jd_text)

        # Post-process: normalize, deduplicate, and filter out junk
        # Reject skills that are too long (>4 words) or too vague
        _VAGUE_SKILLS = {
            "coding", "programming", "research", "generalists", "stem",
            "software", "technology", "technical", "engineering", "development",
            "building", "designing", "testing", "monitoring", "versioning",
            "preprocessing", "processing", "optimization", "evaluation",
            "deployment", "implementation", "collaboration", "mentoring",
        }

        normalized = set()
        for s in raw_skills:
            if not isinstance(s, str) or not s.strip():
                continue
            skill = _normalize(s)
            # Skip overly long phrases
            if len(skill.split()) > 4:
                continue
            # Skip vague single-word terms
            if skill in _VAGUE_SKILLS:
                continue
            normalized.add(skill)

        normalized = sorted(normalized)
        logger.info("LLM extracted %d skills from JD (after filtering)", len(normalized))
        return normalized

    except Exception as e:
        logger.error("LLM skill extraction failed: %s — falling back to NLP", e)
        return extract_skills_advanced(jd_text)