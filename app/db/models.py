from datetime import datetime
from sqlalchemy import Column, DateTime, Float, Integer, String, Date, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    age = Column(Integer)
    weight = Column(Integer)
    gender = Column(String)
    smoking_status = Column(String)
    created_at = Column(DateTime, default=lambda: datetime.utcnow())
    last_diagnosis = Column(String)

    # Relationship
    gases = relationship("Gas", back_populates="patient")

class Gas(Base):
    __tablename__ = "gases"

    id = Column(Integer, primary_key=True, index=True)
    data_unique_id = Column(String, index=True)
    label = Column(String, nullable=True)
    predict = Column(String, nullable=True)
    conf_score = Column(Float, nullable=True)
    created_at = Column(Date)

    # Foreign Key
    patient_id = Column(Integer, ForeignKey('patients.id'), nullable=True)
    patient_name = Column(String, nullable=True)

    # Relationship
    patient = relationship("Patient", back_populates="gases")

class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)