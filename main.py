from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers.profile import router as profile_router
from api.routers.auth import router as auth_router
from api.db.database import Base, engine

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Resume Internship API", version="1.0.0")

# Include routers
app.include_router(profile_router, tags=["Profile"])
app.include_router(auth_router, tags=["Authentication"])

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Resume Internship API - Now with resume storage feature!"}
