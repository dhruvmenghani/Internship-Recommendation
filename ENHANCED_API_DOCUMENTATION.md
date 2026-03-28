# Enhanced API Documentation

## Overview
The profile router has been enhanced with query parameters for better customization and flexibility. The code has also been cleaned up to reduce duplication and improve maintainability.

## Enhanced Endpoints

### 1. POST `/quiz/`
**Purpose**: Generate customizable MCQ quizzes for specific skills

**Request Body**:
```json
{
  "skills": ["python", "javascript", "sql"]
}
```

**Query Parameters**:
- `count` (int, default: 10): Number of MCQs to generate (1-50)
- `difficulty` (str, default: "mixed"): Difficulty level - "easy", "medium", "hard", or "mixed"
- `include_all_skills` (bool, default: true): Whether to ensure questions from all provided skills

**Example Request**:
```
POST /quiz/?count=15&difficulty=medium&include_all_skills=true
```

**Response**:
```json
{
  "status": "success",
  "mcqs": [...],
  "metadata": {
    "requested_count": 15,
    "actual_count": 15,
    "difficulty": "medium",
    "skills_covered": ["python", "javascript", "sql"],
    "include_all_skills": true
  }
}
```

### 2. POST `/skill-questions/`
**Purpose**: Get skill-specific questions with filtering options

**Request Body**:
```json
{
  "skills": ["react", "nodejs", "mongodb"]
}
```

**Query Parameters**:
- `count` (int, default: 10): Number of questions to return (1-100)
- `difficulty` (str, default: "all"): Filter by difficulty - "easy/beginner", "medium/intermediate", "hard/advanced", or "all"
- `question_type` (str, default: "all"): Filter by type - "technical", "behavioral", "scenario", "coding", "short_answer", "mcq", or "all"
- `prioritize_user_skills` (bool, default: true): Whether to prioritize questions from provided skills

**Note**: The CSV data uses "beginner", "intermediate", "advanced" for difficulty and "coding", "short_answer", "mcq" for question types. The API accepts both formats.

**Example Request**:
```
POST /skill-questions/?count=20&difficulty=medium&question_type=technical&prioritize_user_skills=true
```

**Response**:
```json
{
  "status": "success",
  "skill_questions": [...],
  "metadata": {
    "requested_count": 20,
    "actual_count": 18,
    "filters_applied": {
      "difficulty": "medium",
      "question_type": "technical",
      "prioritize_user_skills": true
    },
    "statistics": {
      "difficulty_distribution": {"medium": 18},
      "type_distribution": {"technical": 18},
      "total_available": 45
    },
    "user_skills": ["react", "nodejs", "mongodb"]
  }
}
```

### 3. GET `/interview-questions/`
**Purpose**: Get interview questions with filtering and customization

**Query Parameters**:
- `count` (int, optional): Number of questions to return (1-100)
- `category` (str, default: "all"): Filter by category - "general", "behavioral", "technical", or "all"
- `shuffle` (bool, default: false): Whether to randomize question order
- `include_answers` (bool, default: true): Whether to include suggested answers

**Example Request**:
```
GET /interview-questions/
```

**Response**:
none
```

### 4. POST `/upload-data/` (Enhanced)
**Purpose**: Upload resume and get recommendations with optional components

**New Query Parameters**:
- `include_quiz` (bool, default: true): Include MCQ quiz in response
- `include_skill_questions` (bool, default: true): Include skill-specific questions
- `include_interview_questions` (bool, default: true): Include interview questions

**Example Request**:
```
POST /upload-data/?include_quiz=true&include_skill_questions=false&include_interview_questions=true
```

