from fastapi import FastAPI, UploadFile, File, Form, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date
import uuid

from sqlalchemy import create_engine, Column, String, Integer, Float
from sqlalchemy.orm import sessionmaker, declarative_base

# DATABASE SETUP
DATABASE_URL = "sqlite:///./candidates.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

app = FastAPI()

# Allowed resume file types
ALLOWED_EXTENSIONS = ["pdf", "doc", "docx"]


# Pydantic Model
class Candidate(BaseModel):
    id: str
    full_name: str = Field(..., min_length=2)
    dob: date
    contact_number: str = Field(..., min_length=10, max_length=15)
    contact_address: str
    education_qualification: str
    graduation_year: int = Field(..., ge=1950)
    years_of_experience: float = Field(..., ge=0)
    skill_set: List[str]


# SQLAlchemy Database Model
class CandidateDB(Base):
    __tablename__ = "candidates"

    id = Column(String, primary_key=True, index=True)
    full_name = Column(String)
    dob = Column(String)
    contact_number = Column(String)
    contact_address = Column(String)
    education_qualification = Column(String)
    graduation_year = Column(Integer)
    years_of_experience = Column(Float)
    skill_set = Column(String)


# Create DB table
Base.metadata.create_all(bind=engine)


@app.get("/")
def root():
    return {"message": "Mini Resume Management API running"}


@app.get("/health", status_code=status.HTTP_200_OK)
def health():
    return {"status": "healthy"}


# CREATE CANDIDATE
@app.post("/candidates", status_code=status.HTTP_201_CREATED)
async def create_candidate(
    full_name: str = Form(...),
    dob: date = Form(...),
    contact_number: str = Form(...),
    contact_address: str = Form(...),
    education_qualification: str = Form(...),
    graduation_year: int = Form(...),
    years_of_experience: float = Form(...),
    skill_set: str = Form(...),
    resume: UploadFile = File(...)
):

    # Validate file type
    file_extension = resume.filename.split(".")[-1].lower()

    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Invalid file type")

    candidate_id = str(uuid.uuid4())

    skills_list = [skill.strip() for skill in skill_set.split(",")]

    db = SessionLocal()

    db_candidate = CandidateDB(
        id=candidate_id,
        full_name=full_name,
        dob=str(dob),
        contact_number=contact_number,
        contact_address=contact_address,
        education_qualification=education_qualification,
        graduation_year=graduation_year,
        years_of_experience=years_of_experience,
        skill_set=",".join(skills_list)
    )

    db.add(db_candidate)
    db.commit()
    db.close()

    return {
        "message": "Candidate created successfully",
        "id": candidate_id
    }


# LIST CANDIDATES
@app.get("/candidates")
def list_candidates(
    skill: Optional[str] = None,
    experience: Optional[float] = None,
    graduation_year: Optional[int] = None
):

    db = SessionLocal()
    candidates = db.query(CandidateDB).all()

    results = []

    for candidate in candidates:

        if skill and skill.lower() not in candidate.skill_set.lower():
            continue

        if experience is not None and candidate.years_of_experience != experience:
            continue

        if graduation_year is not None and candidate.graduation_year != graduation_year:
            continue

        results.append({
            "id": candidate.id,
            "full_name": candidate.full_name,
            "dob": candidate.dob,
            "contact_number": candidate.contact_number,
            "contact_address": candidate.contact_address,
            "education_qualification": candidate.education_qualification,
            "graduation_year": candidate.graduation_year,
            "years_of_experience": candidate.years_of_experience,
            "skill_set": candidate.skill_set
        })

    db.close()

    return results


# GET SINGLE CANDIDATE
@app.get("/candidates/{candidate_id}")
def get_candidate(candidate_id: str):

    db = SessionLocal()

    candidate = db.query(CandidateDB).filter(
        CandidateDB.id == candidate_id
    ).first()

    db.close()

    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    return {
        "id": candidate.id,
        "full_name": candidate.full_name,
        "dob": candidate.dob,
        "contact_number": candidate.contact_number,
        "contact_address": candidate.contact_address,
        "education_qualification": candidate.education_qualification,
        "graduation_year": candidate.graduation_year,
        "years_of_experience": candidate.years_of_experience,
        "skill_set": candidate.skill_set
    }


# DELETE CANDIDATE
@app.delete("/candidates/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(candidate_id: str):

    db = SessionLocal()

    candidate = db.query(CandidateDB).filter(
        CandidateDB.id == candidate_id
    ).first()

    if not candidate:
        db.close()
        raise HTTPException(status_code=404, detail="Candidate not found")

    db.delete(candidate)
    db.commit()
    db.close()