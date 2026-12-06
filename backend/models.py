from sqlalchemy import Column, Integer, String, Float, Boolean, Text, JSON, ForeignKey
from database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # "admin" or "recruiter"


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    required_skills = Column(JSON, nullable=False, default=list)
    min_years = Column(Float, nullable=False, default=0)
    min_education = Column(String, nullable=False, default="Bachelor")
    weights = Column(JSON, nullable=False,
                     default=lambda: {"skills": 50, "exp": 20, "edu": 15, "fit": 15})


class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    filename = Column(String, nullable=False)
    raw_text = Column(Text, default="")
    name = Column(String, default="")
    email = Column(String, default="")
    education = Column(String, default="")
    field = Column(String, default="")
    years = Column(Float, default=0)
    skills = Column(JSON, default=list)
    certs = Column(JSON, default=list)
    fit = Column(Float, nullable=True)       # the AI's overall fit score, 0 to 100
    reason = Column(Text, default="")        # the AI's explanation
    shortlisted = Column(Boolean, default=False)
    status = Column(String, default="pending")   # pending, done or failed
    error = Column(Text, default="")
