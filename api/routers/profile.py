import csv
import json
import os
import random
import tempfile
from typing import Dict, List

from fastapi import APIRouter, File, Form, Query, UploadFile, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ML.image.parsing import predict
from ML.prediction.recommendation import ml_api_response
from ML.prediction.skill_gap_analysis import (
    analyze_skill_gaps_for_internships,
    get_learning_recommendations_for_skills,
    get_skill_learning_resources,
)
from ..routers.auth import get_current_user
from ..core import schemas, file_utils
from ..db import crud, database, models

router = APIRouter()


class SkillLearningRequest(BaseModel):
    skills: List[str]


@router.get("/profile/me", response_model=schemas.UserProfileWithResume)
async def get_my_profile(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Get current user's complete profile including resume data.
    """
    try:
        user_data = crud.get_user_resume_data(db, current_user.username)
        if not user_data:
            raise HTTPException(status_code=404, detail="User profile not found")
        
        return schemas.UserProfileWithResume(
            username=user_data["username"],
            profile=schemas.UserProfile(**user_data["profile"]) if any(user_data["profile"].values()) else None,
            resume_data=schemas.ResumeData(**user_data["resume_data"]) if any(user_data["resume_data"].values()) else None,
            has_resume=user_data["has_resume"],
            resume_upload_date=user_data["resume_upload_date"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to retrieve profile")


@router.get("/profile/recommendations")
async def get_recommendations_from_stored_data(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db),
    include_quiz: bool = Query(False, description="Include MCQ quiz in response"),
    include_skill_questions: bool = Query(False, description="Include skill-specific questions in response"),
    include_interview_questions: bool = Query(False, description="Include interview questions in response"),
    page: int = Query(1, description="Page number for eligible internships pagination", ge=1),
):
    """
    Get internship recommendations using stored user profile and resume data.
    User must have uploaded a resume previously.
    """
    try:
        user_data = crud.get_user_resume_data(db, current_user.username)
        if not user_data or not user_data["has_resume"]:
            raise HTTPException(
                status_code=404, 
                detail="No resume found. Please upload a resume first using the /upload-data/ endpoint."
            )
        
        # Extract data from stored profile
        profile = user_data["profile"]
        resume_data = user_data["resume_data"]
        
        # Validate required fields
        if not all([profile.get("name"), profile.get("state"), profile.get("preferred_sectors")]):
            raise HTTPException(
                status_code=400,
                detail="Incomplete profile. Please update your profile with name, state, and preferred sectors."
            )
        
        # Build student data for ML API
        student_data = {
            "student": {
                "Name": profile["name"],
                "GPA": resume_data.get("gpa", 7.5),
                "Year": 2,  # Default year if not extractable from academic year
                "Skills": resume_data.get("skills", ["Communication", "Problem Solving", "Teamwork"]),
                "State": profile["state"],
                "Preferred_Sectors": profile["preferred_sectors"],
                "Work_Mode_Preference": profile.get("work_mode_preference", "Remote"),
                "Stipend_Expectation": profile.get("stipend_expectation", 10000),
                "Support_Language": profile.get("support_language", "English"),
            }
        }
        
        # Process academic year to get year value
        if resume_data.get("academic_year"):
            academic_year = str(resume_data["academic_year"])
            if "2022-2026" in academic_year or "2023-2027" in academic_year:
                student_data["student"]["Year"] = 3
            elif "2024-2028" in academic_year or "2025-2029" in academic_year:
                student_data["student"]["Year"] = 2
            else:
                student_data["student"]["Year"] = 2
        
        # Get ML recommendations
        ml_result = ml_api_response(student_data, top_n=23)
        
        if ml_result["status"] == "success" and ml_result["data"]["success"]:
            # Get all recommendations (sorted by similarity)
            all_recommendations = ml_result["data"]["recommendations"]
            
            # Get top 3 recommendations (index 0-2)
            recommendations = all_recommendations[0:3] if len(all_recommendations) >= 3 else all_recommendations
            
            # Comment out pagination for eligible internships and return 20 directly
            # page_size = 5
            # start_index = 3 + (page - 1) * page_size
            # end_index = start_index + page_size
            
            # eligible = all_recommendations[start_index:end_index] if len(all_recommendations) > start_index else []
            
            # Return 20 internships directly (after top 3 recommendations)
            eligible = all_recommendations[3:23] if len(all_recommendations) > 3 else []
            
            # Calculate pagination metadata
            # total_eligible = len(all_recommendations) - 3 if len(all_recommendations) > 3 else 0
            # total_pages = (total_eligible + page_size - 1) // page_size if total_eligible > 0 else 0
            
            # Set pagination metadata for 20 direct results
            total_eligible = len(eligible)
            total_pages = 1  # Only one page since we return 20 directly
            
            # Add optional sections if requested (reuse existing functions)
            skill_info = {}
            skill_questions = {}
            interview_questions = []
            
            user_skills = student_data["student"]["Skills"]
            
            if include_quiz or include_skill_questions:
                try:
                    skill_info = load_skill_info()
                except Exception:
                    skill_info = {}
            
            if include_quiz:
                try:
                    recommendations = add_mcqs_and_missing_skills_to_internships(recommendations, skill_info, user_skills)
                    eligible = add_mcqs_and_missing_skills_to_internships(eligible, skill_info, user_skills)
                except Exception:
                    for internship in recommendations + eligible:
                        internship['mcqs'] = []
                        internship['missing_skills'] = []
            
            if include_skill_questions:
                try:
                    skill_questions = load_skill_questions()
                    recommendations = attach_skill_questions_to_internships(recommendations, skill_questions, user_skills, per_internship=10)
                    eligible = attach_skill_questions_to_internships(eligible, skill_questions, user_skills, per_internship=10)
                except Exception:
                    for internship in recommendations + eligible:
                        internship['skill_questions'] = []
            
            if include_interview_questions:
                try:
                    interview_questions = load_interview_questions()
                except Exception:
                    interview_questions = []
            
            # Build response
            response_payload = {
                "user_details": {
                    "username": current_user.username,
                    "name": profile.get("name"),
                    "state": profile.get("state"),
                    "preferred_sectors": profile.get("preferred_sectors"),
                    "work_mode_preference": profile.get("work_mode_preference"),
                    "stipend_expectation": profile.get("stipend_expectation"),
                    "support_language": profile.get("support_language"),
                    "extracted_data": {
                        "skills": resume_data.get("skills"),
                        "gpa": resume_data.get("gpa"),
                        "academic_year": resume_data.get("academic_year")
                    }
                },
                "recommendations": recommendations,
                "eligible": eligible,
                "pagination": {
                    "current_page": 1,  # Always page 1 since we return 20 directly
                    "page_size": 20,  # Return 20 internships directly
                    "total_eligible": total_eligible,
                    "total_pages": total_pages,
                    "has_next_page": False,  # No pagination, so no next page
                    "has_previous_page": False  # No pagination, so no previous page
                },
                "user_profile_used": {
                    "name": profile["name"],
                    "skills": user_skills,
                    "gpa": student_data["student"]["GPA"],
                    "year": student_data["student"]["Year"]
                }
            }
            
            if include_interview_questions:
                response_payload["interview_questions"] = interview_questions
            
            return JSONResponse(content={
                "status": "success",
                "data": response_payload
            })
        
        else:
            raise HTTPException(status_code=500, detail="Failed to generate recommendations")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Processing error")


@router.get("/profile/details")
async def get_profile_details(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db),
    include_quiz: bool = Query(False, description="Include MCQ quiz in response"),
    include_skill_questions: bool = Query(False, description="Include skill-specific questions in response"),
    include_interview_questions: bool = Query(False, description="Include interview questions in response"),
):
    """
    Return stored user details and internship recommendations (top 3 + next 20 eligible).
    This endpoint does NOT modify stored data; it's read-only.
    """
    try:
        user_data = crud.get_user_resume_data(db, current_user.username)
        if not user_data or not user_data.get("has_resume"):
            raise HTTPException(status_code=404, detail="User profile or resume data not found")

        profile = user_data["profile"]
        resume_data = user_data["resume_data"]

        if not all([profile.get("name"), profile.get("state"), profile.get("preferred_sectors")]):
            raise HTTPException(status_code=400, detail="Incomplete profile. Update name, state and preferred sectors first.")

        student_data = {
            "student": {
                "Name": profile["name"],
                "GPA": resume_data.get("gpa", 7.5),
                "Year": 2,
                "Skills": resume_data.get("skills", ["Communication", "Problem Solving", "Teamwork"]),
                "State": profile["state"],
                "Preferred_Sectors": profile.get("preferred_sectors", []),
                "Work_Mode_Preference": profile.get("work_mode_preference", "Remote"),
                "Stipend_Expectation": profile.get("stipend_expectation", 10000),
                "Support_Language": profile.get("support_language", "English"),
            }
        }

        ml_result = ml_api_response(student_data, top_n=23)
        if ml_result["status"] != "success" or not ml_result["data"].get("success"):
            raise HTTPException(status_code=500, detail="Failed to generate recommendations")

        all_recommendations = ml_result["data"]["recommendations"]
        recommendations = all_recommendations[0:3] if len(all_recommendations) >= 3 else all_recommendations
        eligible = all_recommendations[3:23] if len(all_recommendations) > 3 else []

        # Optionally enrich internships
        skill_info = {}
        if include_quiz or include_skill_questions:
            try:
                skill_info = load_skill_info()
            except Exception:
                skill_info = {}

        if include_quiz:
            try:
                recommendations = add_mcqs_and_missing_skills_to_internships(recommendations, skill_info, student_data["student"]["Skills"])
                eligible = add_mcqs_and_missing_skills_to_internships(eligible, skill_info, student_data["student"]["Skills"])
            except Exception:
                for internship in recommendations + eligible:
                    internship["mcqs"] = []
                    internship["missing_skills"] = []

        if include_skill_questions:
            try:
                skill_questions = load_skill_questions()
                recommendations = attach_skill_questions_to_internships(recommendations, skill_questions, student_data["student"]["Skills"], per_internship=10)
                eligible = attach_skill_questions_to_internships(eligible, skill_questions, student_data["student"]["Skills"], per_internship=10)
            except Exception:
                for internship in recommendations + eligible:
                    internship["skill_questions"] = []

        interview_questions = []
        if include_interview_questions:
            try:
                interview_questions = load_interview_questions()
            except Exception:
                interview_questions = []

        response_payload = {
            "user_details": {
                "username": current_user.username,
                "name": profile.get("name"),
                "state": profile.get("state"),
                "preferred_sectors": profile.get("preferred_sectors"),
                "work_mode_preference": profile.get("work_mode_preference"),
                "stipend_expectation": profile.get("stipend_expectation"),
                "support_language": profile.get("support_language"),
                "extracted_data": {
                    "skills": resume_data.get("skills"),
                    "gpa": resume_data.get("gpa"),
                    "academic_year": resume_data.get("academic_year"),
                },
            },
            "recommendations": recommendations,
            "eligible": eligible,
            "pagination": {
                "current_page": 1,
                "page_size": 20,
                "total_eligible": len(eligible),
                "total_pages": 1,
                "has_next_page": False,
                "has_previous_page": False,
            },
        }

        if include_interview_questions:
            response_payload["interview_questions"] = interview_questions

        return JSONResponse(content={"status": "success", "data": response_payload})

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Processing error")


@router.put("/profile/update-resume")
async def update_resume(
    image: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Update user's stored resume with a new resume image.
    This will replace the existing resume and re-extract data.
    """
    try:
        if not image or not image.filename:
            raise HTTPException(status_code=400, detail="No image file provided")
        
        # Read file content for storage
        file_content = await image.read()
        
        # Create temporary file for OCR processing
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
            temp_file.write(file_content)
            temp_image_path = temp_file.name
        
        try:
            ocr_result = predict(temp_image_path)
            
            if ocr_result is None:
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded image does not appear to be a resume. Please upload a clear image of your resume with readable text."
                )
            
            # Extract data (same logic as upload-data)
            extracted_skills = None
            extracted_gpa = None
            extracted_year = None
            valid_data_count = 0

            if ocr_result and isinstance(ocr_result, dict):
                skills_from_ocr = ocr_result.get("skills")
                if skills_from_ocr and isinstance(skills_from_ocr, list) and len(skills_from_ocr) > 0:
                    if not (len(skills_from_ocr) == 3 and 
                           set(skills_from_ocr) == {"Communication", "Problem Solving", "Teamwork"}):
                        extracted_skills = skills_from_ocr
                        valid_data_count += 1

                gpa_info = ocr_result.get("gpa")
                if gpa_info and isinstance(gpa_info, dict):
                    gpa_value = gpa_info.get("gpa")
                    if gpa_value and gpa_value != "7.5": 
                        try:
                            extracted_gpa = float(gpa_value)
                            if 0 < extracted_gpa <= 10: 
                                valid_data_count += 1
                        except (ValueError, TypeError):
                            pass

                academic_year = ocr_result.get("academic_year")
                if academic_year and academic_year != "2022-2026": 
                    extracted_year = academic_year
                    valid_data_count += 1

            if valid_data_count == 0:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid resume image. Please upload a clear image of your resume containing readable text with skills, GPA, or academic year information."
                )

            ocr_skills = extracted_skills if extracted_skills else ["Communication", "Problem Solving", "Teamwork"]
            ocr_gpa = extracted_gpa if extracted_gpa else 7.5
            
            # Save new resume file
            filename, file_path = file_utils.save_resume_file(
                file_content, 
                current_user.username, 
                image.filename
            )
            
            # Update user's resume data in database
            updated_user = crud.update_user_resume(
                db=db,
                username=current_user.username,
                resume_filename=filename,
                resume_path=file_path,
                skills=ocr_skills,
                gpa=ocr_gpa,
                academic_year=extracted_year
            )
            
            if not updated_user:
                raise HTTPException(status_code=404, detail="User not found")
            
            # Clean up old resume files
            file_utils.cleanup_old_resume_files(current_user.username, filename)
            
            return JSONResponse(content={
                "status": "success",
                "message": "Resume updated successfully",
                "data": {
                    "resume_filename": filename,
                    "extracted_data": {
                        "skills": ocr_skills,
                        "gpa": ocr_gpa,
                        "academic_year": extracted_year
                    }
                }
            })
            
        finally:
            if os.path.exists(temp_image_path):
                os.unlink(temp_image_path)
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to update resume")


