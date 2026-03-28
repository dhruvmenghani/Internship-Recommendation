import pandas as pd
from typing import Dict, List, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def load_internship_data(file_path: str = None) -> pd.DataFrame:
    try:
        if file_path is None:
            import os

            current_dir = os.path.dirname(os.path.abspath(__file__))
            file_path = os.path.join(current_dir, "internship_test_dataset.csv")

        df = pd.read_csv(file_path)
        return df
    except Exception:
        raise


def validate_student_data(student_data: Dict) -> bool:
    try:
        if "student" not in student_data:
            return False

        student = student_data["student"]
        required_fields = ["Name", "GPA", "Year"]

        for field in required_fields:
            if field not in student:
                return False

        if not isinstance(student.get("GPA"), (int, float)):
            return False
        if not isinstance(student.get("Year"), int):
            return False

        return True
    except:
        return False


def create_student_profile(student: Dict) -> str:
    profile_parts = []

    if "Skills" in student and student["Skills"]:
        skills_text = " ".join(student["Skills"])
        profile_parts.append(skills_text)
        profile_parts.append(skills_text)

    if "Preferred_Sectors" in student and student["Preferred_Sectors"]:
        sectors_text = " ".join(student["Preferred_Sectors"])
        profile_parts.append(sectors_text)

    if "Work_Mode_Preference" in student:
        profile_parts.append(student["Work_Mode_Preference"])

    if "State" in student:
        profile_parts.append(student["State"])

    if "Support_Language" in student:
        profile_parts.append(student["Support_Language"])

    return " ".join(profile_parts)


def create_internship_profile(row) -> str:
    profile_parts = []

    if pd.notna(row["Title"]):
        profile_parts.append(row["Title"])
    if pd.notna(row["Domain"]):
        profile_parts.append(row["Domain"])

    if pd.notna(row["RequiredSkills"]):
        skills_text = row["RequiredSkills"]
        profile_parts.append(skills_text)
        profile_parts.append(skills_text)

    if pd.notna(row["Work_Mode"]):
        profile_parts.append(row["Work_Mode"])

    if pd.notna(row["State"]):
        profile_parts.append(row["State"])

    if pd.notna(row["Company_Type"]):
        profile_parts.append(row["Company_Type"])

    return " ".join(profile_parts)


def calculate_cosine_similarity(
    student_data: Dict, internships_df: pd.DataFrame
) -> List[Tuple[int, float]]:
    student_profile = create_student_profile(student_data["student"])
    internship_profiles = internships_df.apply(
        create_internship_profile, axis=1
    ).tolist()

    all_profiles = [student_profile] + internship_profiles

    vectorizer = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), max_features=1000, min_df=1
    )

    tfidf_matrix = vectorizer.fit_transform(all_profiles)

    student_vector = tfidf_matrix[0]
    internship_vectors = tfidf_matrix[1:]

    similarities = cosine_similarity(student_vector, internship_vectors).flatten()

    similarity_pairs = [(i, sim) for i, sim in enumerate(similarities)]
    similarity_pairs.sort(key=lambda x: x[1], reverse=True)

    return similarity_pairs


def check_eligibility(student: Dict, internship_row) -> Tuple[bool, str]:
    reasons = []

    if "MinGPA" in internship_row and pd.notna(internship_row["MinGPA"]):
        if student.get("GPA", 0) < internship_row["MinGPA"]:
            reasons.append(
                f"GPA {student.get('GPA')} < required {internship_row['MinGPA']}"
            )

    if "MinYear" in internship_row and pd.notna(internship_row["MinYear"]):
        if student.get("Year", 0) < internship_row["MinYear"]:
            reasons.append(
                f"Year {student.get('Year')} < required {internship_row['MinYear']}"
            )

    if "Work_Mode_Preference" in student and "Work_Mode" in internship_row:
        if pd.notna(internship_row["Work_Mode"]):
            if (
                student["Work_Mode_Preference"].lower()
                != internship_row["Work_Mode"].lower()
            ):
                if internship_row["Work_Mode"].lower() != "hybrid":
                    reasons.append(
                        f"Work mode mismatch: wants {student['Work_Mode_Preference']}, offered {internship_row['Work_Mode']}"
                    )

    is_eligible = len(reasons) == 0
    reason = "; ".join(reasons) if reasons else "Eligible"

    return is_eligible, reason


def filter_eligible_internships(
    student_data: Dict,
    internships_df: pd.DataFrame,
    similarity_pairs: List[Tuple[int, float]],
) -> List[Tuple[int, float, str]]:
    student = student_data["student"]
    eligible_internships = []

    for idx, similarity in similarity_pairs:
        internship_row = internships_df.iloc[idx]
        is_eligible, reason = check_eligibility(student, internship_row)

        if is_eligible:
            eligible_internships.append((idx, similarity, reason))

    return eligible_internships


