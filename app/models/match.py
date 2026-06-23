# match.py - Placeholder
from pydantic import BaseModel
from typing import List, Optional

class GapAnalysisRequest(BaseModel):
    resume_id: str
    job_id: str
    
    priority_top_k: Optional[int] = 0

class GapAnalysisResponse(BaseModel):
    id: Optional[str] = None  # Match ID for downstream use (Study Plan)
    match_score: float
    weighted_score: float  
    matched_skills: list[str]
    missing_skills: list[str]
    total_skills_required: int