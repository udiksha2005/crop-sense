"""
Model Artifact Verification Script
=================================
Validates the presence, file size, SHA256 checksum, and PyTorch state dict
compatibility of the CropSense MobileNetV2 disease classifier before deployment.

Usage:
    python -m backend.utils.verify_model_artifact
"""

import hashlib
import json
import os
import sys
import torch
import torch.nn as nn
from torchvision import models

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

EXPECTED_FILES = {
    "model": {
        "path": os.path.join(BASE_DIR, "crop_sense_model.pth"),
        "min_size": 9_000_000,
        "max_size": 11_000_000,
        "sha256": "cd3d7a003ec3a0550ebd98386f78cfb5e75a0541960c3a660ead56bc9a3d324a",
    },
    "classes": {
        "path": os.path.join(BASE_DIR, "classes.json"),
        "expected_count": 134,
        "sha256": "9bfd13f3b1a4241e85aea6151c2bf6ab99bcc68900b01fd8b6e256e54869b238",
    },
    "solutions": {
        "path": os.path.join(BASE_DIR, "solutions.json"),
        # Canonical LF-normalized SHA-256 matching committed Git blob (cross-platform Windows/Linux)
        "sha256": "9f44ce0075fb3aec9e8b82be2e710188b119d12c43638670c95a0db86098fc3f",
    },
}


def compute_sha256(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def compute_text_sha256(filepath: str) -> str:
    """Compute SHA-256 for UTF-8 text artifacts with CRLF normalized to canonical LF."""
    with open(filepath, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def verify_artifacts() -> bool:
    print("=" * 70)
    print("CropSense Pre-Deployment Model Artifact Verification")
    print("=" * 70)

    # 1. Check classes.json
    classes_path = EXPECTED_FILES["classes"]["path"]
    if not os.path.exists(classes_path):
        print(f"[FAIL] Missing classes.json at {classes_path}")
        return False

    with open(classes_path, "r", encoding="utf-8") as f:
        classes = json.load(f)

    if len(classes) != EXPECTED_FILES["classes"]["expected_count"]:
        print(f"[FAIL] Unexpected classes count: {len(classes)} (expected {EXPECTED_FILES['classes']['expected_count']})")
        return False
    classes_hash = compute_text_sha256(classes_path)
    if classes_hash != EXPECTED_FILES["classes"]["sha256"]:
        print(f"[FAIL] classes.json SHA256 mismatch.\n  Actual:   {classes_hash}\n  Expected: {EXPECTED_FILES['classes']['sha256']}")
        return False
    print(f"[PASS] classes.json verified: {len(classes)} classes (SHA256 ok).")

    # 2. Check solutions.json
    solutions_path = EXPECTED_FILES["solutions"]["path"]
    if not os.path.exists(solutions_path):
        print(f"[FAIL] Missing solutions.json at {solutions_path}")
        return False

    with open(solutions_path, "r", encoding="utf-8") as f:
        solutions = json.load(f)
    solutions_hash = compute_text_sha256(solutions_path)
    if solutions_hash != EXPECTED_FILES["solutions"]["sha256"]:
        print(f"[FAIL] solutions.json SHA256 mismatch.\n  Actual:   {solutions_hash}\n  Expected: {EXPECTED_FILES['solutions']['sha256']}")
        return False
    print(f"[PASS] solutions.json verified: {len(solutions)} solution mappings (SHA256 ok).")

    # 3. Check crop_sense_model.pth
    model_path = EXPECTED_FILES["model"]["path"]
    if not os.path.exists(model_path):
        print(f"\n[CRITICAL ERROR] Missing model checkpoint at: {model_path}")
        print("Model file is excluded by .gitignore and must be provisioned.")
        print("Provision via MODEL_WEIGHTS_URL environment variable or stage the 134-class checkpoint.")
        print("Target placement: backend/crop_sense_model.pth\n")
        return False

    file_size = os.path.getsize(model_path)
    if not (EXPECTED_FILES["model"]["min_size"] <= file_size <= EXPECTED_FILES["model"]["max_size"]):
        print(f"[FAIL] Model file size abnormal: {file_size} bytes (expected ~9.8 MB).")
        return False

    actual_hash = compute_sha256(model_path)
    expected_hash = EXPECTED_FILES["model"]["sha256"]
    if actual_hash != expected_hash:
        print(f"[FAIL] Checkpoint SHA256 mismatch.\n  Actual:   {actual_hash}\n  Expected: {expected_hash}")
        return False

    print(f"[PASS] Checkpoint SHA256 verified: {actual_hash[:16]}...")

    # 4. Test PyTorch Loading
    try:
        device = torch.device("cpu")
        model = models.mobilenet_v2(weights=None)
        model.classifier[1] = nn.Linear(model.last_channel, len(classes))
        state_dict = torch.load(model_path, map_location=device)
        model.load_state_dict(state_dict)
        model.eval()

        # Dummy inference
        dummy_input = torch.zeros(1, 3, 224, 224)
        with torch.no_grad():
            output = model(dummy_input)

        if output.shape != (1, len(classes)):
            print(f"[FAIL] Output shape mismatch: {output.shape} (expected (1, {len(classes)}))")
            return False

        print(f"[PASS] Model loaded and validated successfully: {output.shape[1]} output logits.")
        print("=" * 70)
        print("ALL MODEL ARTIFACT CHECKS PASSED — READY FOR RUNTIME INFERENCE")
        print("=" * 70)
        return True
    except Exception as e:
        print(f"[FAIL] PyTorch model load failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = verify_artifacts()
    sys.exit(0 if success else 1)
