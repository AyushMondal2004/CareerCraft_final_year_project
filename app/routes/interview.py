from fastapi import APIRouter, HTTPException, Depends, status
from bson import ObjectId
from datetime import datetime, timezone
from typing import List, Any, Dict, Optional
import logging
import re

from app.db.mongo import get_database
from app.routes.auth import get_current_user
from app.services.llm_client import llm_client
from app.models.interview import InterviewStartRequest, InterviewAnswerRequest, InterviewEndRequest

router = APIRouter(tags=["Mock Interview"])
logger = logging.getLogger("careercraft.interview")


def _get_user_id(current_user: dict):
    if not current_user:
        return None
    return str(current_user.get("id") or current_user.get("_id") or current_user.get("user_id"))


def _parse_rating(raw_rating) -> int:
    """Robustly parse a rating value from LLM output into an int 1-10."""
    if isinstance(raw_rating, int):
        return max(1, min(10, raw_rating))
    if isinstance(raw_rating, float):
        return max(1, min(10, int(round(raw_rating))))
    if isinstance(raw_rating, str):
        match = re.search(r"(\d+(?:\.\d+)?)", str(raw_rating))
        if match:
            val = float(match.group(1))
            return max(1, min(10, int(round(val))))
    return 5


def _build_qa_history_text(answers: list) -> str:
    """Format previous Q&A pairs into text for the LLM prompt."""
    if not answers:
        return "No questions asked yet."
    lines = []
    for i, a in enumerate(answers):
        lines.append(f"Q{i+1} [{a.get('question_topic', 'General')}]: {a['question']}")
        lines.append(f"A{i+1}: {a['user_answer']}")
        rating = a.get("ai_feedback", {}).get("rating", "?")
        lines.append(f"Rating: {rating}/10")
        lines.append("")
    return "\n".join(lines)


async def _generate_question(
    interview_type: str,
    job_ctx: dict,
    skills_str: str,
    experience_summary: str,
    previous_qa: list,
    question_number: int,
    difficulty: str = "medium",
) -> dict:
    """Generate a single adaptive interview question based on context and history."""

    qa_history = _build_qa_history_text(previous_qa)
    role_title = job_ctx.get("title", "the role")
    company = job_ctx.get("company", "the company")
    location = job_ctx.get("location", "Not specified")
    required_skills = job_ctx.get("required_skills", "")

    if interview_type == "technical":
        prompt = f"""
You are a senior technical interviewer conducting a live interview for a {role_title} position at {company}.

Difficulty standard requested: {difficulty.upper()}
Guidelines for this difficulty:
- EASY: Ask foundational conceptual questions, simple definitions, or basic usage of standard tools (e.g. explain a concept, basic syntax, simple coding logic). Avoid system design or complex edge cases.
- MEDIUM: Standard technical questions, practical scenario-based questions, moderate complexity.
- HARD: Deep technical concepts, advanced system design, database tuning, scaling questions, debugging complex edge cases, and strict constraints.

Candidate Skills: {skills_str}
Candidate Experience: {experience_summary}
Key Skills Required by JD: {required_skills}

Previous questions and answers in this session:
{qa_history}

Generate the NEXT single technical interview question. This is question #{question_number}.

RULES:
- Be ADAPTIVE: If the candidate answered the previous question well, go deeper or move to a harder topic. If they struggled, try a different skill area.
- Do NOT repeat any question already asked above.
- Ask scenario-based, practical questions — NOT textbook definitions.
- Reference the candidate's actual skills/experience when possible.
- Cover different skills across questions — don't keep asking about the same topic.
- Topics can include: coding concepts, system design, debugging, architecture, specific tools/frameworks from the JD.

Return STRICT JSON:
{{ "topic": "<skill or topic name>", "text": "<the interview question>" }}
"""
    else:  # HR
        prompt = f"""
You are an experienced HR interviewer conducting a live interview for a {role_title} position at {company}.
Job Location: {location}

Difficulty standard requested: {difficulty.upper()}
Guidelines for this difficulty:
- EASY: Ask friendly, introductory, behavioral questions. Straightforward motivations (e.g. "tell me about yourself", "why do you want this role?").
- MEDIUM: Standard behavioral questions, situational readiness, typical HR fit scenarios.
- HARD: Deep situational analysis, tough behavioral questions (e.g., handling severe workspace conflicts, ethical dilemmas, failure analysis, negotiating complex expectations under pressure).

Candidate Skills: {skills_str}

Previous questions and answers in this session:
{qa_history}

Generate the NEXT single HR / personal fit question. This is question #{question_number}.

RULES:
- Be ADAPTIVE: Follow up on interesting points from previous answers. If they mentioned something worth exploring, dig deeper.
- Do NOT repeat any question already asked above.
- Cover a variety of HR topics across the interview:
  * Motivation: "Why this company?", "Why this role?", "What excites you about this opportunity?"
  * Location & logistics: "Where are you currently based?", "Are you open to relocating to {location}?", "Can you work in {location} timezone?"
  * Career goals: "Where do you see yourself in 3-5 years?", "What are your long-term career aspirations?"
  * Culture fit: "Describe your ideal work environment", "How do you handle tight deadlines?"
  * Practical: "What is your notice period?", "When can you start?", "What are your salary expectations?"
  * Behavioral: "Tell me about a conflict with a coworker", "Describe a time you showed leadership"
- Make questions feel natural and conversational, not like a checklist.

Return STRICT JSON:
{{ "topic": "<HR topic category>", "text": "<the interview question>" }}
"""

    try:
        result = await llm_client.generate_json(
            prompt,
            system_role="You are a professional interviewer. Generate exactly one question. Output valid JSON only.",
            max_tokens=300,
            temperature=0.7  # slight randomness for variety
        )

        topic = str(result.get("topic", "General"))[:50]
        text = str(result.get("text", ""))[:800]

        if not text:
            raise ValueError("Empty question text from LLM")

        return {"id": question_number - 1, "topic": topic, "text": text}

    except Exception as e:
        logger.error("Failed to generate question: %s", e)
        # Fallback questions
        if interview_type == "technical":
            return {
                "id": question_number - 1,
                "topic": "General",
                "text": f"Tell me about a challenging technical problem you solved recently and walk me through your approach."
            }
        else:
            return {
                "id": question_number - 1,
                "topic": "HR - Motivation",
                "text": f"What specifically interests you about the {role_title} role at {company}?"
            }


