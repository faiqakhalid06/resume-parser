# How it works, in simple words

**The flow**
1. A recruiter creates a job: title, required skills, minimum years, minimum education, and how much each part of the score matters.
2. They upload CVs. The server opens each file and copies out the text (`cv_reader.py`). The file itself is not kept, only its text.
3. For each CV the AI is asked two questions (`analyze.py`):
   - Question 1: "What are the name, education, years of experience, skills and certificates in this CV?" The answer comes back as JSON, which is a tidy list of labelled facts.
   - Question 2: "How well does this person suit this job, and why?" Before this question the name, email, phone number and links are replaced with placeholders, so the AI judges the experience and not the person.
4. The server scores each candidate (`scoring.py`) with plain maths, not AI:
   - Skills: matched required skills divided by all required skills
   - Experience: years divided by the minimum years, capped at 100%
   - Education: the candidate's level compared with the minimum level
   - Fit: the number the AI gave in question 2
   Each part is multiplied by its weight, added up, and divided by the total weight.
5. Candidates are sorted by score. Equal scores share the same rank.
6. The recruiter can fix anything the AI got wrong. The score updates at once because the maths is run again, with no new AI call.

**Why the AI is only half of the score:** three of the four parts are simple maths that anyone can check. The AI contributes the judgment that maths cannot, and always gives a reason.

**The files**
| File | Job |
|------|-----|
| `main.py` | The front desk: login, accounts, team |
| `jobs.py` | Jobs, CV upload, candidates, ranking, PDF |
| `auth.py` | Password scrambling, login tokens, role checks |
| `cv_reader.py` | Opens PDF and Word files |
| `llm.py` | Talks to the AI service, retries when it is busy |
| `analyze.py` | The two questions, and hiding personal details |
| `scoring.py` | The score and the ranking |
| `report.py` | The PDF |
| `models.py`, `database.py` | The filing cabinet: users, jobs, candidates |
| `frontend/index.html` | The screens |

**Questions your lead may ask**
- *Why not let the AI do all the scoring?* Because it would be a black box. Splitting it keeps the score explainable.
- *How do you keep it fair?* Names are hidden in the review screen, and the AI judges fit on an anonymised CV. A person makes the final decision.
- *What if the AI is wrong?* The recruiter can correct skills, years and education, and the score changes straight away.
- *Is the data safe?* Passwords are stored scrambled, logins use signed tokens, and only text from CVs is stored, which a recruiter can delete.
