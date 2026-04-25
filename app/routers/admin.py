from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.token_utils import get_current_admin
from app.dependencies import get_query_token
from ..db import crud, schemas
from ..dependencies import get_db

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    responses={404: {"description": "Not found"}},
    dependencies=[Depends(get_query_token)],
)

@router.get("/{id}", response_model=schemas.Admin)
def read_admin(id: int, db: Session = Depends(get_db)):
    db_admin = crud.get_admin(db=db, admin_id=id)
    if db_admin is None:
        raise HTTPException(status_code=404, detail="Admin not found")
    return db_admin

@router.get("/", response_model=List[schemas.Admin])
def read_admins(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    db_admins = crud.get_admins(db=db, skip=skip, limit=limit)
    return db_admins

@router.post("/", response_model=schemas.Admin)
def create_admin(admin: schemas.AdminCreate, db: Session = Depends(get_db)):
    db_admin = crud.create_admin(db=db, admin=admin)
    return db_admin