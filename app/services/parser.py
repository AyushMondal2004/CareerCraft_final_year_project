import os
from fastapi import UploadFile, HTTPException
from pypdf import PdfReader  # Using pypdf
import docx

async def extract_text_from_file(file: UploadFile) -> str:
    """
    Main entry point: detects file type and extracts text.
    """
    filename = file.filename.lower()
    
    # Read file content into memory
    content = await file.read()
    
    # Save temporarily to process (some libs need a file path)
    temp_path = f"temp_{file.filename}"
    
    try:
        with open(temp_path, "wb") as f:
            f.write(content)
            
        text = ""
        if filename.endswith(".pdf"):
            text = extract_text_from_pdf(temp_path)
        elif filename.endswith(".docx"):
            text = extract_text_from_docx(temp_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Use PDF or DOCX.")
            
        return text
        
    except Exception as e:
        print(f"Error parsing file: {e}")
        raise HTTPException(status_code=500, detail="Failed to parse file.")
        
    finally:
        # Clean up: delete the temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)

def extract_text_from_pdf(path: str) -> str:
    text = ""
    try:
        reader = PdfReader(path)
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
    except Exception as e:
        print(f"PDF extraction error: {e}")
    return text

def extract_text_from_docx(path: str) -> str:
    try:
        doc = docx.Document(path)
        full_text = [para.text for para in doc.paragraphs]
        return "\n".join(full_text)
    except Exception as e:
        print(f"DOCX extraction error: {e}")
        return ""