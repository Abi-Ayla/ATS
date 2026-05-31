from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime, timedelta
import shutil
import os
import fitz

# ==========================================
# FASTAPI APP
# ==========================================

app = FastAPI()

# ==========================================
# DATABASE
# ==========================================

DATABASE_URL = "sqlite:///./ats.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

# ==========================================
# JWT CONFIG
# ==========================================

SECRET_KEY = "mysecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# FIXED:
# Using pbkdf2_sha256 instead of bcrypt
# No 72-byte password limitation

pwd_context = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto"
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="login"
)

# ==========================================
# RESUME FOLDER
# ==========================================

UPLOAD_FOLDER = "resumes"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ==========================================
# DATABASE TABLES
# ==========================================

class CandidateDB(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String)
    status = Column(String)


class JobDB(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    description = Column(String)
    location = Column(String)


class ApplicationDB(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer)
    job_id = Column(Integer)
    resume = Column(String)
    resume_text = Column(String)
    status = Column(String, default="applied")


class UserDB(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    role = Column(String)

# ==========================================
# CREATE TABLES
# ==========================================

Base.metadata.create_all(bind=engine)

# ==========================================
# PYDANTIC MODELS
# ==========================================

class Candidate(BaseModel):
    name: str
    email: str
    status: str


class CandidateUpdate(BaseModel):
    status: str


class Job(BaseModel):
    title: str
    description: str
    location: str


class User(BaseModel):
    username: str
    password: str
    role: str

# ==========================================
# TOKEN FUNCTIONS
# ==========================================

def create_access_token(data: dict):

    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(
    token: str = Depends(oauth2_scheme)
):

    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials"
    )

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("user_id")
        role = payload.get("role")

        if user_id is None:
            raise credentials_exception

        return {
            "user_id": user_id,
            "role": role
        }

    except JWTError:
        raise credentials_exception

# ==========================================
# PDF FUNCTIONS
# ==========================================

def extract_text_from_pdf(pdf_path):

    text = ""

    pdf_document = fitz.open(pdf_path)

    for page in pdf_document:
        text += page.get_text()

    pdf_document.close()

    return text


def match_skills(job_description, resume_text):

    skills = [
        "python",
        "sql",
        "fastapi",
        "react",
        "machine learning"
    ]

    matched = []

    for skill in skills:

        if (
            skill.lower() in job_description.lower()
            and
            skill.lower() in resume_text.lower()
        ):
            matched.append(skill)

    return matched

# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():

    return {
        "message": "ATS System Running"
    }

# ==========================================
# REGISTER
# ==========================================

@app.post("/register")
def register(user: User):

    db = SessionLocal()

    existing_user = db.query(UserDB).filter(
        UserDB.username == user.username
    ).first()

    if existing_user:

        db.close()

        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )

    hashed_password = pwd_context.hash(
        user.password
    )

    new_user = UserDB(
        username=user.username,
        password=hashed_password,
        role=user.role
    )

    db.add(new_user)

    db.commit()

    db.close()

    return {
        "message": "User registered successfully"
    }

# ==========================================
# LOGIN
# ==========================================

@app.post("/login")
def login(user: User):

    db = SessionLocal()

    db_user = db.query(UserDB).filter(
        UserDB.username == user.username
    ).first()

    if not db_user:

        db.close()

        raise HTTPException(
            status_code=401,
            detail="Invalid username"
        )

    valid_password = pwd_context.verify(
        user.password,
        db_user.password
    )

    if not valid_password:

        db.close()

        raise HTTPException(
            status_code=401,
            detail="Invalid password"
        )

    access_token = create_access_token(
        data={
            "user_id": db_user.id,
            "role": db_user.role
        }
    )

    db.close()

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

# ==========================================
# ADD CANDIDATE
# ==========================================

@app.post("/candidate")
def add_candidate(candidate: Candidate):

    db = SessionLocal()

    new_candidate = CandidateDB(
        name=candidate.name,
        email=candidate.email,
        status=candidate.status
    )

    db.add(new_candidate)

    db.commit()

    db.close()

    return {
        "message": "Candidate added successfully"
    }

# ==========================================
# GET CANDIDATES
# ==========================================

@app.get("/candidates")
def get_candidates():

    db = SessionLocal()

    data = db.query(CandidateDB).all()

    db.close()

    return data

# ==========================================
# SEARCH CANDIDATES
# ==========================================

