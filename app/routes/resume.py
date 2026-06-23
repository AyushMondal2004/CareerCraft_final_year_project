from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from app.services.parser import extract_text_from_file
# Import the new "Mega Function"
from app.services.nlp import build_structured_resume 
from app.db.mongo import get_database
from app.routes.auth import get_current_user 
from datetime import datetime
from bson import ObjectId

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


@router.get("/list")
async def list_resumes(current_user: dict = Depends(get_current_user)):
    """Return all resumes uploaded by the current user, newest first."""
    db = await get_database()
    cursor = db["resumes"].find(
        {"user_id": current_user["id"]},
        {"raw_text": 0}   # exclude heavy field
    ).sort("created_at", -1)

    resumes = []
    async for doc in cursor:
        parsed = doc.get("parsed_data", {})
        resumes.append({
            "id": str(doc["_id"]),
            "filename": doc.get("filename", "unknown"),
            "name": parsed.get("name", ""),
            "skills": parsed.get("skills", []),
            "created_at": doc.get("created_at"),
        })

    return resumes


@router.delete("/{resume_id}")
async def delete_resume(resume_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a resume by ID, ensuring it belongs to the logged-in user."""
    db = await get_database()
    
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid Resume ID format")
        
    obj_id = ObjectId(resume_id)
    
    # Check if resume exists and belongs to current user
    resume = await db["resumes"].find_one({"_id": obj_id, "user_id": current_user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found or access denied")
        
    # Delete the resume
    await db["resumes"].delete_one({"_id": obj_id})
    return {"status": "success", "message": "Resume deleted successfully"}