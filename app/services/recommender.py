import logging
import asyncio
import re
from duckduckgo_search import DDGS
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
from urllib.parse import urlparse

from app.config import settings

logger = logging.getLogger("careercraft.recommender")

# Tuneables
CACHE_TTL_DAYS = getattr(settings, "RECOMMENDER_CACHE_TTL_DAYS", 7)
MAX_PARALLEL_SEARCHES = getattr(settings, "RECOMMENDER_MAX_PARALLEL", 4)
SEARCH_RESULTS_LIMIT = getattr(settings, "RECOMMENDER_RESULTS_LIMIT", 3)

_semaphore = asyncio.Semaphore(MAX_PARALLEL_SEARCHES)


def _normalize_skill(skill: str) -> str:
    return (skill or "").lower().strip()


def _dedupe_resources(resources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for r in resources:
        url = r.get("url") or ""
        if url in seen: continue
        seen.add(url)
        out.append(r)
    return out


async def generate_study_plan(skills: List[str], db) -> List[Dict[str, Any]]:
    if not skills: return []
    tasks = [get_study_materials(skill, db) for skill in skills]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    study_plan = []
    for skill, res in zip(skills, results):
        materials = [] if isinstance(res, Exception) else (res or [])
        study_plan.append({"skill": skill, "materials": materials})
    return study_plan


async def get_study_materials(skill: str, db) -> List[Dict[str, Any]]:
    skill_key = _normalize_skill(skill)
    materials_col = db.get_collection("materials")

    # 1. Check Cache
    try:
        cached = await materials_col.find_one({"skill": skill_key})
        if cached:
            updated_at = cached.get("updated_at")
            if updated_at and (datetime.now(timezone.utc) - updated_at.replace(tzinfo=timezone.utc) <= timedelta(days=CACHE_TTL_DAYS)):
                return cached.get("resources", [])
    except Exception:
        pass

    # 2. Fetch from Web
    async with _semaphore:
        resources = await asyncio.to_thread(fetch_from_web, skill_key, SEARCH_RESULTS_LIMIT)

    resources = _dedupe_resources(resources)

    # 3. Cache it
    await materials_col.update_one(
        {"skill": skill_key},
        {"$set": {"resources": resources, "updated_at": datetime.now(timezone.utc)}},
        upsert=True
    )

    return resources


def fetch_from_web(skill: str, limit: int = 3) -> List[Dict[str, Any]]:
    """
    Executes DuckDuckGo queries.
    - Filters out Chinese/Non-English characters.
    - TRUSTS DuckDuckGo for relevance (removes the strict keyword check).
    """
    results: List[Dict[str, Any]] = []

    # --- FILTER LOGIC ---
    def is_safe_result(r):
        title = r.get("title", "")
        body = r.get("body", "")
        
        # 1. Reject if it contains Chinese/Japanese/Korean characters
        # This solves the specific "Zhihu/Baidu" issue you had.
        if re.search(r'[\u4e00-\u9fff]', title) or re.search(r'[\u4e00-\u9fff]', body):
            return False

        return True
    # --------------------

    try:
        with DDGS() as ddgs:
            # A. Documentation
            q = f"{skill} official documentation"
            # Fetch more candidates (10) to ensure we find good ones after filtering
            for r in ddgs.text(q, region="us-en", max_results=5):
                if is_safe_result(r):
                    results.append({"title": r['title'], "url": r['href'], "type": "Documentation", "source": "Official"})
                    break # Stop after 1 good doc

            # B. Videos (YouTube)
            q = f"{skill} tutorial full course"
            count = 0
            for r in ddgs.text(q, region="us-en", safesearch="moderate", max_results=10):
                if is_safe_result(r) and ("youtube.com" in r['href'] or "youtu.be" in r['href']):
                    results.append({"title": r['title'], "url": r['href'], "type": "Video", "source": "YouTube"})
                    count += 1
                    if count >= limit: break

            # C. Articles / Courses
            q = f"learn {skill} free guide"
            count = 0
            for r in ddgs.text(q, region="us-en", max_results=10):
                if any(x['url'] == r['href'] for x in results): continue
                
                if is_safe_result(r):
                    results.append({"title": r['title'], "url": r['href'], "type": "Course/Article", "source": "Web"})
                    count += 1
                    if count >= limit: break

    except Exception as e:
        logger.error(f"Search failed for {skill}: {e}")

    return results