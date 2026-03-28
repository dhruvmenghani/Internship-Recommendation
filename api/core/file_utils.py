import os
import uuid
from pathlib import Path
from typing import Optional


def get_resume_storage_dir() -> str:
    """Get the base directory for storing resume files."""
    # Create resumes directory in the project root
    current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    resume_dir = os.path.join(current_dir, "stored_resumes")
    
    # Create the directory if it doesn't exist
    os.makedirs(resume_dir, exist_ok=True)
    
    return resume_dir


def get_user_resume_dir(username: str) -> str:
    """Get the directory for a specific user's resumes."""
    base_dir = get_resume_storage_dir()
    user_dir = os.path.join(base_dir, username)
    
    # Create user directory if it doesn't exist
    os.makedirs(user_dir, exist_ok=True)
    
    return user_dir


def generate_resume_filename(original_filename: str, username: str) -> str:
    """Generate a unique filename for storing the resume."""
    # Extract file extension
    file_ext = Path(original_filename).suffix.lower()
    if not file_ext:
        file_ext = '.jpg'  # Default extension for images
    
    # Generate unique filename with timestamp and UUID
    unique_id = str(uuid.uuid4())[:8]
    filename = f"resume_{username}_{unique_id}{file_ext}"
    
    return filename


def save_resume_file(file_content: bytes, username: str, original_filename: str) -> tuple[str, str]:
    """
    Save resume file to user's directory.
    
    Returns:
        tuple: (filename, full_path)
    """
    user_dir = get_user_resume_dir(username)
    filename = generate_resume_filename(original_filename, username)
    full_path = os.path.join(user_dir, filename)
    
    # Write file content
    with open(full_path, 'wb') as f:
        f.write(file_content)
    
    return filename, full_path


def delete_resume_file(file_path: str) -> bool:
    """
    Delete a resume file from storage.
    
    Returns:
        bool: True if successfully deleted, False otherwise
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
    except OSError:
        pass
    
    return False


def get_resume_file_path(username: str, filename: str) -> Optional[str]:
    """Get the full path to a user's resume file."""
    user_dir = get_user_resume_dir(username)
    full_path = os.path.join(user_dir, filename)
    
    if os.path.exists(full_path):
        return full_path
    
    return None


def cleanup_old_resume_files(username: str, keep_current: str) -> None:
    """
    Clean up old resume files for a user, keeping only the current one.
    
    Args:
        username: The username
        keep_current: The current resume filename to keep
    """
    try:
        user_dir = get_user_resume_dir(username)
        
        for filename in os.listdir(user_dir):
            if filename != keep_current and filename.startswith(f"resume_{username}_"):
                file_path = os.path.join(user_dir, filename)
                try:
                    os.remove(file_path)
                except OSError:
                    continue
    except OSError:
        pass