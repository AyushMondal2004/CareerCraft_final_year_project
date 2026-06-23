import logging
import asyncio
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
from urllib.parse import quote_plus

from app.config import settings
from app.services.llm_client import llm_client

logger = logging.getLogger("careercraft.recommender")

# Tuneables
CACHE_TTL_DAYS = getattr(settings, "RECOMMENDER_CACHE_TTL_DAYS", 7)
MAX_PARALLEL = getattr(settings, "RECOMMENDER_MAX_PARALLEL", 4)

_semaphore = asyncio.Semaphore(MAX_PARALLEL)


def _normalize_skill(skill: str) -> str:
    return (skill or "").lower().strip()


def _dedupe_resources(resources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for r in resources:
        url = r.get("url") or ""
        if url in seen:
            continue
        seen.add(url)
        out.append(r)
    return out


# ---------- Well-known resource URL builders ----------

def _build_youtube_search(skill: str) -> str:
    return f"https://www.youtube.com/results?search_query={quote_plus(skill + ' full course tutorial')}"


def _build_google_search(skill: str, suffix: str = "documentation") -> str:
    return f"https://www.google.com/search?q={quote_plus(skill + ' ' + suffix)}"


# ---------- LLM-Powered Resource Generation ----------

async def _generate_resources_llm(skill: str) -> List[Dict[str, Any]]:
    """
    Ask the Groq LLM to generate a curated list of learning resources for a skill.
    Returns structured resource dicts with title, url, type, source, and difficulty.
    """

    prompt = f"""You are a senior career coach and technical educator.
A candidate needs to learn **{skill}**. Generate a curated list of 6-8 high-quality learning resources.

CRITICAL RULES:
- Only suggest REAL, well-known platforms and websites that definitely exist
- For documentation: use official docs sites (e.g., docs.python.org, reactjs.org, developer.mozilla.org)
- For videos: use YouTube search URLs in this exact format: https://www.youtube.com/results?search_query=<encoded+query>
- For courses: use platforms like freeCodeCamp.org, coursera.org, udemy.com, codecademy.com, khanacademy.org
- For articles: use sites like geeksforgeeks.org, w3schools.com, medium.com, dev.to, realpython.com
- For practice: use sites like leetcode.com, hackerrank.com, exercism.org, codewars.com
- Do NOT invent specific article/page URLs that might not exist — link to the platform's main page or search page
- Include a MIX of difficulty levels (beginner, intermediate, advanced)
- Each resource must have a clear, descriptive title

Return STRICT JSON:
{{
  "resources": [
    {{
      "title": "<descriptive title>",
      "url": "<real URL>",
      "type": "<one of: Documentation, Video, Course, Article, Practice>",
      "source": "<platform name, e.g. YouTube, freeCodeCamp, MDN>",
      "difficulty": "<one of: beginner, intermediate, advanced>"
    }}
  ]
}}"""

    try:
        async with _semaphore:
            result = await llm_client.generate_json(
                prompt=prompt,
                system_role=(
                    "You are a learning resource curator. "
                    "Only suggest real, verified platforms. Output valid JSON only."
                ),
                max_tokens=1500,
                temperature=0.3,
            )

        raw = result.get("resources", [])
        if not isinstance(raw, list) or not raw:
            raise ValueError("LLM returned empty or invalid resources")

        # Validate and clean each resource
        valid_types = {"Documentation", "Video", "Course", "Article", "Practice"}
        valid_difficulties = {"beginner", "intermediate", "advanced"}
        cleaned = []

        for r in raw:
            if not isinstance(r, dict):
                continue
            title = str(r.get("title", "")).strip()
            url = str(r.get("url", "")).strip()
            rtype = str(r.get("type", "Article")).strip()
            source = str(r.get("source", "Web")).strip()
            difficulty = str(r.get("difficulty", "beginner")).strip().lower()

            if not title or not url or not url.startswith("http"):
                continue
            if rtype not in valid_types:
                rtype = "Article"
            if difficulty not in valid_difficulties:
                difficulty = "beginner"

            cleaned.append({
                "title": title[:200],
                "url": url[:500],
                "type": rtype,
                "source": source[:50],
                "difficulty": difficulty,
            })

        if cleaned:
            return _dedupe_resources(cleaned)

        raise ValueError("No valid resources after cleaning")

    except Exception as e:
        logger.warning("LLM resource generation failed for '%s': %s — using fallback", skill, e)
        return _build_fallback_resources(skill)


def _build_fallback_resources(skill: str) -> List[Dict[str, Any]]:
    """Deterministic fallback when the LLM is unavailable."""
    encoded = quote_plus(skill)
    return [
        {
            "title": f"{skill} — Official Documentation",
            "url": f"https://www.google.com/search?q={encoded}+official+documentation",
            "type": "Documentation",
            "source": "Google Search",
            "difficulty": "beginner",
        },
        {
            "title": f"Learn {skill} — Full Course (YouTube)",
            "url": f"https://www.youtube.com/results?search_query={quote_plus(skill + ' full course tutorial')}",
            "type": "Video",
            "source": "YouTube",
            "difficulty": "beginner",
        },
        {
            "title": f"{skill} Tutorial — freeCodeCamp",
            "url": f"https://www.google.com/search?q=site:freecodecamp.org+{encoded}",
            "type": "Course",
            "source": "freeCodeCamp",
            "difficulty": "beginner",
        },
        {
            "title": f"{skill} Guide — GeeksforGeeks",
            "url": f"https://www.geeksforgeeks.org/{encoded.lower().replace('+', '-')}-tutorial/",
            "type": "Article",
            "source": "GeeksforGeeks",
            "difficulty": "intermediate",
        },
    ]


# ---------- Public API (unchanged interface) ----------

async def get_study_materials(skill: str, db) -> List[Dict[str, Any]]:
    """Get study materials for a skill — LLM-powered with MongoDB caching."""
    skill_key = _normalize_skill(skill)
    if not skill_key:
        return []

    materials_col = db.get_collection("materials")

    # 1. Check cache
    try:
        cached = await materials_col.find_one({"skill": skill_key})
        if cached:
            updated_at = cached.get("updated_at")
            if updated_at:
                # Ensure timezone-aware comparison
                if updated_at.tzinfo is None:
                    updated_at = updated_at.replace(tzinfo=timezone.utc)
                age = datetime.now(timezone.utc) - updated_at
                if age <= timedelta(days=CACHE_TTL_DAYS):
                    logger.info("Cache hit for skill '%s'", skill_key)
                    return cached.get("resources", [])
    except Exception as e:
        logger.warning("Cache lookup failed for '%s': %s", skill_key, e)

    # 2. Generate via LLM
    resources = await _generate_resources_llm(skill_key)

    # 3. Cache the results
    try:
        await materials_col.update_one(
            {"skill": skill_key},
            {"$set": {"resources": resources, "updated_at": datetime.now(timezone.utc)}},
            upsert=True,
        )
    except Exception as e:
        logger.warning("Failed to cache materials for '%s': %s", skill_key, e)

    return resources


async def generate_study_plan(skills: List[str], db) -> List[Dict[str, Any]]:
    """Generate a study plan for multiple skills in parallel."""
    if not skills:
        return []

    tasks = [get_study_materials(skill, db) for skill in skills]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    study_plan = []
    for skill, res in zip(skills, results):
        materials = [] if isinstance(res, Exception) else (res or [])
        study_plan.append({"skill": skill, "materials": materials})
    return study_plan