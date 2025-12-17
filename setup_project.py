import os

# Define the project structure
structure = {
    "app": ["__init__.py", "main.py", "config.py"],
    "app/db": ["__init__.py", "mongo.py"],
    "app/models": ["__init__.py", "auth.py", "resume.py", "job.py", "match.py"],
    "app/routes": ["__init__.py", "auth.py", "resume.py", "job.py", "gap_analysis.py"],
    "app/services": ["__init__.py", "parser.py", "nlp.py", "embeddings.py", "matcher.py", "llm_client.py"],
    "app/utils": ["__init__.py", "auth_utils.py", "file_utils.py"],
    "tests": ["__init__.py"]
}

# Define skeleton code for specific files
file_contents = {
    # ---------------- CONFIG ----------------
    "app/config.py": """import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    MONGO_URI = os.getenv("MONGO_URI")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    SECRET_KEY = os.getenv("SECRET_KEY", "supersecret")
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30

settings = Settings()
""",

    # ---------------- DB ----------------
    "app/db/mongo.py": """from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

class Database:
    client: AsyncIOMotorClient = None

db = Database()

async def get_database():
    return db.client["careercraft_db"]

async def connect_to_mongo():
    db.client = AsyncIOMotorClient(settings.MONGO_URI)
    print("✅ Connected to MongoDB Atlas")

async def close_mongo_connection():
    if db.client:
        db.client.close()
        print("🛑 MongoDB connection closed")
""",

    # ---------------- MAIN ----------------
    "app/main.py": """from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.db.mongo import connect_to_mongo, close_mongo_connection
from app.routes import auth, resume, job, gap_analysis

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()

app = FastAPI(title="CareerCraft API", lifespan=lifespan)

# Include Routers
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(resume.router, prefix="/resume", tags=["Resume"])
app.include_router(job.router, prefix="/job", tags=["Job"])
app.include_router(gap_analysis.router, prefix="/gap-analysis", tags=["Gap Analysis"])

@app.get("/")
async def root():
    return {"message": "CareerCraft Backend is Running"}
""",

    # ---------------- ROUTES (Skeletons) ----------------
    "app/routes/auth.py": """from fastapi import APIRouter

router = APIRouter()

@router.post("/signup")
async def signup():
    return {"msg": "Signup endpoint"}

@router.post("/login")
async def login():
    return {"msg": "Login endpoint"}
""",

    "app/routes/resume.py": """from fastapi import APIRouter, UploadFile, File

router = APIRouter()

@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)):
    # TODO: Call service to parse file
    return {"filename": file.filename, "status": "uploaded"}
""",

    "app/routes/job.py": """from fastapi import APIRouter

router = APIRouter()

@router.post("/post")
async def post_job():
    return {"msg": "Job posted"}
""",

    "app/routes/gap_analysis.py": """from fastapi import APIRouter

router = APIRouter()

@router.post("/analyze")
async def analyze_gap():
    return {"msg": "Gap analysis result"}
""",

    # ---------------- SERVICES (Skeletons) ----------------
    "app/services/llm_client.py": """import os
from groq import Groq

# Initialize Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def get_chat_completion(prompt):
    # TODO: Implement Groq API call
    pass
"""
}

def create_project():
    print("🚀 Initializing CareerCraft Project Structure...")
    
    # Create directories
    for folder, files in structure.items():
        os.makedirs(folder, exist_ok=True)
        print(f"📂 Created: {folder}")
        
        # Create files
        for file in files:
            filepath = os.path.join(folder, file)
            
            # If we have specific content for this file, write it
            content = file_contents.get(filepath, "")
            
            # If no specific content, just add a comment
            if not content:
                content = f"# {file} - Placeholder\n"
            
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"   📄 Created: {file}")

    print("\\n✅ Project Skeleton Setup Complete!")
    print("👉 Run 'uvicorn app.main:app --reload' to start.")

if __name__ == "__main__":
    create_project()