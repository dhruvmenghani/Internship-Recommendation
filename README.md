# ResumeInternship

A small project containing a FastAPI app and some ML utilities for parsing and recommending internships based on resume data.

## Project summary

- FastAPI app for serving endpoints (located in `api/`)
- ML helpers and prediction code in `ML/` (image parsing and recommendation)
- Requirements and instructions are at the repo root

## Folder structure

```
ResumeInternship/
├─ README.md
├─ requirements.txt
├─ api/
│  ├─ __init__.py
│  └─ main.py
├─ ML/
│  ├─ image/
│  │  ├─ parsing.py
│  │  └─ ...
│  └─ prediction/
│     └─ recommendation.py
```

Files of interest:
- `api/main.py` — FastAPI application entrypoint
- `requirements.txt` — Python dependencies

## Setup virtual environment (Windows PowerShell)

1. Create a virtual environment (only if not already created):

```powershell
python -m venv .venv
```

2. Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

Notes:
- If PowerShell prevents running the activation script because of execution policy, run PowerShell as Administrator and run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## Run the FastAPI app

Using uvicorn:

```powershell
# From the repo root
.\venv\Scripts\python.exe -m uvicorn api.main:app --reload
```
