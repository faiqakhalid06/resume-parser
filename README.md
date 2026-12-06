# Resume Parser & Candidate Ranking

A web application that reads uploaded CVs, extracts the key details, and ranks candidates against a job's requirements. Recruiters review and correct the extracted details, shortlist candidates, and export the ranking as a PDF.

## Features
- Login with two roles: admin (also manages recruiters) and recruiter
- Create jobs with required skills, minimum experience, minimum education and score weights
- Upload PDF and Word (.docx) CVs, up to 20 at a time
- AI extraction of name, education, experience, skills and certificates
- Transparent score: matched skills, experience, education and an AI judgment of overall fit, each with a reason
- Fair review mode that hides names and emails; the AI judges fit on an anonymised CV
- Review and correct step, shortlist, delete, PDF export

## Run it (Windows)
1. Create the virtual environment and install the packages (once):
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install fastapi uvicorn sqlalchemy pypdf python-docx python-multipart openai reportlab
   ```
2. Copy `.env.example` to `.env` and put your Groq API key in it.
3. Double-click `start.bat`. The app opens at http://127.0.0.1:8000/app/
4. First login: `admin` / `admin123`. Change the password in the Account tab.

## Folders
- `backend/` the server (FastAPI) and the database code
- `frontend/` the web page
- `sample_cvs/` made-up CVs for testing

## Settings (environment variables or `.env`)
| Name | Purpose |
|------|---------|
| GROQ_API_KEY | Key for the AI service |
| LLM_MODEL | Model name (default openai/gpt-oss-120b) |
| LLM_BASE_URL | Another OpenAI-compatible service, if wanted |
| DATABASE_URL | PostgreSQL link; a local SQLite file is used if not set |
| SECRET_KEY, ADMIN_USERNAME, ADMIN_PASSWORD | Required when DATABASE_URL is set |
| HIDE_DOCS | Set to 1 to hide the /docs page |

## Limits
- Only text-based PDF and .docx CVs; scanned CVs need OCR, which is not included
- The AI can make mistakes, so a person must review every result
- Free AI services have rate limits; the app waits and retries
