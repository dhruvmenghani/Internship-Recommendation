# Resume Storage Feature

This document explains the new resume storage functionality that allows users to store their resumes and profile data for future use without re-uploading.

## Overview

The new feature provides:
- **Resume Storage**: Uploaded resumes are stored securely for logged-in users
- **Profile Management**: User profile data is saved and can be updated
- **Quick Recommendations**: Get internship recommendations using stored data without re-upload
- **Resume Management**: Update or delete stored resumes

## Authentication Required

All new endpoints require user authentication via JWT tokens. Users must:
1. Register an account using `/register`
2. Login using `/token` to get an access token
3. Include the token in the Authorization header: `Bearer <token>`

## New API Endpoints

### 1. Get User Profile
```
GET /profile/me
```
Returns the user's complete profile including resume data and upload status.

**Response:**
```json
{
  "username": "john_doe",
  "profile": {
    "name": "John Doe",
    "state": "California",
    "preferred_sectors": ["Technology", "Finance"],
    "work_mode_preference": "Remote",
    "stipend_expectation": 15000,
    "support_language": "English"
  },
  "resume_data": {
    "skills": ["Python", "Machine Learning", "Data Analysis"],
    "gpa": 8.5,
    "academic_year": "2023-2027"
  },
  "has_resume": true,
  "resume_upload_date": "2025-09-17T10:30:00"
}
```

### 2. Get Recommendations from Stored Data
```
GET /profile/recommendations?include_quiz=false&include_skill_questions=false&include_interview_questions=false&page=1
```
Get internship recommendations using previously uploaded resume and profile data.

**Requirements:**
- User must have uploaded a resume previously
- Profile must be complete (name, state, preferred_sectors)

**Parameters:**
- `include_quiz`: Include MCQ questions (default: false)
- `include_skill_questions`: Include skill-specific questions (default: false)
- `include_interview_questions`: Include interview questions (default: false)
- `page`: Page number for pagination (default: 1)

### 3. Upload Resume with Storage (Updated)
```
POST /upload-data/
```
**Now requires authentication!** The existing upload endpoint now:
- Requires user to be logged in
- Stores the resume file and extracted data
- Saves profile information for future use
- Returns recommendations as before

**New response fields:**
```json
{
  "status": "success",
  "data": {
    "recommendations": [...],
    "eligible": [...],
    "pagination": {...},
    "user_data_stored": true,
    "resume_filename": "resume_john_doe_a1b2c3d4.jpg"
  }
}
```

### 4. Update Resume
```
PUT /profile/update-resume
```
Upload a new resume to replace the existing one. This will:
- Replace the old resume file
- Re-extract skills, GPA, and academic year
- Keep existing profile data intact

**Form Parameters:**
- `image`: New resume image file (required)

### 5. Update Profile
```
PUT /profile/update
```
Update profile information without changing resume data.

**Request Body:**
```json
{
  "name": "John Doe",
  "state": "California",
  "preferred_sectors": ["Technology", "Finance"],
  "work_mode_preference": "Remote",
  "stipend_expectation": 15000,
  "support_language": "English"
}
```

### 6. Delete Resume
```
DELETE /profile/delete-resume
```
Delete the stored resume and extracted data. User will need to upload a new resume for future recommendations.

## File Storage

Resumes are stored in a secure directory structure:
```
stored_resumes/
├── username1/
│   └── resume_username1_abc123.jpg
├── username2/
│   └── resume_username2_def456.jpg
└── ...
```

- Each user has their own directory
- Files are named with unique identifiers
- Old resume files are automatically cleaned up when new ones are uploaded

## Database Schema

New fields added to the `users` table:
- `resume_filename`: Name of the stored resume file
- `resume_path`: Full path to the resume file
- `extracted_skills`: JSON string of extracted skills
- `extracted_gpa`: Extracted GPA value
- `extracted_academic_year`: Extracted academic year
- `name`: User's name
- `state`: User's state/location
- `preferred_sectors`: JSON string of preferred sectors
- `work_mode_preference`: Work mode preference
- `stipend_expectation`: Expected stipend amount
- `support_language`: Support language preference
- `resume_upload_date`: When resume was uploaded
- `profile_updated_date`: When profile was last updated

## Usage Flow

### For New Users:
1. Register and login to get access token
2. Upload resume using `/upload-data/` (stores data and returns recommendations)
3. Use `/profile/recommendations` for future recommendations without re-upload

### For Existing Users:
1. Login to get access token
2. Check profile status with `/profile/me`
3. If no resume stored, upload using `/upload-data/`
4. If resume exists, get recommendations with `/profile/recommendations`
5. Update profile or resume as needed

## Migration

If you have an existing database, run the migration script:
```bash
python migrate_database.py
```

This will add the new columns to your existing `users` table without losing data.

## Benefits

1. **User Convenience**: No need to re-upload resumes for each recommendation request
2. **Performance**: Faster responses when using stored data
3. **Profile Management**: Users can maintain and update their profiles
4. **Data Persistence**: Resume data is preserved across sessions
5. **Security**: Resume files are stored securely with user-specific directories
6. **Flexibility**: Users can update resumes or profiles independently

## Backward Compatibility

- The original `/upload-data/` endpoint still works but now requires authentication
- All existing functionality is preserved
- New fields are optional and won't break existing integrations

## Error Handling

Common error scenarios:
- **401 Unauthorized**: User not logged in or invalid token
- **404 Not Found**: No resume stored when trying to get recommendations from stored data
- **400 Bad Request**: Invalid resume image or incomplete profile data

## Security Considerations

- All endpoints require valid JWT authentication
- Resume files are stored in user-specific directories
- Old resume files are automatically cleaned up
- File paths are validated to prevent directory traversal attacks