@router.delete("/profile/delete-resume")
async def delete_resume(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Delete user's stored resume and extracted data.
    This will require the user to upload a new resume for future recommendations.
    """
    try:
        deleted_user = crud.delete_user_resume(db, current_user.username)
        
        if not deleted_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Resume deleted successfully"
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to delete resume")


@router.put("/profile/update")
async def update_profile(
    profile_data: schemas.UserProfile,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    Update user's profile information (name, state, preferences, etc.)
    without changing resume data.
    """
    try:
        updated_user = crud.update_user_profile(
            db=db,
            username=current_user.username,
            name=profile_data.name,
            state=profile_data.state,
            preferred_sectors=profile_data.preferred_sectors,
            work_mode_preference=profile_data.work_mode_preference,
            stipend_expectation=profile_data.stipend_expectation,
            support_language=profile_data.support_language
        )
        
        if not updated_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Profile updated successfully"
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to update profile")


def get_csv_file_path(filename: str) -> str:
    """Get the full path to a CSV file in the ML/prediction directory."""
    # Get the absolute path to this file's directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Navigate to the ML/prediction directory
    return os.path.normpath(
        os.path.join(current_dir, '..', '..', 'ML', 'prediction', filename)
    )


def load_csv_data(filename: str, fallback_data: List[Dict] = None) -> List[Dict]:
    """Load data from a CSV file with error handling and fallback."""
    file_path = get_csv_file_path(filename)
    data = []
    
    try:
        # Try different encodings in order of preference
        encodings = ['utf-16', 'utf-8', 'utf-8-sig', 'latin-1']
        
        for encoding in encodings:
            try:
                with open(file_path, newline='', encoding=encoding) as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # Clean up the data by stripping quotes and whitespace
                        cleaned_row = {}
                        for k, v in row.items():
                            if k is not None and v is not None:
                                # Ensure v is a string before applying strip operations
                                if isinstance(v, str):
                                    cleaned_row[k] = v.strip('"').strip()
                                else:
                                    cleaned_row[k] = str(v).strip('"').strip()
                        data.append(cleaned_row)
                    break  # If successful, exit the encoding loop
            except (UnicodeDecodeError, UnicodeError):
                continue  # Try next encoding
            except Exception as e:
                # If it's not an encoding error, break and handle below
                break
                
    except FileNotFoundError:
        if fallback_data:
            return fallback_data
        return []
    except Exception:
        return []
    
    return data


def load_interview_questions() -> List[Dict]:
    """Load interview questions from CSV file with fallback data."""
    fallback_questions = [
        {
            'question': 'Tell me about yourself.',
            'suggested_answer': 'Suggested Answer: Give a brief professional summary highlighting your background, key skills, and what makes you a good fit for this role.'
        },
        {
            'question': 'Why do you want this internship?',
            'suggested_answer': 'Suggested Answer: Connect your career goals with what this internship offers. Mention specific skills you want to develop and how it aligns with your interests.'
        }
    ]
    
    return load_csv_data('interview_questions.csv', fallback_questions)


def load_skill_info() -> Dict:
    """Load skill resource descriptions for MCQ generation."""
    skill_info = {}
    data = load_csv_data('skill_learning_resources.csv')
    
    for row in data:
        skill_key = row.get('skill', '').strip().lower()
        if skill_key:
            skill_info[skill_key] = {
                'category': row.get('category', ''),
                'description': row.get('description', ''),
                'difficulty': row.get('difficulty', '')
            }
    
    return skill_info


def load_skill_questions() -> Dict:
    """Load skill-tagged questions into a dict keyed by normalized skill name."""
    skill_questions = {}
    data = load_csv_data('skill_questions.csv')
    
    for row in data:
        skill = row.get('skill', '').strip().lower()
        if not skill:
            continue
            
        entry = {
            'question_type': row.get('question_type', '').strip(),
            'question': row.get('question', '').strip(),
            'sample_answer': row.get('sample_answer', '').strip(),
            'difficulty': row.get('difficulty', '').strip(),
            'tags': [t.strip() for t in row.get('tags', '').split('|') if t.strip()]
        }
        
        skill_questions.setdefault(skill, []).append(entry)
    
    return skill_questions


def generate_mcq_for_skill(skill: str, skill_info: Dict) -> Dict:
    """Generate a single MCQ for a given skill."""
    s_norm = skill.strip().lower()
    info = skill_info.get(s_norm, {})
    desc = info.get('description', '')
    category = info.get('category', '')

    # If skill not in our database, create a generic question
    if not info:
        desc = f"{skill} is a skill commonly used in software development and technology."
        category = "general"

    # Template types with better question formats
    templates = []
    if 'programming' in category.lower() or s_norm in ('python', 'java', 'javascript', 'cpp', 'c++'):
        templates.extend([
            (f"What is {skill} primarily used for?", desc or f"{skill} is a versatile programming language used for software development, web applications, and automation."),
            (f"Which of the following best describes {skill}?", desc or f"A high-level programming language known for its readability and versatility."),
            (f"In software development, {skill} is commonly used for:", desc or f"Building applications, writing scripts, and developing software solutions.")
        ])
    elif 'data' in category.lower() or 'machine' in category.lower() or s_norm in ('pandas', 'numpy', 'tensorflow', 'pytorch', 'sql'):
        templates.extend([
            (f"What is the primary purpose of {skill}?", desc or f"{skill} is used for data analysis, manipulation, and machine learning tasks."),
            (f"Which statement about {skill} is most accurate?", desc or f"A powerful tool for data processing and analysis in various industries."),
            (f"In data science, {skill} is primarily used for:", desc or f"Data manipulation, analysis, and building predictive models.")
        ])
    elif 'design' in category.lower() or 'ux' in s_norm or 'ui' in s_norm or 'figma' in s_norm or 'photoshop' in s_norm:
        templates.extend([
            (f"What is {skill} primarily used for in design?", desc or f"{skill} is used for creating user interfaces, prototypes, and visual designs."),
            (f"Which best describes {skill}'s role in product development?", desc or f"A design tool for creating user experiences and visual interfaces."),
            (f"In UX/UI design, {skill} helps with:", desc or f"Creating wireframes, prototypes, and visual design elements.")
        ])
    elif 'web' in category.lower() or s_norm in ('html', 'css', 'react', 'angular', 'vue', 'nodejs'):
        templates.extend([
            (f"What is {skill} used for in web development?", desc or f"{skill} is used for building and styling web applications and websites."),
            (f"Which statement about {skill} in web development is correct?", desc or f"An essential technology for creating modern web applications."),
            (f"In frontend/backend development, {skill} is used for:", desc or f"Building user interfaces and web application functionality.")
        ])
    else:
        templates.extend([
            (f"What is {skill} commonly used for?", desc or f"{skill} is a valuable skill used in technology and professional environments."),
            (f"Which statement about {skill} is most accurate?", desc or f"A useful tool or skill that enhances productivity and capabilities."),
            (f"In professional settings, {skill} helps with:", desc or f"Improving efficiency and achieving better results in various tasks.")
        ])

    q_template, correct_text = random.choice(templates)

    # Create better distractor options
    other_skills = [k for k in skill_info.keys() if k != s_norm]
    distractors = []
    random.shuffle(other_skills)
    
    # Try to get descriptions from other skills
    for other in other_skills:
        if len(distractors) >= 3:
            break
        d = skill_info[other].get('description') or f"{other} is used in technology"
        # Only use if it's a meaningful description
        if d and not d.startswith(f"{other} is used in technology"):
            distractors.append(d if len(d) < 120 else d[:117] + '...')
    
    # If we don't have enough good distractors, create skill-specific ones
    skill_category = info.get('category', '').lower()
    fallback_distractors = []
    
    if 'programming' in skill_category or s_norm in ('python', 'java', 'javascript', 'cpp', 'c++'):
        fallback_distractors = [
            "A database management system used for storing data",
            "A design tool for creating user interfaces",
            "A project management methodology for teams",
            "A cloud computing platform for hosting applications"
        ]
    elif 'data' in skill_category or s_norm in ('sql', 'pandas', 'numpy', 'tensorflow', 'pytorch'):
        fallback_distractors = [
            "A web framework for building user interfaces",
            "A version control system for tracking code changes",
            "A mobile app development platform",
            "A cybersecurity tool for network protection"
        ]
    elif 'design' in skill_category or 'ux' in s_norm or 'figma' in s_norm:
        fallback_distractors = [
            "A programming language for web development",
            "A database query language for data retrieval",
            "A machine learning framework for AI models",
            "A cloud storage service for file management"
        ]
    else:
        fallback_distractors = [
            "A tool primarily used for data visualization",
            "A framework designed for mobile app development",
            "A platform focused on cloud infrastructure management",
            "A library specialized in machine learning algorithms"
        ]
    
    # Add fallback distractors if needed
    random.shuffle(fallback_distractors)
    while len(distractors) < 3 and fallback_distractors:
        distractors.append(fallback_distractors.pop())
    
    # Only use generic fallback as last resort
    while len(distractors) < 3:
        distractors.append('Not primarily used for this purpose')

    options = [correct_text] + distractors[:3]
    random.shuffle(options)
    correct_option = 'abcd'[options.index(correct_text)]

    explanation = correct_text if correct_text else (info.get('description', '') or f"{skill} is commonly used in this domain.")

    return {
        'skill': skill,
        'question': q_template,
        'option_a': options[0],
        'option_b': options[1],
        'option_c': options[2],
        'option_d': options[3],
        'correct_option': correct_option,
        'explanation': explanation
    }


def add_mcqs_and_missing_skills_to_internships(internships: List[Dict], skill_info: Dict, user_skills: List[str]) -> List[Dict]:
    """Add MCQs and missing skills with resources to a list of internships."""
    for internship in internships:
        required_skills = internship.get('required_skills', '')
        
        if isinstance(required_skills, str) and required_skills.strip():
            skills_list = [skill.strip() for skill in required_skills.split(',') if skill.strip()]
        else:
            skills_list = []
        
        # Find missing skills for this internship
        from ML.prediction.skill_gap_analysis import find_missing_skills
        missing_skills = find_missing_skills(user_skills, skills_list)
        
        # Get learning resources for missing skills
        missing_skills_with_resources = []
        for skill in missing_skills:
            skill_resource = get_skill_learning_resources(skill)
            missing_skills_with_resources.append({
                'skill': skill,
                'resources': skill_resource
            })
        
        # Add missing skills to internship
        internship['missing_skills'] = missing_skills_with_resources
        
        # Generate 10 MCQs for this internship
        internship_mcqs = []
        target_mcqs = 10
        
        # If we have skills, generate multiple MCQs per skill to reach 10 total
        if skills_list:
            mcqs_per_skill = max(1, target_mcqs // len(skills_list))
            remaining_mcqs = target_mcqs % len(skills_list)
            
            for i, skill in enumerate(skills_list):
                if skill.strip():
                    # Generate base number of MCQs for this skill
                    skill_mcq_count = mcqs_per_skill
                    # Add one extra MCQ to first few skills if there's a remainder
                    if i < remaining_mcqs:
                        skill_mcq_count += 1
                    
                    # Generate multiple MCQs for this skill
                    for _ in range(skill_mcq_count):
                        try:
                            mcq = generate_mcq_for_skill(skill.strip(), skill_info)
                            internship_mcqs.append(mcq)
                            if len(internship_mcqs) >= target_mcqs:
                                break
                        except Exception:
                            # If MCQ generation fails for this skill, continue with others
                            continue
                
                if len(internship_mcqs) >= target_mcqs:
                    break
        
        # If we still don't have enough MCQs, generate generic ones
        while len(internship_mcqs) < target_mcqs:
            try:
                # Use a random skill from skill_info or create a generic question
                if skill_info:
                    random_skill = random.choice(list(skill_info.keys()))
                    mcq = generate_mcq_for_skill(random_skill, skill_info)
                    internship_mcqs.append(mcq)
                else:
                    # Create a generic MCQ if no skill info available
                    generic_mcq = {
                        'skill': 'General',
                        'question': f'Which skill is important for {internship.get("domain", "technology")} roles?',
                        'option_a': 'Communication skills',
                        'option_b': 'Problem solving',
                        'option_c': 'Technical expertise',
                        'option_d': 'All of the above',
                        'correct_option': 'd',
                        'explanation': 'All skills are important for professional roles.'
                    }
                    internship_mcqs.append(generic_mcq)
            except Exception:
                break
        
        # Add MCQs directly to the internship object
        internship['mcqs'] = internship_mcqs[:target_mcqs]  # Ensure exactly 10 MCQs
    
    return internships


def attach_skill_questions_to_internships(internships, skill_questions, user_skills, per_internship=10):
    """Attach 3-5 relevant skill questions per internship using exact and partial matching."""
    for internship in internships:
        required_skills = internship.get('required_skills','')
        if isinstance(required_skills, str) and required_skills.strip():
            skills_list = [s.strip() for s in required_skills.split(',') if s.strip()]
        else:
            skills_list = []

        collected = []
        # exact matches first
        for skill in skills_list:
            k = skill.strip().lower()
            if k in skill_questions:
                collected.extend(skill_questions[k])
            # try simpler normalization: remove spaces and dashes
            k2 = k.replace(' ','_').replace('-','_')
            if k2 in skill_questions:
                collected.extend(skill_questions[k2])

        # If not enough, try tag/contains matching
        if len(collected) < per_internship:
            for k, qlist in skill_questions.items():
                for s in skills_list:
                    if s.strip().lower() in k or k in s.strip().lower():
                        collected.extend(qlist)
                        if len(collected) >= per_internship:
                            break
                if len(collected) >= per_internship:
                    break

        # If still not enough, add random questions from user's skills
        if len(collected) < per_internship and user_skills:
            for us in user_skills:
                uk = us.strip().lower()
                if uk in skill_questions:
                    collected.extend(skill_questions[uk])
                if len(collected) >= per_internship:
                    break

        # Deduplicate and limit
        unique = []
        seen = set()
        for q in collected:
            key = (q.get('question_type'), q.get('question'))
            if key in seen:
                continue
            seen.add(key)
            unique.append(q)
            if len(unique) >= per_internship:
                break

        internship['skill_questions'] = unique

    return internships


@router.post("/upload-data/")
async def upload_data(
    image: UploadFile = File(...),
    name: str = Form(...),
    state: str = Form(...),
    preferred_sectors: str = Form(...),
    work_mode_preference: str = Form(...),
    stipend_expectation: float = Form(...),
    support_language: str = Form(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db),
    include_quiz: bool = Query(False, description="Include MCQ quiz in response"),
    include_skill_questions: bool = Query(False, description="Include skill-specific questions in response"),
    include_interview_questions: bool = Query(False, description="Include interview questions in response"),
    page: int = Query(1, description="Page number for eligible internships pagination (default: 1)", ge=1),
):
    """
    Upload resume image and get internship recommendations with optional quiz and questions.
    **Requires authentication** - resume and profile data will be stored for the authenticated user.
    
    Form Parameters:
    - **image**: Resume image file (required)
    - **name**: Student name (required)
    - **state**: State/location (required)
    - **preferred_sectors**: Comma-separated preferred sectors (required)
    - **work_mode_preference**: Work mode preference (required)
    - **stipend_expectation**: Expected stipend amount (required)
    - **support_language**: Support language preference (required)
    
    Query Parameters:
    - **include_quiz**: Whether to include MCQ quiz in response (default: False)
    - **include_skill_questions**: Whether to include skill-specific questions (default: False)  
    - **include_interview_questions**: Whether to include interview questions (default: False)
    - **page**: Page number for eligible internships pagination (default: 1, 5 internships per page)
    
    Returns internship recommendations and stores user data for future use.
    """
    try:
        if not image or not image.filename:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "No image file provided",
                },
            )

        # Read file content for storage
        file_content = await image.read()
        
        # Create temporary file for OCR processing
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
            temp_file.write(file_content)
            temp_image_path = temp_file.name

        try:
            ocr_result = predict(temp_image_path)

            if ocr_result is None:
                return JSONResponse(
                    status_code=400,
                    content={
                        "status": "error",
                        "message": "The uploaded image does not appear to be a resume. Please upload a clear image of your resume with readable text.",
                        "error_type": "not_a_resume"
                    },
                )

            extracted_skills = None
            extracted_gpa = None
            extracted_year = None
            valid_data_count = 0

            if ocr_result and isinstance(ocr_result, dict):
                skills_from_ocr = ocr_result.get("skills")
                if skills_from_ocr and isinstance(skills_from_ocr, list) and len(skills_from_ocr) > 0:
                    if not (len(skills_from_ocr) == 3 and 
                           set(skills_from_ocr) == {"Communication", "Problem Solving", "Teamwork"}):
                        extracted_skills = skills_from_ocr
                        valid_data_count += 1

                gpa_info = ocr_result.get("gpa")
                if gpa_info and isinstance(gpa_info, dict):
                    gpa_value = gpa_info.get("gpa")
                    if gpa_value and gpa_value != "7.5": 
                        try:
                            extracted_gpa = float(gpa_value)
                            if 0 < extracted_gpa <= 10: 
                                valid_data_count += 1
                        except (ValueError, TypeError):
                            pass

                academic_year = ocr_result.get("academic_year")
                if academic_year and academic_year != "2022-2026": 
                    extracted_year = academic_year
                    valid_data_count += 1

            if valid_data_count == 0:
                return JSONResponse(
                    status_code=400,
                    content={
                        "status": "error",
                        "message": "Invalid resume image. Please upload a clear image of your resume containing readable text with skills, GPA, or academic year information.",
                        "error_type": "invalid_resume_image"
                    },
                )

            ocr_skills = extracted_skills if extracted_skills else ["Communication", "Problem Solving", "Teamwork"]
            ocr_gpa = extracted_gpa if extracted_gpa else 7.5
            
            if extracted_year:
                if "2022-2026" in str(extracted_year) or "2023-2027" in str(extracted_year):
                    ocr_year = 3
                elif "2024-2028" in str(extracted_year) or "2025-2029" in str(extracted_year):
                    ocr_year = 2
                else:
                    ocr_year = 2
            else:
                ocr_year = 2

            if not ocr_skills or not isinstance(ocr_skills, list):
                ocr_skills = ["Communication", "Problem Solving", "Teamwork"]
            if not isinstance(ocr_gpa, (int, float)) or ocr_gpa <= 0:
                ocr_gpa = 7.5
            if not isinstance(ocr_year, int) or ocr_year <= 0:
                ocr_year = 2

            # Store resume file and data in database
            try:
                # Save resume file
                filename, file_path = file_utils.save_resume_file(
                    file_content,
                    current_user.username,
                    image.filename,
                )

                # Update user's resume data
                crud.update_user_resume(
                    db=db,
                    username=current_user.username,
                    resume_filename=filename,
                    resume_path=file_path,
                    skills=ocr_skills,
                    gpa=ocr_gpa,
                    academic_year=extracted_year,
                )

                # Update user's profile data
                preferred_sectors_list = [sector.strip() for sector in preferred_sectors.split(",")]
                crud.update_user_profile(
                    db=db,
                    username=current_user.username,
                    name=name,
                    state=state,
                    preferred_sectors=preferred_sectors_list,
                    work_mode_preference=work_mode_preference,
                    stipend_expectation=stipend_expectation,
                    support_language=support_language,
                )

                # Clean up old resume files
                file_utils.cleanup_old_resume_files(current_user.username, filename)

            except Exception:
                # If database update fails, return failure
                return JSONResponse(status_code=500, content={
                    "status": "error",
                    "message": "Failed to store resume/profile data",
                })

            # Return minimal success response (store only)
            return JSONResponse(content={"status": "success"})

        finally:
            if os.path.exists(temp_image_path):
                os.unlink(temp_image_path)

    except HTTPException:
        raise
    except Exception:
            return JSONResponse(
                status_code=500,
                content={"status": "error", "message": "Processing error"},
            )


