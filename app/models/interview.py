# app/models/interview.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime

class InterviewStartRequest(BaseModel):
    resume_id: str
    job_id: str
    interview_type: str = Field("technical", description="Either 'technical' or 'hr'")
    difficulty: str = Field("medium", description="Difficulty level: 'easy', 'medium', or 'hard'")

class InterviewAnswerRequest(BaseModel):
    interview_id: str
    user_answer: str

class InterviewEndRequest(BaseModel):
    interview_id: str

class Question(BaseModel):
    id: int
    text: str
    topic: str  # e.g., "python", "behavioral", "HR - Location"

class FeedbackResponse(BaseModel):
    feedback: str
    rating: int = Field(..., ge=1, le=10)  # 1-10 score
    sample_answer: str

class InterviewResponse(BaseModel):
    id: str
    questions: List[Question]
    created_at: datetime
