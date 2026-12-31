import os
import re
import uuid
from fastapi import UploadFile
from backend.config.config import get_settings

settings = get_settings()

ORIGINAL_DIR = os.path.abspath(os.path.join(settings.UPLOAD_DIRECTORY, "original"))
PROCESSED_DIR = os.path.abspath(os.path.join(settings.UPLOAD_DIRECTORY, "processed"))


def _ensure_dirs():
    """Ensure upload directories exist (never mounted publicly via FastAPI StaticFiles)."""
    os.makedirs(ORIGINAL_DIR, exist_ok=True)
    os.makedirs(PROCESSED_DIR, exist_ok=True)


if getattr(settings, "PERSIST_UPLOADS", True):
    _ensure_dirs()


def _is_within_directory(target_path: str, base_dir: str) -> bool:
    abs_target = os.path.abspath(target_path)
    abs_base = os.path.abspath(base_dir)
    return os.path.commonpath([abs_target, abs_base]) == abs_base


def sanitize_filename(filename: str) -> str:
    """
    Sanitize an uploaded filename:
    - Strips directory components and path separators
    - Replaces null bytes and path navigation sequences
    - Restricts to safe filename characters, falling back to upload.jpg if empty
    """
    if not filename:
        return "upload.jpg"
    base = os.path.basename(filename.replace("\\", "/"))
    base = base.replace("\0", "").replace("..", "").strip()
    base = re.sub(r'[<>:"/\\|?*]', '_', base)
    return base if base else "upload.jpg"


async def save_original_image(file: UploadFile, contents: bytes) -> str:
    """Save the uploaded original image to private persistent storage with safe path."""
    if not getattr(settings, "PERSIST_UPLOADS", True):
        return ""
    _ensure_dirs()
    safe_name = sanitize_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"
    file_path = os.path.join(ORIGINAL_DIR, unique_name)

    if not _is_within_directory(file_path, ORIGINAL_DIR):
        raise ValueError("Invalid target path detected.")

    with open(file_path, 'wb') as out_file:
        out_file.write(contents)
    return file_path


def save_processed_image(filename: str, image_bytes: bytes) -> str:
    """Save the processed image to private persistent storage with safe path."""
    if not getattr(settings, "PERSIST_UPLOADS", True):
        return ""
    _ensure_dirs()
    safe_name = sanitize_filename(filename)
    unique_name = f"processed_{uuid.uuid4().hex[:8]}_{safe_name}"
    file_path = os.path.join(PROCESSED_DIR, unique_name)

    if not _is_within_directory(file_path, PROCESSED_DIR):
        raise ValueError("Invalid target path detected.")

    with open(file_path, 'wb') as out_file:
        out_file.write(image_bytes)
    return file_path
