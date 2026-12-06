import re

EDU_LEVEL = {"High school": 40, "Diploma": 55, "Bachelor": 75, "Master": 90, "PhD": 100}
ALIASES = {"postgres": "postgresql", "js": "javascript", "ts": "typescript", "k8s": "kubernetes",
           "nodejs": "node", "reactjs": "react", "vuejs": "vue", "sklearn": "scikitlearn",
           "ml": "machinelearning", "golang": "go"}


def norm(skill):
    """Make 'REST APIs' and 'rest api', or 'Node.js' and 'Node', count as the same skill."""
    s = re.sub(r"[^a-z0-9+#]", "", skill.lower())
    s = ALIASES.get(s, s)
    if len(s) > 3 and s.endswith("s"):
        s = s[:-1]
    return s


def score_candidate(c, job):
    have = {norm(s) for s in (c.skills or [])}
    required = job.required_skills or []
    matched = [s for s in required if norm(s) in have]
    missing = [s for s in required if norm(s) not in have]
    skills = len(matched) / len(required) * 100 if required else 100
    exp = min((c.years or 0) / job.min_years, 1) * 100 if job.min_years else 100
    edu = min(EDU_LEVEL.get(c.education, 0) / EDU_LEVEL.get(job.min_education, 75), 1) * 100
    parts = {"skills": skills, "exp": exp, "edu": edu, "fit": c.fit}
    weights = job.weights or {}
    used = {k: float(weights.get(k, 0)) for k, v in parts.items() if v is not None}
    total_w = sum(used.values())
    total = sum(parts[k] * w for k, w in used.items()) / total_w if total_w else 0
    return {"matched": matched, "missing": missing, "total": total, "breakdown": parts}


def build_ranking(job, candidates):
    rows = []
    for c in candidates:
        row = {"id": c.id, "filename": c.filename, "name": c.name or "", "email": c.email or "",
               "education": c.education or "", "field": c.field or "", "years": c.years or 0,
               "skills": c.skills or [], "certs": c.certs or [], "fit": c.fit,
               "reason": c.reason or "", "shortlisted": bool(c.shortlisted),
               "status": c.status or "pending", "error": c.error or ""}
        if row["status"] == "done":
            s = score_candidate(c, job)
            row.update(matched=s["matched"], missing=s["missing"], score=round(s["total"], 1),
                       breakdown={k: (None if v is None else round(v)) for k, v in s["breakdown"].items()})
        else:
            row.update(matched=[], missing=list(job.required_skills or []), score=None, breakdown=None)
        rows.append(row)
    done = sorted([r for r in rows if r["score"] is not None], key=lambda r: (-r["score"], r["id"]))
    for r in done:
        r["rank"] = 1 + sum(1 for o in done if o["score"] > r["score"])
    waiting = sorted([r for r in rows if r["score"] is None], key=lambda r: r["id"])
    for r in waiting:
        r["rank"] = None
    return done + waiting
