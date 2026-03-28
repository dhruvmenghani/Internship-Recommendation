import pandas as pd
from typing import Dict, List, Set
import os
import re


def load_skill_learning_data(file_path: str = None) -> pd.DataFrame:
    """Load the skill learning resources dataset"""
    try:
        if file_path is None:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            file_path = os.path.join(current_dir, "skill_learning_resources.csv")
        # First attempt: use pandas (fast and handles most CSVs)
        try:
            df = pd.read_csv(file_path, encoding='utf-8')
            return df
        except Exception as e:
            # Fallback: use the standard csv module to handle malformed rows
            try:
                import csv as _csv
                rows = []
                with open(file_path, newline='', encoding='utf-8', errors='replace') as f:
                    reader = _csv.DictReader(f)
                    for r in reader:
                        rows.append(r)
                if rows:
                    return pd.DataFrame(rows)
                # if fallback produced nothing, re-raise original error
                raise
            except Exception:
                # re-raise to outer handler
                raise
    except Exception as e:
        # Keep the print for diagnostics during development / server logs
        print(f"Error loading skill learning data: {e}")
        return pd.DataFrame()


def normalize_skill_name(skill: str) -> str:
    """Normalize skill names for better matching"""
    if not skill:
        return ""
    
    # Convert to lowercase and remove special characters
    normalized = re.sub(r'[^a-zA-Z0-9\s]', '', skill.lower().strip())
    
    # Handle common variations
    skill_mappings = {
        'c++': 'cpp',
        'c#': 'csharp',
        'node.js': 'nodejs',
        'node': 'nodejs',
        'react.js': 'react',
        'vue.js': 'vue',
        'angular.js': 'angular',
        'scikit-learn': 'scikit_learn',
        'scikit learn': 'scikit_learn',
        'machine learning': 'machine_learning',
        'artificial intelligence': 'machine_learning',
        'ai': 'machine_learning',
        'ml': 'machine_learning',
        'deep learning': 'machine_learning',
        'data science': 'data_analysis',
        'data analytics': 'data_analysis',
        'ui design': 'ui_design',
        'ux design': 'ux_design',
        'user interface': 'ui_design',
        'user experience': 'ux_design',
        'rest api': 'rest_api',
        'restful api': 'rest_api',
        'apis': 'rest_api',
        'version control': 'git',
        'github': 'git',
        'gitlab': 'git',
        'aws cloud': 'aws',
        'amazon web services': 'aws',
        'google cloud': 'gcp',
        'microsoft azure': 'azure',
        'docker containers': 'docker',
        'containerization': 'docker',
        'cyber security': 'cybersecurity',
        'information security': 'cybersecurity',
        'web scraping': 'python',
        'automation testing': 'selenium',
        'test automation': 'selenium',
        'responsive design': 'css',
        'frontend': 'html',
        'backend': 'nodejs',
        'full stack': 'javascript',
        'database': 'sql',
        'rdbms': 'sql',
        'nosql': 'mongodb',
        'business intelligence': 'powerbi',
        'data visualization': 'tableau',
        'spreadsheet': 'excel',
        'project management': 'agile'
    }
    
    # Check for exact matches first
    if normalized in skill_mappings:
        return skill_mappings[normalized]
    
    # Check for partial matches
    for key, value in skill_mappings.items():
        if key in normalized or normalized in key:
            return value
    
    # Replace spaces with underscores for consistency
    normalized = normalized.replace(' ', '_')
    
    return normalized


def find_missing_skills(user_skills: List[str], required_skills: List[str]) -> List[str]:
    """
    Find skills that are required but missing from user's skill set
    
    Args:
        user_skills: List of skills the user has
        required_skills: List of skills required for the internship
        
    Returns:
        List of missing skills
    """
    if not user_skills or not required_skills:
        return required_skills if required_skills else []
    
    # Normalize all skills
    normalized_user_skills = set()
    for skill in user_skills:
        normalized = normalize_skill_name(skill)
        if normalized:
            normalized_user_skills.add(normalized)
    
    normalized_required_skills = []
    for skill in required_skills:
        normalized = normalize_skill_name(skill)
        if normalized:
            normalized_required_skills.append(normalized)
    
    # Find missing skills
    missing_skills = []
    for required_skill in normalized_required_skills:
        if required_skill not in normalized_user_skills:
            missing_skills.append(required_skill)
    
    return missing_skills


