"""
Model Weights Provisioning Helper
================================
Safely provisions `backend/crop_sense_model.pth` during deployment if the
checkpoint is not already present on disk.

Ensures:
1. Strict SHA-256 and classifier output shape (134, 1280) validation.
2. Atomic temporary staging: invalid downloads NEVER overwrite valid local weights.
3. Fails fast with non-zero exit code if weights are missing, obsolete, or corrupt.
4. No hardcoded obsolete download URLs; requires verified user-configured MODEL_WEIGHTS_URL.
"""

import hashlib
import os
import sys
from urllib.parse import urlparse
import requests
import torch

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TARGET_FILE = os.path.join(BASE_DIR, "crop_sense_model.pth")
CLASSES_FILE = os.path.join(BASE_DIR, "classes.json")

EXPECTED_SHA256 = "cd3d7a003ec3a0550ebd98386f78cfb5e75a0541960c3a660ead56bc9a3d324a"
EXPECTED_SIZE = 9_829_643
EXPECTED_CLASSES_COUNT = 134
MAX_DOWNLOAD_BYTES = EXPECTED_SIZE + 1024 * 1024  # Hard cap prevents unbounded downloads


def _load_configured_url() -> str:
    """Load MODEL_WEIGHTS_URL from env or MODEL_WEIGHTS_URL_FILE without logging it."""
    url_file = os.environ.get("MODEL_WEIGHTS_URL_FILE", "").strip()
    if url_file and os.path.exists(url_file):
        with open(url_file, "r", encoding="utf-8") as f:
            return f.read().strip()
    return os.environ.get("MODEL_WEIGHTS_URL", "").strip()


def _validate_download_url(url: str) -> tuple[bool, str]:
    """Require HTTPS for remote checkpoint provisioning to prevent tampering/MITM."""
    parsed = urlparse(url)
    if parsed.scheme == "https" and parsed.netloc:
        return True, ""
    if parsed.scheme == "http" and os.environ.get("ALLOW_INSECURE_MODEL_URL") == "1":
        return True, ""
    return False, "MODEL_WEIGHTS_URL must use a valid https:// URL."


def compute_sha256(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def validate_checkpoint_integrity(filepath: str) -> tuple[bool, str]:
    """
    Cryptographically and architecturally validates a model checkpoint:
    1. Confirms file existence and size.
    2. Confirms SHA-256 matches expected production hash.
    3. Confirms PyTorch state dict loads and classifier matches (134, 1280).
    """
    if not os.path.exists(filepath):
        return False, f"File does not exist: {filepath}"

    actual_size = os.path.getsize(filepath)
    if actual_size != EXPECTED_SIZE:
        return False, f"Size mismatch: {actual_size} bytes (expected {EXPECTED_SIZE} bytes)."

    actual_hash = compute_sha256(filepath)
    if actual_hash != EXPECTED_SHA256:
        return False, f"SHA-256 mismatch: {actual_hash} (expected {EXPECTED_SHA256})."

    try:
        sd = torch.load(filepath, map_location="cpu")
        if not isinstance(sd, dict):
            return False, f"Expected state dict dict, got {type(sd)}."
        weight = sd.get("classifier.1.weight")
        if weight is None:
            return False, "State dict missing 'classifier.1.weight'."
        if weight.shape != torch.Size([EXPECTED_CLASSES_COUNT, 1280]):
            return False, f"Classifier shape mismatch: {weight.shape} (expected ({EXPECTED_CLASSES_COUNT}, 1280))."
    except Exception as e:
        return False, f"PyTorch loading failure: {str(e)}"

    return True, "Checkpoint passed all verification checks."


def download_to_staging(url: str, staging_path: str):
    """Downloads content into a staging file over HTTPS with strict size cap and no URL logging."""
    print("Downloading model weights from configured HTTPS source...")
    session = requests.Session()
    try:
        with session.get(url, stream=True, timeout=90, allow_redirects=True) as response:
            response.raise_for_status()
            if urlparse(response.url).scheme != "https" and os.environ.get("ALLOW_INSECURE_MODEL_URL") != "1":
                raise ValueError("Refusing insecure redirect target (expected https://).")

            content_length = response.headers.get("Content-Length")
            if content_length and content_length.isdigit() and int(content_length) > MAX_DOWNLOAD_BYTES:
                raise ValueError(f"Remote artifact exceeds allowed size cap ({content_length} bytes).")

            total_bytes = 0
            with open(staging_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=65536):
                    if chunk:
                        total_bytes += len(chunk)
                        if total_bytes > MAX_DOWNLOAD_BYTES:
                            raise ValueError("Downloaded stream exceeded allowed size cap.")
                        f.write(chunk)
            print(f"Downloaded {total_bytes} bytes to staging.")
    finally:
        session.close()


def provision_weights() -> bool:
    print("=" * 70)
    print("CropSense Production Model Provisioning")
    print("=" * 70)

    # 1. If valid model checkpoint already exists on disk, keep it
    if os.path.exists(TARGET_FILE):
        is_valid, msg = validate_checkpoint_integrity(TARGET_FILE)
        if is_valid:
            print(f"[OK] Verified 134-class model checkpoint present on disk ({EXPECTED_SIZE} bytes).")
            return True
        else:
            print(f"[WARN] Existing target file failed verification: {msg}")

    # 2. Check for configured download URL (env or secret file; never logged)
    url = _load_configured_url()
    if not url:
        print("[FAIL] Model checkpoint is missing and MODEL_WEIGHTS_URL is not set.")
        print("\nACTION REQUIRED:")
        print("  1. Upload backend/crop_sense_model.pth (9,829,643 bytes, SHA-256: cd3d7a...) to private/HTTPS object storage.")
        print("  2. Pass its HTTPS URL as build-time MODEL_WEIGHTS_URL (or MODEL_WEIGHTS_URL_FILE).")
        print("=" * 70)
        return False

    ok_url, url_err = _validate_download_url(url)
    if not ok_url:
        print(f"[FAIL] {url_err}")
        return False

    # 3. Download into isolated staging file
    staging_file = TARGET_FILE + ".download.tmp"
    try:
        download_to_staging(url, staging_file)
        is_valid, msg = validate_checkpoint_integrity(staging_file)
        if not is_valid:
            print(f"[FAIL] Downloaded artifact failed verification: {msg}")
            if os.path.exists(staging_file):
                os.remove(staging_file)
            print("[SAFEGUARD] Target checkpoint preserved; invalid download discarded.")
            return False

        # Atomic replacement: only happens after 100% verification
        os.replace(staging_file, TARGET_FILE)
        print(f"[PASS] Model checkpoint successfully provisioned and verified: {TARGET_FILE}")
        print("=" * 70)
        return True
    except Exception as e:
        # Sanitize exception text so signed URLs/tokens are never echoed to build logs
        print(f"[FAIL] Provisioning failed ({type(e).__name__}). Verify URL reachability, HTTPS, and artifact integrity.")
        if os.path.exists(staging_file):
            os.remove(staging_file)
        return False


if __name__ == "__main__":
    success = provision_weights()
    sys.exit(0 if success else 1)