@app.get("/candidates/search")
def search_candidates(
    name: str = None,
    email: str = None,
    status: str = None
):

    db = SessionLocal()

    query = db.query(CandidateDB)

    if name:
        query = query.filter(CandidateDB.name == name)

    if email:
        query = query.filter(CandidateDB.email == email)

    if status:
        query = query.filter(CandidateDB.status == status)

    data = query.all()

    db.close()

    return data

# ==========================================
# UPDATE CANDIDATE
# ==========================================

@app.put("/candidate_update/{candidate_id}")
def candidate_update(
    candidate_id: int,
    update: CandidateUpdate
):

    db = SessionLocal()

    candidate = db.query(CandidateDB).filter(
        CandidateDB.id == candidate_id
    ).first()

    if not candidate:

        db.close()

        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )

    candidate.status = update.status

    db.commit()

    db.close()

    return {
        "message": "Candidate updated successfully"
    }

# ==========================================
# DELETE CANDIDATE
# ==========================================

@app.delete("/candidate/{candidate_id}")
def delete_candidate(candidate_id: int):

    db = SessionLocal()

    candidate = db.query(CandidateDB).filter(
        CandidateDB.id == candidate_id
    ).first()

    if not candidate:

        db.close()

        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )

    db.delete(candidate)

    db.commit()

    db.close()

    return {
        "message": "Candidate deleted successfully"
    }

# ==========================================
# POST JOB
# ==========================================

@app.post("/job")
def post_job(
    job: Job,
    current_user: dict = Depends(get_current_user)
):

    if current_user["role"] != "company":

        raise HTTPException(
            status_code=403,
            detail="Only company can post jobs"
        )

    db = SessionLocal()

    new_job = JobDB(
        title=job.title,
        description=job.description,
        location=job.location
    )

    db.add(new_job)

    db.commit()

    db.close()

    return {
        "message": "Job posted successfully"
    }

# ==========================================
# GET JOBS
# ==========================================

@app.get("/jobs")
def get_jobs():

    db = SessionLocal()

    jobs = db.query(JobDB).all()

    db.close()

    return jobs

# ==========================================
# APPLY JOB
# ==========================================

@app.post("/job_apply")
def job_apply(
    candidate_id: int,
    job_id: int,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):

    if current_user["role"] != "candidate":

        raise HTTPException(
            status_code=403,
            detail="Only candidates can apply"
        )

    db = SessionLocal()

    existing = db.query(ApplicationDB).filter(
        ApplicationDB.candidate_id == candidate_id,
        ApplicationDB.job_id == job_id
    ).first()

    if existing:

        db.close()

        raise HTTPException(
            status_code=400,
            detail="Already applied for this job"
        )

    job = db.query(JobDB).filter(
        JobDB.id == job_id
    ).first()

    if not job:

        db.close()

        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    file_path = os.path.join(UPLOAD_FOLDER, f"{candidate_id}_{job_id}_{file.filename}")

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    resume_text = extract_text_from_pdf(file_path)

    matched_skills = match_skills(
        job.description,
        resume_text
    )

    new_application = ApplicationDB(
        candidate_id=candidate_id,
        job_id=job_id,
        resume=file_path,
        resume_text=resume_text,
        status="applied"
    )

    db.add(new_application)

    db.commit()

    db.close()

    return {
        "message": "Applied successfully",
        "matched_skills": matched_skills
    }

# ==========================================
# GET APPLICATIONS
# ==========================================

@app.get("/applications")
def get_applications():

    db = SessionLocal()

    data = db.query(ApplicationDB).all()

    db.close()

    return data

# ==========================================
# APPLICATIONS BY JOB
# ==========================================

@app.get("/applications/job/{job_id}")
def get_application_by_job(job_id: int):

    db = SessionLocal()

    data = db.query(ApplicationDB).filter(
        ApplicationDB.job_id == job_id
    ).all()

    db.close()

    return data

# ==========================================
# UPDATE APPLICATION
# ==========================================

@app.put("/application_update/{app_id}")
def application_update(
    app_id: int,
    update: CandidateUpdate
):

    db = SessionLocal()

    application = db.query(ApplicationDB).filter(
        ApplicationDB.id == app_id
    ).first()

    if not application:

        db.close()

        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    application.status = update.status

    db.commit()

    db.close()

    return {
        "message": "Application updated successfully"
    }

# ==========================================
# DASHBOARD
# ==========================================

@app.get("/dashboard")
def dashboard():

    db = SessionLocal()

    data = {
        "total_jobs": db.query(JobDB).count(),

        "total_applications": db.query(
            ApplicationDB
        ).count(),

        "hired_candidates": db.query(
            ApplicationDB
        ).filter(
            ApplicationDB.status == "hired"
        ).count()
    }

    db.close()

    return data