from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from ..db import crud, schemas
from ..dependencies import get_db
from datetime import timedelta
from ..token_utils import create_access_token, ACCESS_TOKEN_EXPIRE_DAYS, get_current_admin

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    responses={404: {"description": "Not found"}}
)

@router.get("/check-token", response_model=schemas.Admin)
def read_admin_me(current_admin: schemas.Admin = Depends(get_current_admin)):
    return current_admin

@router.post("/login")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> schemas.Token:
    admin = crud.authenticate_admin(db, email=form_data.username, password=form_data.password)
    if not admin:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    access_token = create_access_token(
        data={"sub": admin.email}, expires_delta=access_token_expires
    )
    return schemas.Token(access_token=access_token, token_type="bearer") 