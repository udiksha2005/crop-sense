import os
import uuid
import time
from typing import Optional
from fastapi import UploadFile
from sqlalchemy.orm import Session
from backend.services import storage_service, database_service
from backend.database import schemas
from backend.utils.logger import prediction_logger, error_logger
from backend.config.config import get_settings
from backend.core.exceptions import PredictionError, InvalidImageError, PayloadTooLargeError

settings = get_settings()

PRELIMINARY_SCREENING_NOTICE = (
    "Preliminary AI screening only — not a definitive laboratory or agronomic diagnosis. "
    "Model coverage is limited to 134 trained leaf classes; lighting, field backgrounds, "
    "overlapping symptoms, and unseen crops/diseases may cause errors or abstentions. "
    "Verify with a qualified agronomist or agricultural extension officer before applying any treatment."
)

UPLOAD_CHUNK_SIZE = 65536  # 64 KB chunks


async def read_upload_with_limit(file: UploadFile, max_bytes: int) -> bytes:
    """
    Read an UploadFile incrementally and abort immediately if total bytes exceed max_bytes.
    Prevents buffering oversized uploads into RAM.
    """
    if max_bytes <= 0:
        raise PayloadTooLargeError("Upload size limit is misconfigured.")

    # Fast-reject when Starlette/multipart metadata already exposes size
    declared_size = getattr(file, "size", None)
    if isinstance(declared_size, int) and declared_size > max_bytes:
        raise PayloadTooLargeError(
            f"Uploaded image exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB."
        )

    chunks = []
    total = 0
    while True:
        chunk = await file.read(UPLOAD_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise PayloadTooLargeError(
                f"Uploaded image exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB."
            )
        chunks.append(chunk)
    return b"".join(chunks)

# Import existing AI logic (untouched)
from backend.leaf_detector import detect_leaf
from backend.image_processing import preprocess_image
from backend.model_loader import predict_local
from backend.solution import get_solution, get_structured_guidance, apply_chemical_safety_policy
from backend.services.input_validation import validate_image_suitability, ImageSuitabilityStatus

async def process_prediction(file: UploadFile, db: Session, request_id: Optional[str] = None) -> dict:
    start_time = time.time()
    if not request_id:
        request_id = uuid.uuid4().hex[:12]
    try:
        # 0. Enforce upload size limit incrementally before buffering full file in memory
        contents = await read_upload_with_limit(file, settings.MAX_UPLOAD_SIZE)

        # 1. Conservative Input Suitability Validation
        suitability = validate_image_suitability(contents)
        if suitability["status"] in (
            ImageSuitabilityStatus.UNSUITABLE_FORMAT,
            ImageSuitabilityStatus.CORRUPT_OR_UNREADABLE
        ):
            error_logger.warning(f"Rejected invalid image file {file.filename}: {suitability['reason']}")
            raise InvalidImageError(detail=suitability["reason"])

        if not suitability["is_suitable"]:
            # Non-foliar or degraded image: trigger safe abstention pathway
            # Do NOT present top classifier output as an established diagnosis.
            # Do NOT display disease-specific chemical recommendations.
            prediction_logger.warning(
                f"[{request_id}] Input suitability abstention triggered for {file.filename}: {suitability['reason']}"
            )

            # Record persistent telemetry for safe abstention (isolated from farmer history)
            try:
                meta = suitability.get("metadata", {})
                clean_name = os.path.basename(file.filename) if file.filename else "upload.jpg"
                abst_data = schemas.AbstentionCreate(
                    request_id=request_id,
                    filename=clean_name,
                    status=suitability.get("status", ImageSuitabilityStatus.NON_FOLIAR),
                    reason=suitability.get("reason", "Input unsuitable"),
                    confidence=None,
                    top_candidate=None,
                    exg_score=meta.get("exg"),
                    exr_score=meta.get("exr"),
                    foliar_hue_ratio=meta.get("foliar_hue_ratio"),
                    rgb_std=meta.get("rgb_std")
                )
                database_service.save_abstention_record(db, abst_data)
            except Exception as tel_err:
                error_logger.error(f"[{request_id}] Failed to record abstention telemetry for {file.filename}: {str(tel_err)}")

            abstention_dict = {
                "request_id": request_id,
                "filename": file.filename,
                "plant": "Unknown",
                "health_status": "Unknown",
                "disease": "Not detected",
                "confidence": 0.0,
                "solution": (
                    "⚠️ Input image does not appear to contain crop leaf foliage. "
                    "For an accurate diagnosis, please upload a clear, focused photograph of a single crop leaf taken in bright natural daylight."
                ),
                "structured_guidance": None,
                "top_predictions": [],
                "healthy_probability": 0.0,
                "diseased_probability": 0.0,
                "saved_to_history": False,
                "is_suitable": False,
                "abstention_reason": suitability["reason"],
                "screening_notice": PRELIMINARY_SCREENING_NOTICE
            }
            return apply_chemical_safety_policy(abstention_dict, suitability=suitability)

        # 2. Storage: Save original (private persistent storage; never served publicly)
        original_path = await storage_service.save_original_image(file, contents)
        
        # 3. AI Pipeline: Detect Leaf
        leaf_image_bytes = detect_leaf(contents)
        
        # 4. AI Pipeline: Preprocess
        processed_bytes = preprocess_image(leaf_image_bytes)
        
        # 5. Storage: Save processed (private persistent storage; never served publicly)
        processed_path = storage_service.save_processed_image(file.filename, processed_bytes)
        
        # 6. AI Pipeline: Inference
        result = predict_local(processed_bytes)
        
        confidence = result["confidence"]
        top_predictions = result["top_predictions"]
        healthy_probability = result["healthy_probability"]
        diseased_probability = result["diseased_probability"]
        label = result["label"]

        if confidence < settings.CONFIDENCE_THRESHOLD:
            prediction_logger.info(f"[{request_id}] Low confidence prediction for {file.filename}: {confidence}%")

            # Record persistent telemetry for low-confidence abstention
            try:
                meta = suitability.get("metadata", {})
                clean_name = os.path.basename(file.filename) if file.filename else "upload.jpg"
                top_cand = top_predictions[0]["label"] if top_predictions else label
                abst_data = schemas.AbstentionCreate(
                    request_id=request_id,
                    filename=clean_name,
                    status="low_confidence",
                    reason=f"Low confidence match ({confidence:.1f}% < {settings.CONFIDENCE_THRESHOLD:.1f}%).",
                    confidence=confidence,
                    top_candidate=top_cand,
                    exg_score=meta.get("exg"),
                    exr_score=meta.get("exr"),
                    foliar_hue_ratio=meta.get("foliar_hue_ratio"),
                    rgb_std=meta.get("rgb_std")
                )
                database_service.save_abstention_record(db, abst_data)
            except Exception as tel_err:
                error_logger.error(f"[{request_id}] Failed to record low confidence abstention telemetry for {file.filename}: {str(tel_err)}")

            low_conf_dict = {
                "request_id": request_id,
                "filename": file.filename,
                "plant": "Unknown",
                "health_status": "Unknown",
                "disease": "Not detected",
                "confidence": confidence,
                "solution": "⚠️ Plant not recognized with sufficient certainty. Please upload a clearer crop image.",
                "structured_guidance": None,
                "top_predictions": top_predictions,
                "healthy_probability": healthy_probability,
                "diseased_probability": diseased_probability,
                "saved_to_history": False,
                "is_suitable": True,
                "abstention_reason": f"Low confidence match ({confidence:.1f}% < {settings.CONFIDENCE_THRESHOLD:.1f}%).",
                "screening_notice": PRELIMINARY_SCREENING_NOTICE
            }
            return apply_chemical_safety_policy(low_conf_dict, suitability=suitability)

        # Clean label formatting (preserves old logic while stripping extra whitespace)
        clean_label = label.replace("___", "_")
        parts = [p for p in clean_label.split("_") if p]
        plant = parts[0] if parts else "Unknown"

        if "healthy" in label.lower():
            health_status = "Healthy"
            disease = "None"
        else:
            health_status = "Diseased"
            disease = " ".join(parts[1:]) if len(parts) > 1 else "Unknown"

        solution_text = get_solution(label)
        structured_guidance = get_structured_guidance(label)

        processing_time = time.time() - start_time

        # Save to database
        saved_to_history = False
        try:
            prediction_create = schemas.PredictionCreate(
                filename=file.filename,
                image_path=original_path or None,
                crop_name=plant,
                disease_name=disease,
                confidence=confidence,
                severity=None,
                processing_time=processing_time
            )
            database_service.save_prediction_record(db, prediction_create)
            saved_to_history = True
            prediction_logger.info(f"Successfully processed and saved prediction for {file.filename}")
        except Exception as db_err:
            error_logger.error(f"Failed to save prediction record to database for {file.filename}: {str(db_err)}", exc_info=True)
            saved_to_history = False

        response_payload = {
            "filename": file.filename,
            "plant": plant,
            "health_status": health_status,
            "disease": disease,
            "confidence": confidence,
            "solution": solution_text,
            "structured_guidance": structured_guidance,
            "top_predictions": top_predictions,
            "healthy_probability": healthy_probability,
            "diseased_probability": diseased_probability,
            "saved_to_history": saved_to_history,
            "is_suitable": True,
            "abstention_reason": None,
            "screening_notice": PRELIMINARY_SCREENING_NOTICE,
            "label": label
        }

        # Centralized Fail-Closed Chemical Safety Policy:
        # Enforce that chemical treatment guidance is strictly withheld unless:
        # 1. Suitability is confirmed True with valid foliar chromaticity.
        # 2. Confidence >= 70.0% (existing threshold, never lowered).
        # 3. Category is strictly 'verified_disease'.
        # 4. Peer-reviewed authoritative chemical protocol exists.
        # Both structured_guidance and legacy solution text are fail-closed sanitized.
        response_payload = apply_chemical_safety_policy(response_payload, suitability=suitability)
        response_payload.pop("label", None)

        return response_payload
        
    except (PredictionError, InvalidImageError, PayloadTooLargeError):
        raise
    except Exception as e:
        error_logger.error(f"Error processing prediction: {str(e)}", exc_info=True)
        raise PredictionError(detail="Failed to process image.")

