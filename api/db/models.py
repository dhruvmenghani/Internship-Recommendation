from sqlalchemy import String, Integer, Text, DateTime, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime
from typing import Optional


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String)
    
    # Resume storage fields
    resume_filename: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    resume_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    # User profile data extracted from resume
    extracted_skills: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON string of skills list
    extracted_gpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    extracted_academic_year: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    # Additional user preferences
    name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    preferred_sectors: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON string of sectors list
    work_mode_preference: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    stipend_expectation: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    support_language: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    # Metadata
    resume_upload_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    profile_updated_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