@router.post("/quiz/")
async def quiz_for_skills(
    request: SkillLearningRequest,
    count: int = Query(10, description="Number of MCQs to generate", ge=1, le=50),
    difficulty: str = Query("mixed", description="Difficulty level: easy, medium, hard, or mixed"),
    include_all_skills: bool = Query(True, description="Whether to include questions from all provided skills")
):
    """
    Generate a set of MCQs for provided skills with customizable parameters.
    
    - **count**: Number of MCQs to generate (1-50)
    - **difficulty**: Difficulty level (easy, medium, hard, or mixed)
    - **include_all_skills**: Whether to ensure questions from all provided skills
    """
    try:
        skills = request.skills or []
        if not isinstance(skills, list) or len(skills) == 0:
            return JSONResponse(status_code=400, content={"status": "error", "message": "No skills provided"})

        # Validate difficulty parameter
        valid_difficulties = ["easy", "medium", "hard", "mixed"]
        if difficulty not in valid_difficulties:
            return JSONResponse(
                status_code=400, 
                content={
                    "status": "error", 
                    "message": f"Invalid difficulty level. Must be one of: {', '.join(valid_difficulties)}"
                }
            )

        skill_info = load_skill_info()
        mcqs = []
        
        if include_all_skills and len(skills) > 0:
            # Ensure at least one question per skill
            questions_per_skill = max(1, count // len(skills))
            remaining_questions = count % len(skills)
            
            for i, skill in enumerate(skills):
                skill_question_count = questions_per_skill
                if i < remaining_questions:
                    skill_question_count += 1
                
                for _ in range(skill_question_count):
                    mcq = generate_mcq_for_skill(skill, skill_info)
                    if difficulty != "mixed":
                        mcq['difficulty'] = difficulty
                    mcqs.append(mcq)
                    if len(mcqs) >= count:
                        break
                
                if len(mcqs) >= count:
                    break
        else:
            # Generate questions without ensuring all skills are covered
            for skill in skills:
                if len(mcqs) >= count:
                    break
                mcq = generate_mcq_for_skill(skill, skill_info)
                if difficulty != "mixed":
                    mcq['difficulty'] = difficulty
                mcqs.append(mcq)
        
        # Fill remaining slots with random skills if needed
        while len(mcqs) < count:
            random_skill = random.choice(list(skill_info.keys())) if skill_info else "General"
            mcq = generate_mcq_for_skill(random_skill, skill_info)
            if difficulty != "mixed":
                mcq['difficulty'] = difficulty
            mcqs.append(mcq)

        return JSONResponse(content={
            "status": "success", 
            "mcqs": mcqs[:count],
            "metadata": {
                "requested_count": count,
                "actual_count": len(mcqs[:count]),
                "difficulty": difficulty,
                "skills_covered": skills,
                "include_all_skills": include_all_skills
            }
        })
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": "Failed to generate quiz"})


@router.post("/skill-questions/")
async def skill_questions_for_skills(
    request: SkillLearningRequest, 
    count: int = Query(10, description="Number of skill questions to return", ge=1, le=100),
    difficulty: str = Query("all", description="Filter by difficulty: easy, medium, hard, or all"),
    question_type: str = Query("all", description="Filter by question type: technical, behavioral, scenario, or all"),
    prioritize_user_skills: bool = Query(True, description="Prioritize questions from user's provided skills")
):
    """
    Return a set of skill-tagged questions for the provided skills with filtering options.
    
    - **count**: Number of questions to return (1-100)
    - **difficulty**: Filter by difficulty level (easy, medium, hard, or all)
    - **question_type**: Filter by question type (technical, behavioral, scenario, or all)
    - **prioritize_user_skills**: Whether to prioritize questions from provided skills
    """
    try:
        skills = request.skills or []
        if not isinstance(skills, list) or len(skills) == 0:
            return JSONResponse(status_code=400, content={"status": "error", "message": "No skills provided"})

        # Validate parameters
        valid_difficulties = ["easy", "medium", "hard", "beginner", "intermediate", "advanced", "all"]
        valid_question_types = ["technical", "behavioral", "scenario", "coding", "short_answer", "mcq", "all"]
        
        if difficulty not in valid_difficulties:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": f"Invalid difficulty. Must be one of: {', '.join(valid_difficulties)}"
                }
            )
        
        if question_type not in valid_question_types:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": f"Invalid question_type. Must be one of: {', '.join(valid_question_types)}"
                }
            )

        skill_questions = load_skill_questions()
        collected = []
        
        # Filter function for questions with better difficulty mapping
        def filter_question(question):
            q_difficulty = question.get('difficulty', '').lower()
            q_type = question.get('question_type', '').lower()
            
            # Map difficulty levels
            difficulty_map = {
                'easy': ['easy', 'beginner'],
                'medium': ['medium', 'intermediate'], 
                'hard': ['hard', 'advanced'],
                'beginner': ['beginner', 'easy'],
                'intermediate': ['intermediate', 'medium'],
                'advanced': ['advanced', 'hard']
            }
            
            if difficulty != "all":
                allowed_difficulties = difficulty_map.get(difficulty.lower(), [difficulty.lower()])
                if q_difficulty not in allowed_difficulties:
                    return False
                    
            # Map question types (including CSV types)
            type_map = {
                'technical': ['technical', 'coding', 'short_answer', 'mcq'],
                'behavioral': ['behavioral'],
                'scenario': ['scenario']
            }
            
            if question_type != "all":
                if question_type.lower() in ['coding', 'short_answer', 'mcq']:
                    # Direct match for specific CSV types
                    if q_type != question_type.lower():
                        return False
                else:
                    # Use mapping for broader categories
                    allowed_types = type_map.get(question_type.lower(), [question_type.lower()])
                    if q_type not in allowed_types:
                        return False
            
            return True
        
        if prioritize_user_skills:
            # First, collect from user's skills
            for s in skills:
                k = s.strip().lower()
                if k in skill_questions:
                    filtered_questions = [q for q in skill_questions[k] if filter_question(q)]
                    collected.extend(filtered_questions)
                
                # Try alternative normalization
                k2 = k.replace(' ', '_').replace('-', '_')
                if k2 in skill_questions:
                    filtered_questions = [q for q in skill_questions[k2] if filter_question(q)]
                    collected.extend(filtered_questions)

        # If not enough questions, collect from all available skills
        if len(collected) < count:
            for skill_key, questions_list in skill_questions.items():
                if len(collected) >= count:
                    break
                    
                # Skip if we already processed this skill for user skills
                if prioritize_user_skills:
                    user_skill_keys = [s.strip().lower() for s in skills] + [s.strip().lower().replace(' ', '_').replace('-', '_') for s in skills]
                    if skill_key in user_skill_keys:
                        continue
                
                filtered_questions = [q for q in questions_list if filter_question(q)]
                collected.extend(filtered_questions)

        # Deduplicate questions
        unique_questions = []
        seen = set()
        for q in collected:
            question_key = (q.get('question_type', ''), q.get('question', ''))
            if question_key in seen:
                continue
            seen.add(question_key)
            unique_questions.append(q)
            if len(unique_questions) >= count:
                break

        # Statistics for response
        difficulty_counts = {}
        type_counts = {}
        skill_counts = {}
        
        for q in unique_questions:
            diff = q.get('difficulty', 'unknown').lower()
            q_type = q.get('question_type', 'unknown').lower()
            
            difficulty_counts[diff] = difficulty_counts.get(diff, 0) + 1
            type_counts[q_type] = type_counts.get(q_type, 0) + 1

        return JSONResponse(content={
            "status": "success", 
            "skill_questions": unique_questions,
            "metadata": {
                "requested_count": count,
                "actual_count": len(unique_questions),
                "filters_applied": {
                    "difficulty": difficulty,
                    "question_type": question_type,
                    "prioritize_user_skills": prioritize_user_skills
                },
                "statistics": {
                    "difficulty_distribution": difficulty_counts,
                    "type_distribution": type_counts,
                    "total_available": len(collected)
                },
                "user_skills": skills,
                "debug_info": {
                    "available_skills_in_db": list(skill_questions.keys())[:10] if skill_questions else [],
                    "total_skills_in_db": len(skill_questions) if skill_questions else 0,
                    "skills_matched": [s for s in skills if s.strip().lower() in skill_questions or s.strip().lower().replace(' ', '_').replace('-', '_') in skill_questions]
                }
            }
        })
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": "Failed to fetch skill questions"})


