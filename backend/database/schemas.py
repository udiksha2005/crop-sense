from pydantic import BaseModel, UUID4, computed_field
from typing import Optional, List, Dict, Any
from datetime import datetime

class PredictionCreate(BaseModel):
    filename: str
    image_path: Optional[str] = None
    crop_name: str
    disease_name: str
    confidence: float
    severity: Optional[str] = None
    model_version: Optional[str] = "1.0.0"
    processing_time: Optional[float] = None
    status: Optional[str] = "completed"

class PredictionResponse(BaseModel):
    id: UUID4
    filename: Optional[str] = "image.jpg"
    crop_name: Optional[str] = "Unknown"
    disease_name: Optional[str] = "Unknown"
    confidence: Optional[float] = 0.0
    severity: Optional[str] = None
    status: Optional[str] = "completed"
    created_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

    @computed_field
    def has_guidance(self) -> bool:
        try:
            from backend.solution import has_guidance_for
            return has_guidance_for(self.crop_name, self.disease_name)
        except Exception:
            return False

# Old response format for backward compatibility
class OldPredictionResponse(BaseModel):
    filename: str
    plant: str
    health_status: str
    disease: str
    confidence: float
    solution: str
    top_predictions: List[Dict[str, Any]]
    healthy_probability: float
    diseased_probability: float
    structured_guidance: Optional[Dict[str, Any]] = None
    saved_to_history: Optional[bool] = None
    is_suitable: Optional[bool] = True
    abstention_reason: Optional[str] = None

class AbstentionCreate(BaseModel):
    request_id: Optional[str] = None
    filename: Optional[str] = None
    status: str
    reason: str
    confidence: Optional[float] = None
    top_candidate: Optional[str] = None
    exg_score: Optional[float] = None
    exr_score: Optional[float] = None
    foliar_hue_ratio: Optional[float] = None
    rgb_std: Optional[float] = None

class AbstentionResponse(BaseModel):
    id: UUID4
    request_id: Optional[str] = None
    filename: Optional[str] = None
    status: str
    reason: str
    confidence: Optional[float] = None
    top_candidate: Optional[str] = None
    exg_score: Optional[float] = None
    exr_score: Optional[float] = None
    foliar_hue_ratio: Optional[float] = None
    rgb_std: Optional[float] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

