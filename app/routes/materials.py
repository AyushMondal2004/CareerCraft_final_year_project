from fastapi import APIRouter, HTTPException, Query, Depends, status
from typing import List
from pydantic import BaseModel
from bson import ObjectId
from app.db.mongo import get_database
from app.services.recommender import get_study_materials, generate_study_plan
from app.routes.auth import get_current_user

# REMOVED PREFIX to avoid double-url
router = APIRouter(tags=["Study Materials"])

class Resource(BaseModel):
    title: str
    url: str
    type: str
    source: str
    difficulty: str = "beginner"

class SkillResources(BaseModel):
    skill: str
    materials: List[Resource]

class StudyPlanRequest(BaseModel):
    match_id: str  # The ID returned by the Gap Analysis endpoint

@router.get("/recommend", response_model=SkillResources)
async def recommend_materials(
    skill: str = Query(..., description="The skill to learn, e.g., 'Docker'"),
    db = Depends(get_database),
    current_user: dict = Depends(get_current_user)
):
    if not skill or not skill.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Skill parameter is required")

    materials = await get_study_materials(skill, db)
    return {"skill": skill, "materials": materials}

@router.post("/plan", response_model=List[SkillResources])
async def create_study_plan(
    request: StudyPlanRequest,
    db = Depends(get_database),
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(request.match_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Match ID")

    match_doc = await db["matches"].find_one({"_id": ObjectId(request.match_id)})
    if not match_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gap Analysis record not found")

    missing_skills = match_doc.get("missing_skills", [])
    if not missing_skills:
        return []

    # Limit top-5 to prevent overloading
    skills_to_search = missing_skills[:5]
    
    # Generate plan using the robust service
    study_plan = await generate_study_plan(skills_to_search, db)
    return study_plan