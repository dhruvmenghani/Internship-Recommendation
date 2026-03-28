from sqlalchemy.orm import Session
from . import models
from ..core import security
from datetime import datetime
import json
import os
from typing import List, Optional


def get_user(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def authenticate_user(db: Session, username: str, password: str):
    user = get_user(db, username)
    if not user or not security.verify_password(password, user.hashed_password):
        return False
    return user


def create_user(db: Session, username: str, password: str):
    hashed_password = security.get_password_hash(password)
    new_user = models.User(username=username, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def update_user_resume(
    db: Session, 
    username: str, 
    resume_filename: str, 
    resume_path: str,
    skills: Optional[List[str]] = None,
    gpa: Optional[float] = None,
    academic_year: Optional[str] = None
):
    """Update user's resume data and extracted information."""
    user = get_user(db, username)
    if not user:
        return None
    
    user.resume_filename = resume_filename
    user.resume_path = resume_path
    user.extracted_skills = json.dumps(skills) if skills else None
    user.extracted_gpa = gpa
    user.extracted_academic_year = academic_year
    user.resume_upload_date = datetime.utcnow()
    
    db.commit()
    db.refresh(user)
    return user


def update_user_profile(
    db: Session,
    username: str,
    name: Optional[str] = None,
    state: Optional[str] = None,
    preferred_sectors: Optional[List[str]] = None,
    work_mode_preference: Optional[str] = None,
    stipend_expectation: Optional[float] = None,
    support_language: Optional[str] = None
):
    """Update user's profile information."""
    user = get_user(db, username)
    if not user:
        return None
    
    if name is not None:
        user.name = name
    if state is not None:
        user.state = state
    if preferred_sectors is not None:
        user.preferred_sectors = json.dumps(preferred_sectors)
    if work_mode_preference is not None:
        user.work_mode_preference = work_mode_preference
    if stipend_expectation is not None:
        user.stipend_expectation = stipend_expectation
    if support_language is not None:
        user.support_language = support_language
    
    user.profile_updated_date = datetime.utcnow()
    
    db.commit()
    db.refresh(user)
    return user


def get_user_resume_data(db: Session, username: str):
    """Get user's stored resume data."""
    user = get_user(db, username)
    if not user:
        return None
    
    # Parse stored JSON data
    skills = json.loads(user.extracted_skills) if user.extracted_skills else None
    preferred_sectors = json.loads(user.preferred_sectors) if user.preferred_sectors else None
    
    return {
        "username": user.username,
        "has_resume": bool(user.resume_filename and user.resume_path),
        "resume_filename": user.resume_filename,
        "resume_path": user.resume_path,
        "resume_upload_date": user.resume_upload_date,
        "profile_updated_date": user.profile_updated_date,
        "resume_data": {
            "skills": skills,
            "gpa": user.extracted_gpa,
            "academic_year": user.extracted_academic_year
        },
        "profile": {
            "name": user.name,
            "state": user.state,
            "preferred_sectors": preferred_sectors,
            "work_mode_preference": user.work_mode_preference,
            "stipend_expectation": user.stipend_expectation,
            "support_language": user.support_language
        }
    }


def delete_user_resume(db: Session, username: str):
    """Delete user's resume data (but keep user account)."""
    user = get_user(db, username)
    if not user:
        return None
    
    # Store the old file path to delete the physical file
    old_resume_path = user.resume_path
    
    # Clear resume-related fields
    user.resume_filename = None
    user.resume_path = None
    user.extracted_skills = None
    user.extracted_gpa = None
    user.extracted_academic_year = None
    user.resume_upload_date = None
    
    db.commit()
    db.refresh(user)
    
    # Delete the physical file if it exists
    if old_resume_path and os.path.exists(old_resume_path):
        try:
            os.remove(old_resume_path)
        except OSError:
            pass  # File might already be deleted or inaccessible
    
    return user
