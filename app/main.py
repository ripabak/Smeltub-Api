from datetime import date
from typing import Optional
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from requests import Session

from app.dependencies import get_db, get_query_token
from app.routers import web
from app.token_utils import get_current_admin
from .routers import gas, patient, admin, auth
from app.db import crud, models, schemas
from app.db.database import engine
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

models.Base.metadata.create_all(bind=engine)
app = FastAPI()

origins = ['*']

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(admin.router)
app.include_router(auth.router)
app.include_router(patient.router)
app.include_router(gas.router)
app.include_router(web.router)

@app.get("/")
async def root():
    return {"message": "Welcome Smeltub API"}

