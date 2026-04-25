from datetime import date, datetime, timedelta
from io import BytesIO
import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
import jwt
import pandas as pd
from requests import Session
import seaborn as sns
import matplotlib.pyplot as plt
from app.db import crud, schemas
from app.dependencies import DATA_GAS_LOCATION, SECRET_KEY, get_db
from app.token_utils import ALGORITHM
from app.dependencies import ALLOWED_LABELS
from app.utils import show_gas_graf

# Set Matplotlib to use the 'Agg' backend
plt.switch_backend('Agg')

router = APIRouter(
    tags=["Websites"],
    responses={404: {"description": "Not found"}},
)

# For web app
templates = Jinja2Templates(directory="app/templates")
# end For web app

def get_current_query_admin(token: str = Query(None)):
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception

        # Check token expiration
        exp = payload.get("exp")
        if datetime.utcnow() > datetime.fromtimestamp(exp):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.JWTError:
        raise credentials_exception

    # Get database session
    db = next(get_db())
    admin = crud.get_admin_by_email(db, email=email)
    if admin is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return admin

@router.get("/")
async def root():
    return RedirectResponse(url="/login")

@router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.get("/loginExpired")
def login_expired(request: Request):
    return templates.TemplateResponse("login_expired.html", {"request": request})

# Logout endpoint to invalidate token
@router.get("/logout", response_class=RedirectResponse)
async def logout(request: Request):
    response = RedirectResponse(url="/login")
    response.delete_cookie("Authorization")
    return response

@router.get("/dashboard", response_class=HTMLResponse)
def read_dashboard(request: Request, token: Optional[str] = None, skip: int = 0, limit: int = None, gas_id: Optional[str] = None, label: Optional[str] = None,
                   isLabel: Optional[bool] = None, conf_score: Optional[int] = None, patient_name: Optional[str] = None,
                   start_date: Optional[date] = None, end_date: Optional[date] = None, db: Session = Depends(get_db)):
    
    try:
        current_admin: schemas.Admin = get_current_query_admin(token=token)
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse(url="/loginExpired")
        
    db_gases = crud.get_gases(
        db=db,
        skip=skip,
        limit=limit,
        gas_id=gas_id,
        label=label,
        isLabel=isLabel,
        conf_score=conf_score,
        patient_name=patient_name,
        start_date=start_date,
        end_date=end_date
    )
    print(db_gases, isLabel)
    db_patients = crud.get_patients(db=db, skip=skip, limit=None)

    return templates.TemplateResponse("dashboard.html", 
                                      {"request": request, 
                                       "gases": db_gases,
                                         "patients": db_patients,
                                         "admin": current_admin,
                                         "labels": ALLOWED_LABELS,})

@router.get("/detailPatient", response_class=HTMLResponse)
def login_page(request: Request, token: Optional[str] = None, id: Optional[str] = None, db: Session = Depends(get_db)):
    try:
        current_admin: schemas.Admin = get_current_query_admin(token=token)
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse(url="/loginExpired")
        
    db_patient = crud.get_patient(db=db, patient_id=id)
    if db_patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    return templates.TemplateResponse("patient_detail.html", {"request": request,
                                                               "patient": db_patient,
                                                               "admin": current_admin})

@router.get("/gasGraf")
def gasGraf(request: Request, id: Optional[str] = None):
    if id is None:
        raise HTTPException(status_code=400, detail="Gas ID is required")

    # Define the path to the CSV file
    csv_file_path = f"{DATA_GAS_LOCATION}{id}.csv"

    # Check if the file exists
    if not os.path.exists(csv_file_path):
        raise HTTPException(status_code=404, detail="CSV file not found")

    return show_gas_graf(csv_file_path)