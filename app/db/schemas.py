from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class Token(BaseModel):
    access_token: str
    token_type: str

class GasBase(BaseModel):
    data_unique_id: str
    label: Optional[str] = None
    predict: Optional[str] = None
    conf_score: Optional[float] = None
    created_at: datetime

class GasCreate(GasBase):
    pass

class Gas(GasBase):
    id: int
    patient_id: Optional[int]
    patient_name: Optional[str]

    class Config:
        from_attributes = True

class PatientBase(BaseModel):
    name: str
    age: int
    weight: int
    gender: str
    smoking_status: str
    last_diagnosis: str

class PatientCreate(PatientBase):
    pass

class Patient(PatientBase):
    id: int
    gases: List[Gas] = []
    created_at: datetime


    class Config:
        from_attributes = True

class AdminBase(BaseModel):
    name: str
    email: str

class AdminCreate(AdminBase):
    password: str

class Admin(AdminBase):
    id: int

    class Config:
        from_attributes = True