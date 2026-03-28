from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
import pytesseract
import uuid
import os

app = FastAPI()

# Enable CORS (so frontend can call backend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/image-to-text/")
async def image_to_text(file: UploadFile = File(...)):
    try:
        # Save uploaded image temporarily
        file_ext = file.filename.split(".")[-1]
        temp_filename = f"{uuid.uuid4()}.{file_ext}"
        file_path = os.path.join(UPLOAD_DIR, temp_filename)

        with open(file_path, "wb") as buffer:
            buffer.write(await file.read())

        # Open image using PIL
        image = Image.open(file_path)

        # Extract text with Tesseract
        text = pytesseract.image_to_string(image)

        # Clean up file
        os.remove(file_path)

        return {"text": text.strip()}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
