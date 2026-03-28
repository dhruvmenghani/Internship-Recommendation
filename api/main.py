from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.profile import router as profile_router
from .routers.auth import router as auth_router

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
