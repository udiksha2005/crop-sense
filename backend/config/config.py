from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "Crop Sense"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    DATABASE_URL: str = "sqlite:///./cropsense_app.db"
    MODEL_PATH: str = "crop_sense_model.pth"
    CONFIDENCE_THRESHOLD: float = 60.0
    UPLOAD_DIRECTORY: str = "backend/uploads"
    PERSIST_UPLOADS: bool = False
    MAX_UPLOAD_SIZE: int = 5242880  # 5 MB hard limit
    SECRET_KEY: str = "change_me_in_production"
    TELEMETRY_API_KEY: Optional[str] = None
    HISTORY_API_KEY: Optional[str] = None
    ALLOW_PUBLIC_HISTORY: bool = False
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ALGORITHM: str = "HS256"
    ALLOWED_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:3000,http://localhost:5500,http://127.0.0.1:5500"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding='utf-8', extra='ignore')


@lru_cache()
def get_settings() -> Settings:
    return Settings()
