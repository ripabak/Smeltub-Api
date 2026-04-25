from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.token_utils import get_current_admin
from ..db import crud, schemas
from ..dependencies import get_db

router = APIRouter(
    prefix="/patient",
    tags=["patient"],
    responses={404: {"description": "Not found"}},
    dependencies=[Depends(get_current_admin)],
)

@router.get("/{id}", response_model=schemas.Patient)
def read_patient(id: int, db: Session = Depends(get_db)):
    db_patient = crud.get_patient(db=db, patient_id=id)
    if db_patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return db_patient

@router.get("/", response_model=List[schemas.Patient])
def read_patients(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    db_patients = crud.get_patients(db=db, skip=skip, limit=limit)
    return db_patients

@router.post("/", response_model=schemas.Patient)
def create_patient(patient: schemas.PatientCreate, db: Session = Depends(get_db)):
    db_patient = crud.create_patient(db=db, patient=patient)
    return db_patient