@router.get("/interview-questions/")
async def interview_questions_endpoint():
    """
    Return a fixed set of 10 predefined interview questions.
    """
    predefined_questions = [
        {
            "question": "Tell me about a challenging project you worked on.",
            "suggested_answer": "Structure your answer using the STAR method (Situation, Task, Action, Result).",
        },
        {
            "question": "Why do you want to work for our company?",
            "suggested_answer": "Research the company beforehand. Mention specific aspects like their mission, values, or products.",
        },
        {
            "question": "Where do you see yourself in 5 years?",
            "suggested_answer": "Show ambition while being realistic. Mention skills you want to develop and roles you aspire to.",
        },
        {
            "question": "What are your greatest strengths?",
            "suggested_answer": "Choose 2-3 relevant strengths with specific examples that relate to the job requirements.",
        },
        {
            "question": "What is your biggest weakness?",
            "suggested_answer": "Choose a real weakness but show how you're actively working to improve it.",
        },
        {
            "question": "Why are you leaving your current position?",
            "suggested_answer": "Stay positive and focus on growth opportunities, like seeking new challenges or skill development.",
        },
        {
            "question": "Describe a time when you had to work with a difficult team member.",
            "suggested_answer": "Use the STAR method. Focus on communication, finding common ground, and maintaining professionalism.",
        },
        {
            "question": "How do you handle stress and pressure?",
            "suggested_answer": "Provide specific stress management techniques and give an example of successfully managing a high-pressure situation.",
        },
        {
            "question": "What motivates you at work?",
            "suggested_answer": "Mention intrinsic motivators like learning new skills, solving problems, or contributing to team success.",
        },
        {
            "question": "Do you have any questions for us?",
            "suggested_answer": "Always have 2-3 thoughtful questions prepared about the role, team dynamics, or company culture.",
        },
    ]

    return JSONResponse(content={
        "status": "success",
        "interview_questions": predefined_questions,
        "metadata": {
            "total_questions": len(predefined_questions)
        }
    })


