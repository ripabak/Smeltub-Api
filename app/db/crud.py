from datetime import date, datetime
import os
import pandas as pd
import shutil
from sqlalchemy.orm import Session
from app.auth_utils import verify_password, get_password_hash
from app.dependencies import ALLOWED_LABELS, DATA_GAS_LOCATION, LABELED_GAS_LOCATION
from . import models, schemas

def get_gas(db: Session, gas_id: int):
    return db.query(models.Gas).filter(models.Gas.id == gas_id).first()

def get_gases(db: Session, skip: int = 0, limit: int = 10, gas_id: int = None, label: str = None, isLabel: bool = None,
              conf_score: int = None, patient_name: str = None, start_date: date = None, end_date: date = None):
    query = db.query(models.Gas)
    
    if gas_id:
        query = query.filter(models.Gas.id == gas_id)
    if label is not None:
        query = query.filter(models.Gas.label == label)
    if isLabel is not None:
        if isLabel:
            query = query.filter(models.Gas.label.isnot(None))  # Filter where label is not None
        else:
            query = query.filter(models.Gas.label.is_(None))  # Filter where label is None
    if conf_score is not None:
        query = query.filter(models.Gas.conf_score == conf_score)
    if patient_name:
        query = query.filter(models.Gas.patient_name.startswith(patient_name))
    if start_date and end_date:
        query = query.filter(models.Gas.created_at.between(start_date, end_date))
    query = query.order_by(models.Gas.id.desc())
    return query.offset(skip).limit(limit).all()

def create_gas(db: Session, gas: schemas.GasCreate):
    db_gas = models.Gas(
        data_unique_id=gas.data_unique_id,
        label=gas.label,
        predict=gas.predict,
        conf_score=gas.conf_score,
        created_at=gas.created_at 
    )

    db.add(db_gas)
    db.commit()
    db.refresh(db_gas)
    return db_gas

def delete_gas(db: Session, gas_id: int):
    db_gas = db.query(models.Gas).filter(models.Gas.id == gas_id).first()
    if db_gas:
        # Store label and file name
        label = db_gas.label
        file_name = f"{db_gas.data_unique_id}.csv"
        
        # Delete the associated CSV file from DATA_GAS_LOCATION
        csv_file_path = os.path.join(DATA_GAS_LOCATION, file_name)
        if os.path.exists(csv_file_path):
            os.remove(csv_file_path)
        
        # Delete the associated CSV file from LABELED_GAS_LOCATION if labeled
        if label in ALLOWED_LABELS:
            labeled_file_dir = os.path.join(LABELED_GAS_LOCATION, label)
            labeled_file_path = os.path.join(labeled_file_dir, file_name)
            
            if os.path.exists(labeled_file_path):
                os.remove(labeled_file_path)
            
            # Optionally, remove the directory if it's empty
            if os.path.exists(labeled_file_dir) and not os.listdir(labeled_file_dir):
                os.rmdir(labeled_file_dir)
        
        # Delete the gas record from the database
        db.delete(db_gas)
        db.commit()
        return db_gas
    return None

def authenticate_admin(db: Session, email: str, password: str):
    admin = db.query(models.Admin).filter(models.Admin.email == email).first()
    if admin and verify_password(password, admin.hashed_password):
        return admin
    return None

def get_admin(db: Session, admin_id: int):
    return db.query(models.Admin).filter(models.Admin.id == admin_id).first()

def get_admin_by_email(db: Session, email: str):
    return db.query(models.Admin).filter(models.Admin.email == email).first()

def get_admins(db: Session, skip: int = 0, limit: int = 10):
    return db.query(models.Admin).offset(skip).limit(limit).all()

def create_admin(db: Session, admin: schemas.AdminCreate):
    hashed_password = get_password_hash(admin.password)
    db_admin = models.Admin(
        name=admin.name,
        email=admin.email,
        hashed_password=hashed_password
    )

    db.add(db_admin)
    db.commit()
    db.refresh(db_admin)
    return db_admin

def get_patient(db: Session, patient_id: int):
    return db.query(models.Patient).filter(models.Patient.id == patient_id).first()

def get_patients(db: Session, skip: int = 0, limit: int = 10):
    return db.query(models.Patient).offset(skip).limit(limit).all()

def create_patient(db: Session, patient: schemas.PatientCreate):
    db_patient = models.Patient(
        name=patient.name,
        age=patient.age,
        weight=patient.weight,
        gender=patient.gender,
        smoking_status=patient.smoking_status,
        last_diagnosis=patient.last_diagnosis,
        created_at=pd.Timestamp.now()  # Set created_at to current UTC time
    )
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)
    return db_patient

def update_patient_of_gas(db: Session, patient_id: int, gas_id: int):
    db_gas = get_gas(db, gas_id)
    db_patient = get_patient(db, patient_id)
    if db_gas and db_patient:
        db_gas.patient_id = patient_id
        db_gas.patient_name = db_patient.name
        db.commit()
        db.refresh(db_gas)
        return db_gas
    
def update_label_of_gas(db: Session, gas_id: int, new_label: str):
    if new_label not in ALLOWED_LABELS:
        raise ValueError(f"Label '{new_label}' is not allowed. Allowed labels are: {ALLOWED_LABELS}")
    
    db_gas = get_gas(db, gas_id)
    if db_gas:
        old_label = db_gas.label  # Store old label
        db_gas.label = new_label
        db.commit()
        db.refresh(db_gas)
        
        # Construct file paths
        file_name = f"{db_gas.data_unique_id}.csv"
        old_file_path = os.path.join(DATA_GAS_LOCATION, file_name)
        new_file_dir = os.path.join(LABELED_GAS_LOCATION, new_label)
        new_file_path = os.path.join(new_file_dir, file_name)
        
        # Ensure new directory exists
        if not os.path.exists(new_file_dir):
            os.makedirs(new_file_dir)
        
        # If the old label is None or empty, the file was in the DATA_GAS_LOCATION
        if old_label is None or old_label == "":
            if os.path.exists(old_file_path):
                shutil.copy(old_file_path, new_file_path)
        else:
            # Old label directory
            old_label_dir = os.path.join(LABELED_GAS_LOCATION, old_label)
            old_file_path_in_labeled = os.path.join(old_label_dir, file_name)
            
            if os.path.exists(old_file_path_in_labeled):
                shutil.move(old_file_path_in_labeled, new_file_path)
        
        return db_gas
    return None