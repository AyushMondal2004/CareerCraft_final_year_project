from pydantic import BaseModel
from typing import Optional


class LinkedInOptimizeRequest(BaseModel):
    """Request schema for LinkedIn profile optimization."""
    job_id: str
    headline: str = ""
    about: str = ""
    experience: str = ""


class LinkedInOptimizeResponse(BaseModel):
    """Response schema with AI-generated optimization suggestions."""
    headline_suggestions: list[str] = []
    about_optimized: str = ""
    about_keywords_added: list[str] = []
    experience_optimized: str = ""
    experience_keywords_added: list[str] = []
    general_tips: list[str] = []
