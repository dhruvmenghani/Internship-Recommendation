"""
Test script demonstrating how to authenticate and upload data to the Resume API
"""
import requests
import json
from pathlib import Path

# API base URL
BASE_URL = "http://127.0.0.1:8000"

def register_user(username: str, password: str):
    """Register a new user"""
    url = f"{BASE_URL}/register"
    data = {
        "username": username,
        "password": password
    }
    
    response = requests.post(url, json=data)
    print(f"Registration Status: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ User registered successfully!")
        return response.json()
    else:
        print(f"❌ Registration failed: {response.text}")
        return None

def login_user(username: str, password: str):
    """Login and get access token"""
    url = f"{BASE_URL}/token"
    data = {
        "username": username,
        "password": password
    }
    
    response = requests.post(url, data=data)  # Note: using data= not json= for form data
    print(f"Login Status: {response.status_code}")
    
    if response.status_code == 200:
        token_data = response.json()
        print("✅ Login successful!")
        return token_data.get("access_token")
    else:
        print(f"❌ Login failed: {response.text}")
        return None

def upload_resume_with_auth(token: str, image_path: str):
    """Upload resume data with authentication token"""
    url = f"{BASE_URL}/upload-data/"
    
    # Headers with authentication
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    # Sample form data
    form_data = {
        "name": "John Doe",
        "state": "California",
        "preferred_sectors": "Technology,Software,AI",
        "work_mode_preference": "Remote",
        "stipend_expectation": 15000,
        "support_language": "English"
    }
    
    # File upload
    files = {}
    if Path(image_path).exists():
        files["image"] = open(image_path, "rb")
    else:
        print(f"❌ Image file not found: {image_path}")
        return None
    
    try:
        response = requests.post(url, headers=headers, data=form_data, files=files)
        print(f"Upload Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Resume uploaded successfully!")
            return response.json()
        else:
            print(f"❌ Upload failed: {response.text}")
            return None
    
    finally:
        # Close file if it was opened
        if "image" in files:
            files["image"].close()

def test_full_flow():
    """Test the complete authentication and upload flow"""
    print("🚀 Testing Resume API Authentication & Upload Flow\n")
    
    # Test credentials
    username = "testuser123"
    password = "testpass123"
    
    print("1️⃣ Attempting to register user...")
    register_result = register_user(username, password)
    
    print("\n2️⃣ Attempting to login...")
    token = login_user(username, password)
    
    if not token:
        print("❌ Cannot proceed without authentication token")
        return
    
    print(f"🔑 Access Token: {token[:50]}...")
    
    print("\n3️⃣ Attempting to upload resume...")
    # You'll need to provide a path to an actual image file
    image_path = "sample_resume.jpg"  # Update this path
    
    if not Path(image_path).exists():
        print(f"⚠️  Please provide a valid image path. Current path: {image_path}")
        print("💡 You can create a test image or use an existing resume image")
        return
    
    upload_result = upload_resume_with_auth(token, image_path)
    
    if upload_result:
        print("✅ Full flow completed successfully!")
        print("\n📄 Response summary:")
        if "recommendations" in upload_result:
            print(f"   - Found {len(upload_result['recommendations'])} recommendations")
        if "user_data" in upload_result:
            print(f"   - User data stored for: {upload_result['user_data'].get('name', 'Unknown')}")
    else:
        print("❌ Upload failed")

if __name__ == "__main__":
    test_full_flow()
    
    print("\n" + "="*60)
    print("📝 QUICK REFERENCE:")
    print("="*60)
    print("1. Register: POST /register with {'username': 'user', 'password': 'pass'}")
    print("2. Login: POST /token with form data: username=user&password=pass")
    print("3. Upload: POST /upload-data/ with 'Authorization: Bearer <token>' header")
    print("\n💡 Make sure to include the Bearer token in your upload requests!")