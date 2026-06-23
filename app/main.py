from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.db.mongo import connect_to_mongo, close_mongo_connection
from app.routes import gap_analysis
from app.routes import cover_letter  
from app.routes import interview
from app.routes import materials  
from app.routes import linkedin

# 1. Import the routers
from app.routes import auth
from app.routes import resume
from app.routes import job  

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()

app = FastAPI(title="CareerCraft API", lifespan=lifespan)

# CORS — allow JS frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Include Routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(resume.router, prefix="/resume", tags=["Resume"])
app.include_router(job.router, prefix="/job", tags=["Job Description"]) 
app.include_router(gap_analysis.router, prefix="/gap-analysis", tags=["Gap Analysis"]) 
app.include_router(cover_letter.router, prefix="/cover-letter", tags=["Cover Letter"]) 
app.include_router(interview.router, prefix="/interview", tags=["Mock Interview"]) 
app.include_router(materials.router, prefix="/materials", tags=["Study Materials"]) 
app.include_router(linkedin.router, prefix="/linkedin", tags=["LinkedIn Optimizer"])

@app.get("/")
async def root():
    return {"message": "Welcome to CareerCraft AI Backend"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)