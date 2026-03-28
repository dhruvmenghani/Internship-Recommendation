# PowerShell/Curl Examples for Resume API Authentication

# Step 1: Register a new user
echo "=== STEP 1: REGISTER USER ==="
curl -X POST "http://127.0.0.1:8000/register" `
  -H "Content-Type: application/json" `
  -d '{"username": "testuser", "password": "testpass123"}'

echo "`n"

# Step 2: Login to get access token
echo "=== STEP 2: LOGIN TO GET TOKEN ==="
$loginResponse = curl -X POST "http://127.0.0.1:8000/token" `
  -H "Content-Type: application/x-www-form-urlencoded" `
  -d "username=testuser&password=testpass123"

echo $loginResponse

# Extract token (you'll need to do this manually or parse JSON)
# Example token: eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...
$token = "YOUR_TOKEN_HERE"

echo "`n"

# Step 3: Upload resume with authentication
echo "=== STEP 3: UPLOAD RESUME WITH TOKEN ==="
echo "Replace YOUR_TOKEN_HERE with the actual token from step 2"
echo "Replace path/to/your/resume.jpg with your actual image path"

curl -X POST "http://127.0.0.1:8000/upload-data/" `
  -H "Authorization: Bearer $token" `
  -F "image=@path/to/your/resume.jpg" `
  -F "name=John Doe" `
  -F "state=California" `
  -F "preferred_sectors=Technology,Software" `
  -F "work_mode_preference=Remote" `
  -F "stipend_expectation=15000" `
  -F "support_language=English"

echo "`n"
echo "=== NOTES ==="
echo "1. Make sure your server is running on http://127.0.0.1:8000"
echo "2. Replace YOUR_TOKEN_HERE with the actual access_token from the login response"
echo "3. Replace the image path with your actual resume image file"
echo "4. The token is included in the Authorization header as 'Bearer <token>'"