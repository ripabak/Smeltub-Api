import os
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Header, HTTPException

from app.db.database import SessionLocal

# Load environment variables from .env file
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALLOWED_LABELS = ["TB", "NOT TB"]
DATA_GAS_LOCATION = 'app/static/data_gas/'
LABELED_GAS_LOCATION = "app/data_gas_labeled/"

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_query_token(token: str):
    if token != SECRET_KEY:
        raise HTTPException(status_code=400, detail="Token header invalid")
