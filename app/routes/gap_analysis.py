from fastapi import APIRouter, HTTPException, Depends, status
from bson import ObjectId
from datetime import datetime, timezone
from typing import Any, Dict
from app.models.match import GapAnalysisRequest, GapAnalysisResponse
from app.db.mongo import get_database
from app.services.matcher import calculate_match
from app.routes.auth import get_current_user
import logging

# REMOVED 'prefix' to avoid double-URL bug
router = APIRouter(tags=["Gap Analysis"])
logger = logging.getLogger("careercraft.gap_analysis")

@router.post("/analyze", response_model=GapAnalysisResponse)
async def analyze_gap(
    request: GapAnalysisRequest,
    current_user: dict = Depends(get_current_user),
):
    db = await get_database()

    # Validate ObjectId
    if not ObjectId.is_valid(request.resume_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Resume ID")
    if not ObjectId.is_valid(request.job_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Job ID")

    # Fetch Documents
    resume = await db["resumes"].find_one({"_id": ObjectId(request.resume_id)})
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    job = await db["jobs"].find_one({"_id": ObjectId(request.job_id)})
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    # Safely extract skills (handles cases where fields might be missing)
    resume_skills = resume.get("parsed_data", {}).get("skills") or resume.get("skills") or []
    job_skills = job.get("required_skills") or job.get("skills_required") or []

    # Get Priority (default to 0 if not sent)
    priority_k = getattr(request, "priority_top_k", 0)

    # Run Algorithm
    result = calculate_match(resume_skills, job_skills, priority_top_k=priority_k, priority_weight=1.5)

    # --- SAVE HISTORY (New Feature!) ---
    match_doc: Dict[str, Any] = {
        "resume_id": ObjectId(request.resume_id),
        "job_id": ObjectId(request.job_id),
        "user_id": ObjectId(current_user["id"]), # Ensure this is ObjectId
        "match_score": result["score"],
        "weighted_score": result.get("weighted_score"),
        "matched_skills": result["matched"],
        "missing_skills": result["missing"],
        "total_skills_required": result["total"],
        "created_at": datetime.now(timezone.utc)
    }
    
    match_id_str = None
    try:
        insert_result = await db["matches"].insert_one(match_doc)
        match_id_str = str(insert_result.inserted_id)
    except Exception as e:
        logger.exception("Failed to save match history")
        # We don't crash the request if saving history fails, just log it.

    return {
        "id": match_id_str,
        "match_score": result["score"],
        "weighted_score": result.get("weighted_score"),
        "matched_skills": result["matched"],
        "missing_skills": result["missing"],
        "total_skills_required": result["total"]
    }