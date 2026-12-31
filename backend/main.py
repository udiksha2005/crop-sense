from typing import List
from fastapi import FastAPI, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from backend.config.config import get_settings
from backend.database.connection import get_db, engine, Base
from backend.database import schemas
from backend.services.prediction_service import process_prediction
from backend.services.database_service import get_prediction_history
from backend.services.catalog_service import build_supported_crops_catalog
from backend.api.v1.router import router as api_v1_router
from backend.core.exceptions import InvalidImageError
from backend.core.security import verify_telemetry_access, verify_history_access
from backend.utils.logger import app_logger, error_logger

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG
)

# CORS: Configurable origins for local and production deployment
# Prevents invalid wildcard origins with credentials
raw_origins = getattr(settings, "ALLOWED_ORIGINS", "")
if isinstance(raw_origins, str):
    origins = [orig.strip() for orig in raw_origins.split(",") if orig.strip()]
elif isinstance(raw_origins, (list, tuple)):
    origins = list(raw_origins)
else:
    origins = ["http://localhost:8000", "http://127.0.0.1:8000"]

allow_credentials = "*" not in origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app_logger.info("FastAPI application initialized.")

# Ensure database tables exist and perform safe, non-destructive schema evolution
try:
    Base.metadata.create_all(bind=engine)
    from sqlalchemy import inspect, text
    inspector = inspect(engine)
    if "abstention_records" in inspector.get_table_names():
        existing_cols = {c["name"] for c in inspector.get_columns("abstention_records")}
        schema_cols = {
            "request_id": "VARCHAR",
            "filename": "VARCHAR",
            "status": "VARCHAR",
            "reason": "VARCHAR",
            "confidence": "FLOAT",
            "top_candidate": "VARCHAR",
            "exg_score": "FLOAT",
            "exr_score": "FLOAT",
            "foliar_hue_ratio": "FLOAT",
            "rgb_std": "FLOAT"
        }
        with engine.connect() as conn:
            for col_name, col_type in schema_cols.items():
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE abstention_records ADD COLUMN {col_name} {col_type}"))
            conn.commit()
    app_logger.info("Database tables and non-destructive schema verified.")
except Exception as e:
    error_logger.error(f"Database table verification failed: {str(e)}")

# Mount API v1
app.include_router(api_v1_router, prefix="/api/v1")

# Mount static frontend at /app for unified deployment if directory exists
import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.exists(FRONTEND_DIR):
    @app.get("/app", include_in_schema=False)
    @app.get("/app/", include_in_schema=False)
    def redirect_to_app():
        return RedirectResponse(url="/app/home.html")

    app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

ALLOWED_TYPES = ["image/jpeg", "image/png", "image/jpg"]

# -------------------------------
# Backward compatible routes
# -------------------------------
@app.get("/")
def home():
    return {
        "status": "Crop Sense Backend Running",
        "app_url": "/app/home.html"
    }

@app.get("/supported-crops")
def get_supported_crops():
    """Return the exact supported crops, canonical conditions, and merged alias groups."""
    return build_supported_crops_catalog()


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db_status = "connected"
    try:
        from sqlalchemy import text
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

@app.post("/predict")
async def predict(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if file.content_type not in ALLOWED_TYPES:
        raise InvalidImageError()
    return await process_prediction(file, db)

@app.get(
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
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail="Failed to retrieve prediction history.")

@app.get(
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
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail="Failed to retrieve abstention telemetry.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
