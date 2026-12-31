from typing import List
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.database.connection import get_db
from backend.database import schemas
from backend.services.prediction_service import process_prediction
from backend.services.database_service import get_prediction_history
from backend.services.catalog_service import build_supported_crops_catalog
from backend.core.exceptions import InvalidImageError
from backend.core.security import verify_telemetry_access, verify_history_access
from backend.config.config import get_settings
from backend.utils.logger import error_logger

settings = get_settings()
router = APIRouter()

ALLOWED_TYPES = ["image/jpeg", "image/png", "image/jpg"]

@router.get("/supported-crops")
def get_supported_crops():
    """Return the exact supported crops, canonical conditions, and merged alias groups."""
    return build_supported_crops_catalog()


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        error_logger.error(f"Health check database ping failed: {str(e)}")
        db_status = "disconnected"

    from backend.model_loader import model
    model_status = "loaded" if model is not None else "not loaded"
    overall_status = "healthy" if db_status == "connected" and model_status == "loaded" else "degraded"

    payload = {
        "status": overall_status,
        "database": db_status,
        "model": model_status,
        "version": settings.APP_VERSION
    }
    if overall_status != "healthy":
        return JSONResponse(status_code=503, content=payload)
    return payload

@router.post("/predict")
async def predict(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if file.content_type not in ALLOWED_TYPES:
        raise InvalidImageError()
    return await process_prediction(file, db)

@router.get(
    "/history",
    response_model=List[schemas.PredictionResponse],
    dependencies=[Depends(verify_history_access)]
)
def get_history(db: Session = Depends(get_db)):
    try:
        history = get_prediction_history(db)
        return history
    except Exception as e:
        error_logger.error(f"Error retrieving prediction history: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve prediction history.")

@router.get(
    "/telemetry/abstentions",
    response_model=List[schemas.AbstentionResponse],
    dependencies=[Depends(verify_telemetry_access)]
)
def get_abstention_telemetry(db: Session = Depends(get_db)):
    try:
        from backend.services.database_service import get_abstention_records
        return get_abstention_records(db)
    except Exception as e:
        error_logger.error(f"Error retrieving abstention telemetry: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to retrieve abstention telemetry.")
