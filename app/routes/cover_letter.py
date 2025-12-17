from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from bson import ObjectId
from datetime import datetime, timezone

from app.db.mongo import get_database
from app.routes.auth import get_current_user
from app.services.llm_client import llm_client

# Removed prefix to avoid double-url bug
router = APIRouter(tags=["Cover Letter"])

class CoverLetterRequest(BaseModel):
    resume_id: str
    job_id: str
    tone: str = "professional"

VALID_TONES = {"professional", "enthusiastic", "confident"}

@router.post("/generate")
async def generate_cover_letter(
    request: CoverLetterRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database) 
):
    # Validate tone
    if request.tone not in VALID_TONES:
        raise HTTPException(status_code=400, detail="Invalid tone selected.")

    # Fetch Resume
    if not ObjectId.is_valid(request.resume_id):
        raise HTTPException(status_code=400, detail="Invalid Resume ID")
    resume = await db["resumes"].find_one({"_id": ObjectId(request.resume_id)})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Fetch Job
    if not ObjectId.is_valid(request.job_id):
        raise HTTPException(status_code=400, detail="Invalid Job ID")
    job = await db["jobs"].find_one({"_id": ObjectId(request.job_id)})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # --- PREPARE DATA ---
    parsed = resume.get("parsed_data", {})
    
    # 1. Name Strategy: User Profile > Resume > Fallback
    name = current_user.get("name") or parsed.get("name") or "The Candidate"
    
    # 2. Skills Strategy
    skills = parsed.get("skills", [])
    skill_string = ", ".join(skills) if skills else "relevant technical skills"

    # 3. EXPERIENCE STRATEGY (The Fix!)
    # We grab the text sections we identified in Phase 3
    sections = parsed.get("sections", {})
    
    # Combine content from "Experience", "Internships", and "Projects"
    experience_text = ""
    for key in ["experience", "internships", "work experience", "projects"]:
        if key in sections and sections[key]:
            # Add a header so AI knows what this text is
            experience_text += f"\n[{key.upper()}]:\n{sections[key][:800]}" # Limit to 800 chars per section to save tokens

    # Job Data
    job_title = job.get("title", "the role")
    company = job.get("company", "the company")
    jd_excerpt = job.get("description", "")[:1500]

    # --- BUILD PROMPT ---
    prompt = f"""
    Write a {request.tone} cover letter for {name}, applying for the position of {job_title} at {company}.

    CANDIDATE SKILLS: {skill_string}
    
    CANDIDATE EXPERIENCE / INTERNSHIPS:
    {experience_text}

    JOB DESCRIPTION:
    {jd_excerpt}

    INSTRUCTIONS:
    - Max 350 words.
    - CRITICAL: Specifically mention the candidate's internships or projects if they are relevant to the job.
    - Connect the experience (e.g., "During my internship at...") to the job requirements.
    - Do NOT invent experiences not listed above.
    - Return ONLY the cover letter text.
    """

    # Generate
    cover_letter_text = await llm_client.generate_text(
        prompt=prompt,
        system_role="You are an expert career consultant."
    )

    # Save History
    try:
        await db["cover_letters"].insert_one({
            "user_id": current_user["id"],
            "resume_id": ObjectId(request.resume_id),
            "job_id": ObjectId(request.job_id),
            "tone": request.tone,
            "content": cover_letter_text,
            "created_at": datetime.now(timezone.utc)
        })
    except Exception:
        pass

    return {"cover_letter": cover_letter_text}