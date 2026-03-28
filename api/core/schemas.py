from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str | None = None


class UserIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    username: str
    resume_filename: Optional[str] = None
    name: Optional[str] = None
    state: Optional[str] = None
    preferred_sectors: Optional[List[str]] = None
    work_mode_preference: Optional[str] = None
    stipend_expectation: Optional[float] = None
    support_language: Optional[str] = None
    resume_upload_date: Optional[datetime] = None
    profile_updated_date: Optional[datetime] = None


class ResumeData(BaseModel):
    skills: Optional[List[str]] = None
    gpa: Optional[float] = None
    academic_year: Optional[str] = None


class UserProfile(BaseModel):
    name: Optional[str] = None
    state: Optional[str] = None
    preferred_sectors: Optional[List[str]] = None
    work_mode_preference: Optional[str] = None
    stipend_expectation: Optional[float] = None
    support_language: Optional[str] = None


class UserProfileWithResume(BaseModel):
    username: str
    profile: Optional[UserProfile] = None
    resume_data: Optional[ResumeData] = None
    has_resume: bool = False
    resume_upload_date: Optional[datetime] = None
