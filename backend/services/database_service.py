from sqlalchemy.orm import Session
from backend.database import crud, schemas

def save_prediction_record(db: Session, prediction_data: schemas.PredictionCreate):
    return crud.create_prediction(db, prediction=prediction_data)

def get_prediction_history(db: Session, skip: int = 0, limit: int = 100):
    return crud.get_history(db, skip=skip, limit=limit)

def save_abstention_record(db: Session, abstention_data: schemas.AbstentionCreate):
    return crud.create_abstention(db, abstention=abstention_data)

def get_abstention_records(db: Session, skip: int = 0, limit: int = 100):
    return crud.get_abstentions(db, skip=skip, limit=limit)
