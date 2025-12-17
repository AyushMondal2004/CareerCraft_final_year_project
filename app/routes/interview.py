from fastapi import APIRouter, HTTPException, Depends, status
from bson import ObjectId
from datetime import datetime, timezone
from typing import List, Any, Dict
import logging

from app.db.mongo import get_database
from app.routes.auth import get_current_user
from app.services.llm_client import llm_client
from app.models.interview import InterviewStartRequest, InterviewAnswerRequest, Question

# Remove prefix if main.py handles it, or keep it if you prefer strict modularity.
# Based on previous steps, main.py adds prefix="/interview", so we remove it here.
router = APIRouter(tags=["Mock Interview"])
logger = logging.getLogger("careercraft.interview")

# Expanded Fallback Bank (10 Questions)
_LOCAL_QUESTION_BANK = [
    {"id": 0, "topic": "Behavioral", "text": "Tell me about a time you faced a complex technical challenge and how you resolved it."},
    {"id": 1, "topic": "Python", "text": "Explain the difference between a list and a tuple in Python, and when you would use each."},
    {"id": 2, "topic": "Database", "text": "Compare SQL vs NoSQL databases. Which would you choose for a social media app and why?"},
    {"id": 3, "topic": "System Design", "text": "How would you design a scalable API that handles 10,000 requests per second?"},
    {"id": 4, "topic": "Behavioral", "text": "Why do you want to join our company specifically?"},
    {"id": 5, "topic": "Git/Version Control", "text": "Explain the difference between 'git merge' and 'git rebase'. When is rebase dangerous?"},
    {"id": 6, "topic": "API Design", "text": "What are the key principles of RESTful API design?"},
    {"id": 7, "topic": "Testing", "text": "How do you approach writing unit tests? Do you prefer TDD?"},
    {"id": 8, "topic": "Deployment", "text": "Describe a CI/CD pipeline you have worked with. What tools did you use?"},
    {"id": 9, "topic": "Conflict Resolution", "text": "Describe a situation where you disagreed with a team member. How did you handle it?"}
]

def _get_user_id(current_user: dict):
    if not current_user:
        return None
    return str(current_user.get("id") or current_user.get("_id") or current_user.get("user_id"))

