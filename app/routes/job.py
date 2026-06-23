from fastapi import APIRouter, HTTPException, Depends, status
from typing import Optional, List
from datetime import datetime, timezone
from bson import ObjectId
import logging

from app.models.job import JobCreate, JobResponse
from app.routes.auth import get_current_user
from app.services.nlp import clean_text
from app.services.matcher import extract_jd_skills_llm
from app.db.mongo import get_database

# REMOVED prefix="/job" because main.py already handles it!
router = APIRouter(tags=["Job Descriptions"])

# Setup logging
logger = logging.getLogger("careercraft.job")

@router.post("/parse", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def parse_job_description(
    job_data: JobCreate,
    current_user: dict = Depends(get_current_user)
):
    """
    Accepts a JobCreate model (title, company, location, description),
    extracts required skills using LLM (with NLP fallback), saves the job doc and returns JobResponse.
    """
    db = await get_database()

    # 1. Clean incoming JD text
    cleaned_desc = clean_text(job_data.description)

    # 2. Extract skills using LLM-powered extraction (falls back to NLP if LLM fails)
    extracted_skills = await extract_jd_skills_llm(cleaned_desc)
    
    # Ensure unique list of strings
    extracted_skills = sorted({s for s in (extracted_skills or []) if isinstance(s, str)})

    # 3. Build job document
    job_doc = {
        "user_id": current_user["id"],
        "title": job_data.title,
        "company": job_data.company,
        "location": job_data.location or "",
        "description": cleaned_desc,
        "required_skills": extracted_skills,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }

    # Optional: Embeddings (Placeholder for Phase 5)
    # We leave this structure here so it's ready for later
    try:
        # from app.services.embeddings import compute_embedding 
        # emb = await compute_embedding(cleaned_desc)
        # if emb: job_doc["embedding"] = emb
        pass
    except Exception:
        logger.debug("Embedding generation skipped")

    # 4. Save to MongoDB
    try:
        result = await db["jobs"].insert_one(job_doc)
    except Exception as e:
        logger.exception("Failed to insert job document")
        raise HTTPException(status_code=500, detail="Failed to save job")

    # 5. Return Response
    return {
        "id": str(result.inserted_id),
        "title": job_doc["title"],
        "company": job_doc["company"],
        "location": job_doc.get("location", ""),
        "required_skills": job_doc["required_skills"],
        "created_at": job_doc["created_at"],
    }


@router.get("/list")
async def list_jobs(current_user: dict = Depends(get_current_user)):
    """Return all job descriptions created by the current user, newest first."""
    db = await get_database()
    cursor = db["jobs"].find(
        {"user_id": current_user["id"]},
        {"description": 0, "embedding": 0}  # exclude heavy fields
    ).sort("created_at", -1)

    jobs = []
    async for doc in cursor:
        jobs.append({
            "id": str(doc["_id"]),
            "title": doc.get("title", ""),
            "company": doc.get("company", ""),
            "location": doc.get("location", ""),
            "required_skills": doc.get("required_skills", []),
            "created_at": doc.get("created_at"),
        })

    return jobs


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str, current_user: dict = Depends(get_current_user)):
    """Fetch a specific job by ID to see its parsed skills."""
    db = await get_database()
    
    # Validate ObjectId
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid Job ID format")

    obj_id = ObjectId(job_id)

    job = await db["jobs"].find_one({"_id": obj_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "id": str(job["_id"]),
        "title": job.get("title", ""),
        "company": job.get("company", ""),
        "location": job.get("location", ""),
        "required_skills": job.get("required_skills", []),
        "created_at": job.get("created_at"),
    }


@router.delete("/{job_id}")
async def delete_job(job_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a job description by ID, ensuring it belongs to the logged-in user."""
    db = await get_database()
    
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid Job ID format")
        
    obj_id = ObjectId(job_id)
    
    # Check if job exists and belongs to current user
    job = await db["jobs"].find_one({"_id": obj_id, "user_id": current_user["id"]})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")
        
    # Delete the job
    await db["jobs"].delete_one({"_id": obj_id})
    return {"status": "success", "message": "Job deleted successfully"}