# app/models/interview.py
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class InterviewStartRequest(BaseModel):
    resume_id: str
    job_id: str

class InterviewAnswerRequest(BaseModel):
    interview_id: str
    question_index: int  # Which question are they answering? (0, 1, 2...)
    user_answer: str

class Question(BaseModel):
    id: int
    text: str
    topic: str  # e.g., "python", "behavioral", "system design"

class FeedbackResponse(BaseModel):
    feedback: str
    rating: int = Field(..., ge=1, le=10)  # 1-10 score
    sample_answer: str

class InterviewResponse(BaseModel):
    id: str
    questions: List[Question]
    created_at: datetime
