from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from app.services.parser import extract_text_from_file
# Import the new "Mega Function"
from app.services.nlp import build_structured_resume 
from app.db.mongo import get_database
from app.routes.auth import get_current_user 
from datetime import datetime

router = APIRouter()

@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...), 
    current_user: dict = Depends(get_current_user)
):
    # 1. Extract Text
    raw_text = await extract_text_from_file(file)
    if not raw_text:
        raise HTTPException(status_code=400, detail="Could not extract text from file.")

    # 2. Run the Advanced NLP Pipeline
    # This now does cleaning, sectioning, AND skill extraction all in one
    structured_data = build_structured_resume(raw_text)
    
    # 3. Store in MongoDB
    db = await get_database()
    resume_doc = {
        "user_id": current_user["id"],
        "filename": file.filename,
        "raw_text": raw_text,
        "parsed_data": structured_data, # <--- Stores Name, Email, Skills, Experience
        "created_at": datetime.utcnow()
    }
    
    result = await db["resumes"].insert_one(resume_doc)
    
    return {
        "id": str(result.inserted_id),
        "filename": file.filename,
        "parsed_profile": {
            "name": structured_data.get("name"),
            "email": structured_data.get("email"),
            "skills": structured_data.get("skills"),
            "sections_found": list(structured_data.get("sections", {}).keys())
        }
    }