@router.post("/start")
async def start_interview(
    request: InterviewStartRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    # Validate IDs
    if not ObjectId.is_valid(request.resume_id) or not ObjectId.is_valid(request.job_id):
        raise HTTPException(status_code=400, detail="Invalid resume_id or job_id")

    resume = await db["resumes"].find_one({"_id": ObjectId(request.resume_id)})
    job = await db["jobs"].find_one({"_id": ObjectId(request.job_id)})
    if not resume or not job:
        raise HTTPException(status_code=404, detail="Resume or Job not found")

    user_id = _get_user_id(current_user)

    # Prepare context
    parsed = resume.get("parsed_data", {})
    skills = parsed.get("skills", [])
    # Grab experience to make questions context-aware
    experience_summary = ""
    if "sections" in parsed:
        # Try to grab a snippet of experience to personalize questions
        exp = parsed["sections"].get("experience") or parsed["sections"].get("work experience") or ""
        experience_summary = exp[:500]

    skills_str = ", ".join(skills)[:800]
    job_title = job.get("title", "the role")
    company_name = job.get("company", "the company")
    job_desc = (job.get("description") or "")[:1200] # Increased context for better questions

    # --- ADVANCED PROMPT FOR DYNAMIC QUESTIONS ---
    prompt = f"""
    Generate exactly 10 interview questions for a {job_title} role at {company_name}.
    
    Candidate Skills: {skills_str}
    Candidate Experience Snippet: {experience_summary}
    Job Description: {job_desc}

    REQUIREMENTS:
    1.  **7 Technical Questions**: These must be DYNAMIC and SCENARIO-BASED. 
        - Do not ask generic questions like "What is Python?".
        - Look at the Job Description. If it mentions "High Traffic", ask about scaling.
        - Look at the Candidate's Resume. If they used AWS, ask how they deployed their specific project.
        - Example: "I see you used FastAPI in your internship. How did you handle async database connections?"
    
    2.  **3 Behavioral Questions**: Focus on culture fit based on the Job Description (e.g., "Fast-paced", "Team player").
    3.  **Questions shouldbe randomized placing**
    Output format: STRICT JSON object with a 'questions' array.
    {{
      "questions": [
        {{ "id": 0, "topic": "Topic Name", "text": "Question text..." }},
        ...
      ]
    }}
    """

    # Increased max_tokens to 1500 because 10 questions take more space
    data = await llm_client.generate_json(prompt, system_role="You are a senior technical interviewer.", max_tokens=1500)

    # Basic validation
    questions_raw = []
    if isinstance(data, dict) and isinstance(data.get("questions"), list):
        for i, q in enumerate(data["questions"]):
            try:
                # Re-assign ID just to be safe and sequential
                topic = str(q.get("topic"))[:50]
                text = str(q.get("text"))[:800]
                questions_raw.append({"id": i, "topic": topic, "text": text})
            except Exception:
                continue
    else:
        logger.warning("LLM did not return valid questions JSON; falling back to local bank.")
        questions_raw = _LOCAL_QUESTION_BANK

    # Ensure we have exactly 10 questions (pad or trim)
    if len(questions_raw) < 10:
        needed = 10 - len(questions_raw)
        # Append from fallback bank, adjusting IDs
        for i in range(needed):
            fallback_q = _LOCAL_QUESTION_BANK[i % len(_LOCAL_QUESTION_BANK)].copy()
            fallback_q["id"] = len(questions_raw) 
            questions_raw.append(fallback_q)
    else:
        questions_raw = questions_raw[:10]

    # Save interview session
    interview_doc = {
        "user_id": user_id,
        "resume_id": ObjectId(request.resume_id),
        "job_id": ObjectId(request.job_id),
        "questions": questions_raw,
        "answers": [], 
        "created_at": datetime.now(timezone.utc)
    }
    res = await db["interviews"].insert_one(interview_doc)

    return {
        "interview_id": str(res.inserted_id),
        "questions": questions_raw
    }


@router.post("/submit_answer")
async def submit_answer(
    request: InterviewAnswerRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    if not ObjectId.is_valid(request.interview_id):
        raise HTTPException(status_code=400, detail="Invalid interview_id")

    interview = await db["interviews"].find_one({"_id": ObjectId(request.interview_id)})
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found")

    questions = interview.get("questions", [])
    if request.question_index < 0 or request.question_index >= len(questions):
        raise HTTPException(status_code=400, detail="Invalid question index")

    question_text = questions[request.question_index]["text"][:800]
    answer_text = request.user_answer[:2000]

    # Grade the answer
    prompt = f"""
    You are an interviewer. Grade the candidate's answer.
    
    Question: "{question_text}"
    Candidate Answer: "{answer_text}"
    
    Output JSON:
    {{
      "rating": <int 1-10>,
      "feedback": "<constructive feedback, pointing out missing technical keywords or logic>",
      "sample_answer": "<ideal concise answer>"
    }}
    """

    feedback = await llm_client.generate_json(prompt, system_role="You are a constructive interviewer.", max_tokens=600)

    rating = int(feedback.get("rating")) if isinstance(feedback.get("rating"), (int, str)) and str(feedback.get("rating")).isdigit() else 5
    feedback_text = feedback.get("feedback") or "No feedback generated."
    sample_answer = feedback.get("sample_answer") or ""

    answer_entry = {
        "question_index": request.question_index,
        "question": question_text,
        "user_answer": answer_text,
        "ai_feedback": {
            "rating": int(rating),
            "feedback": feedback_text,
            "sample_answer": sample_answer
        },
        "timestamp": datetime.now(timezone.utc)
    }

    await db["interviews"].update_one({"_id": ObjectId(request.interview_id)}, {"$push": {"answers": answer_entry}})

    return answer_entry["ai_feedback"]