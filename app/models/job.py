from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class JobCreate(BaseModel):
    title: str = Field(..., min_length=2, example="Software Engineer")
    company: str = Field(..., min_length=2, example="Tech Corp")
    location: Optional[str] = Field(None, example="Remote")
    description: str = Field(..., min_length=10, description="Paste the full JD text here")

class JobResponse(BaseModel):
    id: str
    title: str
    company: str
    required_skills: List[str]
    created_at: datetime