def get_skill_learning_resources(skill: str, learning_data: pd.DataFrame = None) -> Dict:
    """
    Get learning resources for a specific skill
    
    Args:
        skill: The skill to get resources for
        learning_data: DataFrame with learning resources (optional)
        
    Returns:
        Dictionary containing learning resources for the skill
    """
    if learning_data is None:
        learning_data = load_skill_learning_data()
    
    if learning_data.empty:
        return {
            "skill": skill,
            "found": False,
            "message": "Learning resources database not available"
        }
    
    # Normalize the skill name
    normalized_skill = normalize_skill_name(skill)
    
    # Try to find exact match first
    skill_row = learning_data[learning_data['skill'].str.lower() == normalized_skill]
    
    # If no exact match, try partial matching
    if skill_row.empty:
        skill_row = learning_data[learning_data['skill'].str.lower().str.contains(normalized_skill, na=False)]
    
    # If still no match, try reverse matching (skill contains the search term)
    if skill_row.empty:
        mask = learning_data['skill'].str.lower().apply(lambda x: normalized_skill in x if pd.notna(x) else False)
        skill_row = learning_data[mask]
    
    if skill_row.empty:
        return {
            "skill": skill,
            "found": False,
            "message": f"No learning resources found for '{skill}'. Try searching for related skills."
        }
    
    # Get the first matching row
    row = skill_row.iloc[0]
    
    # Parse comma-separated values into lists
    def parse_list_field(field_value):
        if pd.isna(field_value) or field_value == "":
            return []
        return [item.strip() for item in str(field_value).split(',') if item.strip()]
    
    resources = {
        "skill": row['skill'],
        "found": True,
        "category": row['category'],
        "difficulty": row['difficulty'],
        "estimated_time_weeks": None,
        "prerequisites": parse_list_field(row['prerequisites']),
        "description": row['description'] if pd.notna(row['description']) else "",
        "learning_resources": {
            "web_sources": parse_list_field(row['web_sources']),
            "books": parse_list_field(row['books']),
            "online_courses": parse_list_field(row['online_courses']),
            "youtube_channels": parse_list_field(row['youtube_channels']),
            "practice_platforms": parse_list_field(row['practice_platforms'])
        }
    }
    
    # Try to parse estimated_time_weeks as int, handle errors gracefully
    try:
        if pd.notna(row['estimated_time_weeks']):
            resources["estimated_time_weeks"] = int(row['estimated_time_weeks'])
    except (ValueError, TypeError):
        # If parsing fails, leave as None
        pass
    
    return resources


def analyze_skill_gaps_for_internships(user_skills: List[str], internships: List[Dict]) -> Dict:
    """
    Analyze skill gaps for a list of internships and provide learning recommendations
    
    Args:
        user_skills: List of skills the user has
        internships: List of internship dictionaries with required_skills
        
    Returns:
        Dictionary containing skill gap analysis and learning recommendations
    """
    learning_data = load_skill_learning_data()
    all_missing_skills = set()
    internship_skill_gaps = []
    
    for internship in internships:
        # Parse required skills from the internship
        required_skills_str = internship.get('required_skills', '')
        if required_skills_str:
            required_skills = [skill.strip() for skill in required_skills_str.split(',')]
        else:
            required_skills = []
        
        # Find missing skills for this internship
        missing_skills = find_missing_skills(user_skills, required_skills)
        all_missing_skills.update(missing_skills)
        
        internship_skill_gaps.append({
            "internship_id": internship.get('internship_id'),
            "title": internship.get('title'),
            "required_skills": required_skills,
            "missing_skills": missing_skills,
            "skills_match_percentage": ((len(required_skills) - len(missing_skills)) / len(required_skills) * 100) if required_skills else 100
        })
    
    # Get learning resources for all missing skills
    missing_skills_resources = {}
    for skill in all_missing_skills:
        resources = get_skill_learning_resources(skill, learning_data)
        missing_skills_resources[skill] = resources
    
    # Prioritize skills by frequency (how many internships require them)
    skill_frequency = {}
    for gap in internship_skill_gaps:
        for skill in gap['missing_skills']:
            skill_frequency[skill] = skill_frequency.get(skill, 0) + 1
    
    # Sort skills by priority (frequency + difficulty consideration)
    prioritized_skills = sorted(
        skill_frequency.items(),
        key=lambda x: (x[1], -get_skill_difficulty_score(x[0], missing_skills_resources)),
        reverse=True
    )
    
    return {
        "user_skills": user_skills,
        "total_internships_analyzed": len(internships),
        "total_missing_skills": len(all_missing_skills),
        "missing_skills_summary": list(all_missing_skills),
        "prioritized_skills": [skill for skill, freq in prioritized_skills],
        "skill_frequency": skill_frequency,
        "internship_skill_gaps": internship_skill_gaps,
        "learning_recommendations": missing_skills_resources
    }


def get_skill_difficulty_score(skill: str, resources_dict: Dict) -> int:
    """Get difficulty score for a skill (for prioritization)"""
    if skill not in resources_dict or not resources_dict[skill]['found']:
        return 2  # Default medium difficulty
    
    difficulty = resources_dict[skill].get('difficulty', 'Beginner')
    difficulty_scores = {
        'Beginner': 1,
        'Intermediate': 2,
        'Advanced': 3
    }
    return difficulty_scores.get(difficulty, 2)


def get_learning_recommendations_for_skills(skills: List[str]) -> Dict:
    """
    Get learning recommendations for a list of specific skills
    
    Args:
        skills: List of skill names to get recommendations for
        
    Returns:
        Dictionary containing learning recommendations for each skill
    """
    learning_data = load_skill_learning_data()
    recommendations = {}
    
    for skill in skills:
        resources = get_skill_learning_resources(skill, learning_data)
        recommendations[skill] = resources
    
    # Add summary information
    found_skills = [skill for skill, data in recommendations.items() if data['found']]
    not_found_skills = [skill for skill, data in recommendations.items() if not data['found']]
    
    return {
        "requested_skills": skills,
        "found_skills": found_skills,
        "not_found_skills": not_found_skills,
        "total_skills": len(skills),
        "success_rate": len(found_skills) / len(skills) * 100 if skills else 0,
        "learning_recommendations": recommendations
    }