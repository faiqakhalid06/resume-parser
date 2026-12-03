import os
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import engine, Base, get_db, SessionLocal
from models import User
from auth import (hash_password, verify_password, create_token,
                  get_current_user, require_admin)

Base.metadata.create_all(bind=engine)


def ensure_admin():
    """Create the first admin if there is none. Online, set ADMIN_USERNAME and ADMIN_PASSWORD."""
    if os.environ.get("DATABASE_URL") and not os.environ.get("ADMIN_PASSWORD"):
        raise RuntimeError("Set ADMIN_USERNAME and ADMIN_PASSWORD before deploying.")
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.role == "admin").first():
            db.add(User(name="Admin",
                        username=os.environ.get("ADMIN_USERNAME", "admin"),
                        password_hash=hash_password(os.environ.get("ADMIN_PASSWORD", "admin123")),
                        role="admin"))
            db.commit()
    finally:
        db.close()


ensure_admin()

app = FastAPI(title="Resume Parser and Candidate Ranking")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ---------- what each request must look like ----------
class LoginIn(BaseModel):
    username: str
    password: str


class AccountIn(BaseModel):
    current_password: str
    new_username: Optional[str] = None
    new_password: Optional[str] = Field(default=None, min_length=6)


class UserIn(BaseModel):
    name: str = Field(min_length=1)
    username: str = Field(min_length=1)
    password: str = Field(min_length=6)


# ---------- doors ----------
@app.get("/health")
def health():
    return {"status": "running"}


@app.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username.strip()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    return {"token": create_token(user.id), "role": user.role,
            "name": user.name, "username": user.username}


@app.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "name": user.name, "username": user.username, "role": user.role}


@app.post("/account")
def update_account(body: AccountIn, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is wrong")
    changed = False
    new_name = (body.new_username or "").strip()
    if new_name and new_name != user.username:
        if db.query(User).filter(User.username == new_name, User.id != user.id).first():
            raise HTTPException(status_code=400, detail="Username already taken")
        user.username = new_name
        changed = True
    if body.new_password:
        user.password_hash = hash_password(body.new_password)
        changed = True
    if not changed:
        raise HTTPException(status_code=400, detail="Nothing to change")
    db.commit()
    return {"message": "Account updated", "username": user.username}


@app.get("/users")
def list_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return [{"id": u.id, "name": u.name, "username": u.username, "role": u.role}
            for u in db.query(User).all()]


@app.post("/users")
def add_recruiter(body: UserIn, db: Session = Depends(get_db),
                  admin: User = Depends(require_admin)):
    if db.query(User).filter(User.username == body.username.strip()).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    u = User(name=body.name.strip(), username=body.username.strip(),
             password_hash=hash_password(body.password), role="recruiter")
    db.add(u)
    db.commit()
    return {"id": u.id, "name": u.name, "username": u.username, "role": u.role}