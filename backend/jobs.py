from typing import List, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from analyze import analyze_candidate
from auth import get_current_user
from cv_reader import read_cv_text
from database import get_db
from models import Candidate, Job, User
from report import build_pdf
from scoring import build_ranking

router = APIRouter()

MAX_FILES = 20
MAX_BYTES = 5 * 1024 * 1024  # 5 MB per CV
MIN_TEXT = 50                # fewer characters than this means "no readable text"
EDUCATION = Literal["High school", "Diploma", "Bachelor", "Master", "PhD"]


class WeightsIn(BaseModel):
    skills: float = Field(50, ge=0, le=100)
    exp: float = Field(20, ge=0, le=100)
    edu: float = Field(15, ge=0, le=100)
    fit: float = Field(15, ge=0, le=100)


class JobIn(BaseModel):
    title: str = Field(min_length=1)
    required_skills: List[str] = []
    min_years: float = Field(0, ge=0, le=60)
    min_education: EDUCATION = "Bachelor"
    weights: WeightsIn = WeightsIn()


class CandidateEdit(BaseModel):
    name: str = ""
    email: str = ""
    education: Literal["", "High school", "Diploma", "Bachelor", "Master", "PhD"] = ""
    field: str = ""
    years: float = Field(0, ge=0, le=60)
    skills: List[str] = []
    certs: List[str] = []


class ShortlistIn(BaseModel):
    shortlisted: bool


def clean_list(items, limit=40):
    seen, out = set(), []
    for s in items:
        s = s.strip()[:80]
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out[:limit]


def job_out(job, count):
    return {"id": job.id, "title": job.title, "required_skills": job.required_skills,
            "min_years": job.min_years, "min_education": job.min_education,
            "weights": job.weights, "candidate_count": count}


def get_job_or_404(db, job_id):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


def get_candidate_or_404(db, cid):
    c = db.get(Candidate, cid)
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return c


def count_for(db, job_id):
    return db.query(Candidate).filter(Candidate.job_id == job_id).count()


# ---------- jobs ----------
@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [job_out(j, count_for(db, j.id)) for j in db.query(Job).order_by(Job.id.desc()).all()]


@router.post("/jobs")
def create_job(body: JobIn, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    job = Job(title=body.title.strip(), required_skills=clean_list(body.required_skills),
              min_years=body.min_years, min_education=body.min_education,
              weights=body.weights.model_dump())
    db.add(job)
    db.commit()
    return job_out(job, 0)


@router.get("/jobs/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return job_out(get_job_or_404(db, job_id), count_for(db, job_id))


@router.put("/jobs/{job_id}")
def update_job(job_id: int, body: JobIn, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    job = get_job_or_404(db, job_id)
    job.title = body.title.strip()
    job.required_skills = clean_list(body.required_skills)
    job.min_years = body.min_years
    job.min_education = body.min_education
    job.weights = body.weights.model_dump()
    db.commit()
    return job_out(job, count_for(db, job_id))


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    job = get_job_or_404(db, job_id)
    db.query(Candidate).filter(Candidate.job_id == job_id).delete()
    db.delete(job)
    db.commit()
    return {"deleted": job_id}


# ---------- CV upload ----------
@router.post("/jobs/{job_id}/cvs")
async def upload_cvs(job_id: int, files: List[UploadFile] = File(...),
                     db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    get_job_or_404(db, job_id)
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Upload at most {MAX_FILES} CVs at a time")
    results = []
    for f in files:
        filename = f.filename or "unnamed"
        data = await f.read()
        if len(data) > MAX_BYTES:
            results.append({"filename": filename, "ok": False, "error": "File is larger than 5 MB"})
            continue
        try:
            text = read_cv_text(filename, data)
        except ValueError as e:
            results.append({"filename": filename, "ok": False, "error": str(e)})
            continue
        if len(text) < MIN_TEXT:
            results.append({"filename": filename, "ok": False,
                            "error": "No readable text found. Scanned CVs are not supported yet"})
            continue
        c = Candidate(job_id=job_id, filename=filename, raw_text=text, status="pending")
        db.add(c)
        db.flush()
        results.append({"filename": filename, "ok": True, "candidate_id": c.id})
    db.commit()
    return results


# ---------- candidates ----------
def candidate_out(c):
    return {"id": c.id, "job_id": c.job_id, "filename": c.filename, "name": c.name,
            "email": c.email, "education": c.education, "field": c.field, "years": c.years,
            "skills": c.skills or [], "certs": c.certs or [], "fit": c.fit, "reason": c.reason,
            "shortlisted": c.shortlisted, "status": c.status, "error": c.error}


@router.post("/candidates/{cid}/analyze")
def analyze(cid: int, mode: Literal["full", "fit"] = "full", db: Session = Depends(get_db),
            user: User = Depends(get_current_user)):
    c = get_candidate_or_404(db, cid)
    analyze_candidate(c, get_job_or_404(db, c.job_id), mode)
    db.commit()
    return candidate_out(c)


@router.put("/candidates/{cid}")
def edit_candidate(cid: int, body: CandidateEdit, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    c = get_candidate_or_404(db, cid)
    c.name, c.email, c.field = body.name.strip()[:80], body.email.strip()[:120], body.field.strip()[:80]
    c.education, c.years = body.education, body.years
    c.skills, c.certs = clean_list(body.skills, 40), clean_list(body.certs, 10)
    db.commit()
    return candidate_out(c)


@router.post("/candidates/{cid}/shortlist")
def shortlist(cid: int, body: ShortlistIn, db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    c = get_candidate_or_404(db, cid)
    c.shortlisted = body.shortlisted
    db.commit()
    return candidate_out(c)


@router.delete("/candidates/{cid}")
def delete_candidate(cid: int, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    c = get_candidate_or_404(db, cid)
    db.delete(c)
    db.commit()
    return {"deleted": cid}


# ---------- ranking and export ----------
def ranking_for(db, job_id):
    job = get_job_or_404(db, job_id)
    cands = db.query(Candidate).filter(Candidate.job_id == job_id).all()
    return job, build_ranking(job, cands)


@router.get("/jobs/{job_id}/ranking")
def ranking(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return ranking_for(db, job_id)[1]


@router.get("/jobs/{job_id}/export/pdf")
def export_pdf(job_id: int, hide_names: bool = False, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    job, rows = ranking_for(db, job_id)
    return Response(build_pdf(job, rows, hide_names), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="candidate-ranking.pdf"'})