@router.post("/start")
async def start_interview(
    request: InterviewStartRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Start a new interview session. Generates the first question in real-time."""

    if request.interview_type not in ("technical", "hr"):
        raise HTTPException(status_code=400, detail="interview_type must be 'technical' or 'hr'")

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
    experience_summary = ""
    if "sections" in parsed:
        exp = parsed["sections"].get("experience") or parsed["sections"].get("work experience") or ""
        experience_summary = exp[:500]

    skills_str = ", ".join(skills)[:800]
    job_title = job.get("title", "the role")
    company_name = job.get("company", "the company")
    job_location = job.get("location", "Not specified")
    job_skills = ", ".join(job.get("required_skills", []))[:500]

    job_ctx = {
        "title": job_title,
        "company": company_name,
        "location": job_location,
        "required_skills": job_skills,
    }

    # Generate the first question
    first_question = await _generate_question(
        interview_type=request.interview_type,
        job_ctx=job_ctx,
        skills_str=skills_str,
        experience_summary=experience_summary,
        previous_qa=[],
        question_number=1,
        difficulty=request.difficulty,
    )

    # Save interview session
    interview_doc = {
        "user_id": user_id,
        "resume_id": ObjectId(request.resume_id),
        "job_id": ObjectId(request.job_id),
        "interview_type": request.interview_type,
        "difficulty": request.difficulty,
        "job_context": job_ctx,
        "candidate_context": {
            "skills": skills_str,
            "experience_summary": experience_summary,
        },
        "current_question": first_question,
        "answers": [],
        "status": "active",
        "created_at": datetime.now(timezone.utc),
    }
    res = await db["interviews"].insert_one(interview_doc)

    return {
        "interview_id": str(res.inserted_id),
        "interview_type": request.interview_type,
        "difficulty": request.difficulty,
        "question": first_question,
    }


@router.post("/submit_answer")
async def submit_answer(
    request: InterviewAnswerRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Grade the current answer and generate the next adaptive question."""

    if not ObjectId.is_valid(request.interview_id):
        raise HTTPException(status_code=400, detail="Invalid interview_id")

    interview = await db["interviews"].find_one({"_id": ObjectId(request.interview_id)})
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found")

    if interview.get("status") != "active":
        raise HTTPException(status_code=400, detail="This interview session has ended")

    current_question = interview.get("current_question", {})
    if not current_question:
        raise HTTPException(status_code=400, detail="No current question to answer")

    question_text = current_question["text"][:800]
    question_topic = current_question.get("topic", "General")
    answer_text = request.user_answer[:2000]

    # Retrieve contexts
    job_ctx = interview.get("job_context", {})
    candidate_ctx = interview.get("candidate_context", {})
    interview_type = interview.get("interview_type", "technical")
    difficulty = interview.get("difficulty", "medium")
    role_title = job_ctx.get("title", "the role")
    company = job_ctx.get("company", "the company")
    location = job_ctx.get("location", "Not specified")
    required_skills = job_ctx.get("required_skills", "")

    # --- Grade the answer ---
    is_hr = interview_type == "hr" or "hr" in question_topic.lower()

    if is_hr:
        rubric = f"""
    CONTEXT: {role_title} at {company}, Location: {location}
    Question Topic: {question_topic}
    Difficulty level: {difficulty.upper()}
    
    SCORING RUBRIC (HR) - Grade strictly according to difficulty:
    - EASY: Expect basic clear answers. Be generous and positive.
    - MEDIUM: Expect standard structure (STAR method preferred), clear communication.
    - HARD: Expect deep insight, mature conflict resolution, excellent logic, and professional composure under pressure.
    
    For LOCATION questions: If job is "Remote", any location is fine. If specific, evaluate proximity or relocation willingness.
    For MOTIVATION questions: Look for company-specific reasons, not generic ones.
    """
    else:
        rubric = f"""
    CONTEXT: {role_title} at {company}
    Required Skills: {required_skills}
    Question Topic: {question_topic}
    Difficulty level: {difficulty.upper()}

    SCORING RUBRIC (Technical) - Grade strictly according to difficulty:
    - EASY: Grade generously, looking for correct basic concepts or general logic.
    - MEDIUM: Expect solid standard implementation, syntax awareness, and core details.
    - HARD: Expect high standards, clean code, scalability details, handling of edge cases, performance trade-offs, and deep explanations.
    
    Grade relative to {role_title} seniority expectations with {difficulty.upper()} standards.
    """

    grade_prompt = f"""
    You are a senior interviewer evaluating a candidate for {role_title} at {company}.
    
    {rubric}
    
    Question: "{question_text}"
    Candidate's Answer: "{answer_text}"
    
    Return STRICT JSON:
    {{
      "rating": <integer 1-10>,
      "feedback": "<2-3 sentences: what was good and what could improve>",
      "sample_answer": "<concise ideal answer for this question>"
    }}
    """

    feedback_data = await llm_client.generate_json(
        grade_prompt,
        system_role="You are a fair interviewer. Be constructive and specific.",
        max_tokens=700
    )

    rating = _parse_rating(feedback_data.get("rating"))
    feedback_text = feedback_data.get("feedback") or "No feedback generated."
    sample_answer = feedback_data.get("sample_answer") or ""

    # Save the answered question
    answer_entry = {
        "question_index": len(interview.get("answers", [])),
        "question": question_text,
        "question_topic": question_topic,
        "user_answer": answer_text,
        "ai_feedback": {
            "rating": rating,
            "feedback": feedback_text,
            "sample_answer": sample_answer,
        },
        "timestamp": datetime.now(timezone.utc),
    }

    # --- Generate the NEXT question ---
    all_answers = interview.get("answers", []) + [answer_entry]
    next_q_number = len(all_answers) + 1

    next_question = await _generate_question(
        interview_type=interview_type,
        job_ctx=job_ctx,
        skills_str=candidate_ctx.get("skills", ""),
        experience_summary=candidate_ctx.get("experience_summary", ""),
        previous_qa=all_answers,
        question_number=next_q_number,
        difficulty=difficulty,
    )

    # Update the session in DB
    await db["interviews"].update_one(
        {"_id": ObjectId(request.interview_id)},
        {
            "$push": {"answers": answer_entry},
            "$set": {"current_question": next_question},
        }
    )

    return {
        "feedback": {
            "rating": rating,
            "feedback": feedback_text,
            "sample_answer": sample_answer,
        },
        "next_question": next_question,
        "questions_answered": len(all_answers),
    }


@router.post("/end")
async def end_interview(
    request: InterviewEndRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """End the interview session and return a summary."""

    if not ObjectId.is_valid(request.interview_id):
        raise HTTPException(status_code=400, detail="Invalid interview_id")

    interview = await db["interviews"].find_one({"_id": ObjectId(request.interview_id)})
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found")

    # Mark as ended
    await db["interviews"].update_one(
        {"_id": ObjectId(request.interview_id)},
        {"$set": {"status": "completed", "completed_at": datetime.now(timezone.utc)}}
    )

    answers = interview.get("answers", [])
    if not answers:
        return {
            "total_questions": 0,
            "average_score": 0,
            "scores": [],
            "performance": "No questions answered",
        }

    # Compute summary
    ratings = [a.get("ai_feedback", {}).get("rating", 0) for a in answers]
    avg = sum(ratings) / len(ratings) if ratings else 0

    # Group scores by topic
    topic_scores: Dict[str, list] = {}
    for a in answers:
        topic = a.get("question_topic", "General")
        r = a.get("ai_feedback", {}).get("rating", 0)
        topic_scores.setdefault(topic, []).append(r)

    topic_averages = {
        topic: round(sum(scores) / len(scores), 1)
        for topic, scores in topic_scores.items()
    }

    if avg >= 8:
        performance = "⭐ Excellent"
    elif avg >= 6:
        performance = "👍 Good"
    elif avg >= 4:
        performance = "📝 Needs Work"
    else:
        performance = "⚠️ Keep Practicing"

    per_question = []
    for i, a in enumerate(answers):
        per_question.append({
            "q_num": i + 1,
            "topic": a.get("question_topic", "General"),
            "question": a.get("question", ""),
            "rating": a.get("ai_feedback", {}).get("rating", 0),
        })

    return {
        "total_questions": len(answers),
        "average_score": round(avg, 1),
        "performance": performance,
        "topic_averages": topic_averages,
        "scores": per_question,
    }