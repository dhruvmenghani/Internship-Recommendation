"""
Database migration script to add resume storage fields to existing User table.
Run this script to update your existing database with the new fields.
"""

import sqlite3
import os
from datetime import datetime

def get_database_path():
    """Get the path to the users database."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Try different possible locations
    possible_paths = [
        os.path.join(current_dir, "users.db"),
        os.path.join(current_dir, "..", "users.db"),
        os.path.join(current_dir, "..", "..", "users.db"),
        os.path.join(current_dir, "..", "..", "..", "users.db"),
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            return path
    
    # If not found, use the current directory
    return os.path.join(current_dir, "users.db")

def migrate_database():
    """Add new columns to the users table."""
    db_path = get_database_path()
    print(f"Migrating database at: {db_path}")
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Get current table schema
        cursor.execute("PRAGMA table_info(users)")
        columns = [row[1] for row in cursor.fetchall()]
        print(f"Current columns: {columns}")
        
        # Add new columns if they don't exist
        new_columns = [
            ("resume_filename", "TEXT"),
            ("resume_path", "TEXT"),
            ("extracted_skills", "TEXT"),
            ("extracted_gpa", "REAL"),
            ("extracted_academic_year", "TEXT"),
            ("name", "TEXT"),
            ("state", "TEXT"),
            ("preferred_sectors", "TEXT"),
            ("work_mode_preference", "TEXT"),
            ("stipend_expectation", "REAL"),
            ("support_language", "TEXT"),
            ("resume_upload_date", "DATETIME"),
            ("profile_updated_date", "DATETIME")
        ]
        
        for column_name, column_type in new_columns:
            if column_name not in columns:
                try:
                    cursor.execute(f"ALTER TABLE users ADD COLUMN {column_name} {column_type}")
                    print(f"Added column: {column_name}")
                except sqlite3.OperationalError as e:
                    print(f"Column {column_name} might already exist: {e}")
        
        # Commit changes
        conn.commit()
        print("Database migration completed successfully!")
        
        # Verify the schema
        cursor.execute("PRAGMA table_info(users)")
        new_columns = [row[1] for row in cursor.fetchall()]
        print(f"Updated columns: {new_columns}")
        
    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_database()