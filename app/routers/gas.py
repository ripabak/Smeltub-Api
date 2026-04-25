import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
import pandas as pd
from pydantic import BaseModel
import uuid
from sqlalchemy.orm import Session

from app.utils import predict_label_and_confidence
from ..db import crud, schemas
from ..dependencies import DATA_GAS_LOCATION, get_db
from ..token_utils import get_current_admin

class GasData(BaseModel):
    MQ2: List[int]
    MQ3: List[int]
    MQ4: List[int]
    MQ6: List[int]
    MQ7: List[int]
    MQ8: List[int]
    MQ135: List[int]
    timestamp: List[int]

router = APIRouter(
    prefix="/gas",
    tags=["gas"],
    responses={404: {"description": "Not found"}},
    dependencies=[Depends(get_current_admin)],
)

@router.get("/{id}", response_model=schemas.Gas)
def read_gas(id: int, db: Session = Depends(get_db)):
    db_gas = crud.get_gas(db=db, gas_id=id)
    if db_gas is None:
        raise HTTPException(status_code=404, detail="Gas Data not found")
    return db_gas

@router.get("/", response_model=List[schemas.Gas])
def read_gases(skip: int = 0, limit: int = 10, label: Optional[str] = None,
                   isLabel: Optional[bool] = None, db: Session = Depends(get_db)):
    db_gases = crud.get_gases(db=db, skip=skip, limit=limit, label=label, isLabel=isLabel) 
    return db_gases

@router.post("/", response_model=schemas.Gas)
async def receive_gas_data(gas_data: GasData, db: Session = Depends(get_db)):
    data_unique_id = str(uuid.uuid4())
    # Ensure the output directory exists to store data
    output_dir = DATA_GAS_LOCATION
    os.makedirs(output_dir, exist_ok=True)

    # Create a DataFrame that combines all sensor data
    combined_df = pd.DataFrame({
        'timestamp': gas_data.timestamp,
        'MQ2': gas_data.MQ2,
        'MQ3': gas_data.MQ3,
        'MQ4': gas_data.MQ4,
        'MQ6': gas_data.MQ6,
        'MQ7': gas_data.MQ7,
        'MQ8': gas_data.MQ8,
        'MQ135': gas_data.MQ135
    })

    # Save the combined DataFrame to a single CSV file
    combined_file_path = os.path.join(output_dir, f'{data_unique_id}.csv')
    combined_df.to_csv(combined_file_path, index=False)

    # Call the function to predict the label and confidence score
    predict, conf_score = predict_label_and_confidence(combined_file_path)
    
    # Save to the database to link with the data unique ID and patient ID
    gas_schema = schemas.GasCreate(
        data_unique_id=data_unique_id,
        label=None,  # Set default values or add parameters to receive them
        predict=predict,  # Set default values or add parameters to receive them
        conf_score=conf_score,  # Set default values or add parameters to receive them
        created_at=pd.Timestamp.now()
    )
    db_gas = crud.create_gas(db=db, gas=gas_schema)

    return db_gas

@router.post("/update_patient", response_model=schemas.Gas)
def update_patient(gas_id: int, patient_id: int, db: Session = Depends(get_db)):
    db_gas = crud.update_patient_of_gas(db=db, patient_id=patient_id, gas_id=gas_id)
    if db_gas is None:
        raise HTTPException(status_code=404, detail="Gas or Patient not found")
    return db_gas

@router.put("/{id}/update_label", response_model=schemas.Gas)
def update_label_of_gas(id: int, label: str, db: Session = Depends(get_db)):
    try:
        db_gas = crud.update_label_of_gas(db=db, gas_id=id, new_label=label)
        if db_gas is None:
            raise HTTPException(status_code=404, detail="Gas not found")
        return db_gas
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.delete("/{id}", response_model=schemas.Gas)
def delete_gas(id: int, db: Session = Depends(get_db)):
    db_gas = crud.delete_gas(db=db, gas_id=id)
    if db_gas is None:
        raise HTTPException(status_code=404, detail="Gas Data not found")
    return db_gas