def generate_recommendations(
    student_data: Dict, top_n: int = 3, data_file: str = None
) -> Dict:
    try:
        internships_df = load_internship_data(data_file)

        if not validate_student_data(student_data):
            return {
                "success": False,
                "message": "Invalid student data format",
                "recommendations": [],
                "all_eligible": [],
            }

        similarity_pairs = calculate_cosine_similarity(student_data, internships_df)

        eligible_internships = filter_eligible_internships(
            student_data, internships_df, similarity_pairs
        )

        if not eligible_internships:
            return {
                "success": False,
                "message": "No eligible internships found matching your criteria",
                "recommendations": [],
                "all_eligible": [],
            }

        top_recommendations = eligible_internships[:top_n]

        recommendations = []
        for idx, similarity, eligibility_reason in top_recommendations:
            internship = internships_df.iloc[idx]

            recommendation = {
                "internship_id": str(internship["InternshipID"]),
                "title": internship["Title"],
                "domain": internship["Domain"],
                "company_type": internship["Company_Type"],
                "required_skills": internship["RequiredSkills"],
                "work_mode": internship["Work_Mode"],
                "state": internship["State"],
                "stipend_amount": (
                    int(internship["Stipend_Amount"])
                    if pd.notna(internship["Stipend_Amount"])
                    else None
                ),
                "duration_months": (
                    int(internship["Duration_Months"])
                    if pd.notna(internship["Duration_Months"])
                    else None
                ),
                "first_timer_friendly": bool(internship["First_Timer_Friendly"]),
                "support_language": internship["Support_Language"],
                "min_gpa": (
                    float(internship["MinGPA"])
                    if pd.notna(internship["MinGPA"])
                    else None
                ),
                "min_year": (
                    int(internship["MinYear"])
                    if pd.notna(internship["MinYear"])
                    else None
                ),
                "similarity_score": float(f"{similarity:.3f}"),
                "match_percentage": float(f"{similarity * 100:.1f}"),
                "applied": False,  # Default false for applied status
            }

            recommendations.append(recommendation)

        all_eligible = []
        for idx, similarity, eligibility_reason in eligible_internships:
            internship = internships_df.iloc[idx]

            eligible_internship = {
                "internship_id": str(internship["InternshipID"]),
                "title": internship["Title"],
                "domain": internship["Domain"],
                "company_type": internship["Company_Type"],
                "required_skills": internship["RequiredSkills"],
                "work_mode": internship["Work_Mode"],
                "state": internship["State"],
                "stipend_amount": (
                    int(internship["Stipend_Amount"])
                    if pd.notna(internship["Stipend_Amount"])
                    else None
                ),
                "duration_months": (
                    int(internship["Duration_Months"])
                    if pd.notna(internship["Duration_Months"])
                    else None
                ),
                "first_timer_friendly": bool(internship["First_Timer_Friendly"]),
                "support_language": internship["Support_Language"],
                "min_gpa": (
                    float(internship["MinGPA"])
                    if pd.notna(internship["MinGPA"])
                    else None
                ),
                "min_year": (
                    int(internship["MinYear"])
                    if pd.notna(internship["MinYear"])
                    else None
                ),
                "similarity_score": float(f"{similarity:.3f}"),
                "match_percentage": float(f"{similarity * 100:.1f}"),
                "applied": False,  # Default false for applied status
            }

            all_eligible.append(eligible_internship)

        return {
            "success": True,
            "message": f"Found {len(recommendations)} top recommendations and {len(all_eligible)} total eligible internships",
            "student_info": {
                "name": student_data["student"].get("Name", "Student"),
                "gpa": student_data["student"].get("GPA"),
                "year": student_data["student"].get("Year"),
                "skills": student_data["student"].get("Skills", []),
                "preferred_sectors": student_data["student"].get(
                    "Preferred_Sectors", []
                ),
                "work_mode_preference": student_data["student"].get(
                    "Work_Mode_Preference"
                ),
            },
            "total_eligible": len(eligible_internships),
            "total_internships": len(internships_df),
            "recommendations": recommendations,
            "all_eligible": all_eligible,
        }

    except Exception:
        return {
            "success": False,
            "message": "Error generating recommendations",
            "recommendations": [],
            "all_eligible": [],
        }


def get_unique_skills(data_file: str = None) -> List[str]:
    try:
        df = load_internship_data(data_file)

        all_skills = set()

        for skills_str in df["RequiredSkills"].dropna():
            skills = [skill.strip() for skill in skills_str.split(",")]
            all_skills.update(skills)

        unique_skills = sorted([skill for skill in all_skills if skill])

        return unique_skills

    except Exception:
        return []


def ml_api_response(student_json: Dict, top_n: int = 3) -> Dict:
    try:
        result = generate_recommendations(student_json, top_n)

        api_response = {
            "api_version": "1.0",
            "timestamp": pd.Timestamp.now().isoformat(),
            "status": "success" if result["success"] else "error",
            "data": result,
        }

        return api_response

    except Exception:
        return {
            "api_version": "1.0",
            "timestamp": pd.Timestamp.now().isoformat(),
            "status": "error",
            "data": {"success": False, "message": "API error", "recommendations": [], "all_eligible": []},
        }


def get_skills_api() -> Dict:
    try:
        skills = get_unique_skills()

        return {
            "api_version": "1.0",
            "timestamp": pd.Timestamp.now().isoformat(),
            "status": "success",
            "data": {"total_skills": len(skills), "skills": skills},
        }

    except Exception:
        return {
            "api_version": "1.0",
            "timestamp": pd.Timestamp.now().isoformat(),
            "status": "error",
            "data": {"message": "Error fetching skills", "skills": []},
        }


def validate_student_input(student_json: Dict) -> Dict:
    try:
        is_valid = validate_student_data(student_json)

        return {
            "api_version": "1.0",
            "timestamp": pd.Timestamp.now().isoformat(),
            "status": "success",
            "data": {
                "is_valid": is_valid,
                "message": (
                    "Valid student data" if is_valid else "Invalid student data format"
                ),
            },
        }

    except Exception:
        return {
            "api_version": "1.0",
            "timestamp": pd.Timestamp.now().isoformat(),
            "status": "error",
            "data": {"is_valid": False, "message": "Validation error"},
        }
