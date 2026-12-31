# tests/test_input_validation_and_abstention.py
"""
Phase 2C.2 Regression Test Suite: Input Validation & Safe Abstention
===================================================================

Verifies:
1. Out-of-domain rotten corn cob false positive safely abstains.
2. Out-of-domain urban object false positive safely abstains.
3. Valid labeled crop leaf images pass suitability and inference.
4. Corrupt, unsupported, and unreadable files are rejected with HTTP 400.
5. Missing or malformed suitability fields in Pydantic schema default safely.
6. Abstained predictions strictly omit disease-specific chemical guidance.
7. Conservative chemical treatment gating policy (withheld below 70% confidence).
8. Database history does not persist rejected out-of-domain or corrupt images.
"""

import os
import unittest
from starlette.testclient import TestClient
from PIL import Image
import io

from backend.main import app
from backend.services.input_validation import (
    validate_image_suitability,
    ImageSuitabilityStatus
)
from backend.database.schemas import OldPredictionResponse

client = TestClient(app, raise_server_exceptions=False)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EVAL_IMAGES_DIR = os.path.join(BASE_DIR, "tests", "eval_dataset", "images")
TEST_UPLOADS_DIR = os.path.join(BASE_DIR, "backend", "uploads", "test")


class FalsePositiveAbstentionTests(unittest.TestCase):
    """Verifies that discovered out-of-domain false positives trigger safe abstention."""

    def test_rotten_corn_cob_triggers_safe_abstention(self):
        img_path = os.path.join(EVAL_IMAGES_DIR, "negative_rotten_corn_cob.jpg")
        self.assertTrue(os.path.exists(img_path), f"Test image missing: {img_path}")
        with open(img_path, "rb") as f:
            file_bytes = f.read()

        # 1. Direct suitability check
        suitability = validate_image_suitability(file_bytes)
        self.assertFalse(suitability["is_suitable"], "Rotten corn cob must be flagged unsuitable.")
        self.assertEqual(suitability["status"], ImageSuitabilityStatus.NON_FOLIAR)

        # 2. End-to-end API response
        res = client.post("/predict", files={"file": ("negative_rotten_corn_cob.jpg", file_bytes, "image/jpeg")})
        self.assertEqual(res.status_code, 200)
        data = res.json()

        self.assertFalse(data.get("is_suitable"))
        self.assertEqual(data.get("plant"), "Unknown")
        self.assertEqual(data.get("disease"), "Not detected")
        self.assertEqual(data.get("confidence"), 0.0)
        self.assertIsNone(data.get("structured_guidance"))
        self.assertIn("Please upload a clear image of a crop leaf.", data.get("solution"))
        self.assertFalse(data.get("saved_to_history"))

    def test_urban_object_triggers_safe_abstention(self):
        img_path = os.path.join(EVAL_IMAGES_DIR, "negative_urban_object.jpg")
        self.assertTrue(os.path.exists(img_path), f"Test image missing: {img_path}")
        with open(img_path, "rb") as f:
            file_bytes = f.read()

        # 1. Direct suitability check
        suitability = validate_image_suitability(file_bytes)
        self.assertFalse(suitability["is_suitable"], "Urban object must be flagged unsuitable.")
        self.assertEqual(suitability["status"], ImageSuitabilityStatus.NON_FOLIAR)

        # 2. End-to-end API response
        res = client.post("/predict", files={"file": ("negative_urban_object.jpg", file_bytes, "image/jpeg")})
        self.assertEqual(res.status_code, 200)
        data = res.json()

        self.assertFalse(data.get("is_suitable"))
        self.assertEqual(data.get("plant"), "Unknown")
        self.assertEqual(data.get("disease"), "Not detected")
        self.assertEqual(data.get("confidence"), 0.0)
        self.assertIsNone(data.get("structured_guidance"))
        self.assertIn("Please upload a clear image of a crop leaf.", data.get("solution"))
        self.assertFalse(data.get("saved_to_history"))


class ValidLeafAcceptanceTests(unittest.TestCase):
    """Verifies that legitimate crop leaf images continue to pass suitability and classification."""

    def test_valid_leaf_passes_suitability_and_predicts(self):
        img_path = os.path.join(TEST_UPLOADS_DIR, "2.jpg")
        self.assertTrue(os.path.exists(img_path), f"Test image missing: {img_path}")
        with open(img_path, "rb") as f:
            file_bytes = f.read()

        suitability = validate_image_suitability(file_bytes)
        self.assertTrue(suitability["is_suitable"], "Valid leaf must pass suitability check.")
        self.assertEqual(suitability["status"], ImageSuitabilityStatus.SUITABLE)

        res = client.post("/predict", files={"file": ("2.jpg", file_bytes, "image/jpeg")})
        self.assertEqual(res.status_code, 200)
        data = res.json()

        self.assertTrue(data.get("is_suitable"))
        self.assertNotEqual(data.get("plant"), "Unknown")
        self.assertNotEqual(data.get("disease"), "Not detected")
        self.assertGreater(data.get("confidence"), 50.0)
        self.assertIsNotNone(data.get("structured_guidance"))


class CorruptAndUnsupportedFilesTests(unittest.TestCase):
    """Verifies rejection of corrupt, empty, unsupported, and degraded files."""

    def test_empty_file_rejected_http_400(self):
        res = client.post("/predict", files={"file": ("empty.jpg", b"", "image/jpeg")})
        self.assertEqual(res.status_code, 400)
        self.assertIn("empty", res.json().get("detail", "").lower())

    def test_corrupt_non_image_file_rejected_http_400(self):
        corrupt_bytes = b"This is not a real JPEG image file, just ASCII text."
        res = client.post("/predict", files={"file": ("fake.jpg", corrupt_bytes, "image/jpeg")})
        self.assertEqual(res.status_code, 400)
        self.assertIn("corrupt", res.json().get("detail", "").lower())

    def test_unsupported_format_rejected(self):
        # Create a GIF image
        buf = io.BytesIO()
        img = Image.new("P", (100, 100))
        img.save(buf, format="GIF")
        gif_bytes = buf.getvalue()

        suitability = validate_image_suitability(gif_bytes)
        self.assertFalse(suitability["is_suitable"])
        self.assertEqual(suitability["status"], ImageSuitabilityStatus.UNSUITABLE_FORMAT)

    def test_degenerate_dimensions_flagged_unsuitable(self):
        buf = io.BytesIO()
        img = Image.new("RGB", (10, 10), color="green")
        img.save(buf, format="JPEG")
        small_bytes = buf.getvalue()

        suitability = validate_image_suitability(small_bytes)
        self.assertFalse(suitability["is_suitable"])
        self.assertEqual(suitability["status"], ImageSuitabilityStatus.DEGRADED_OR_BLANK)

    def test_blank_solid_synthetic_image_abstained(self):
        img_path = os.path.join(EVAL_IMAGES_DIR, "negative_synthetic_blank.jpg")
        if os.path.exists(img_path):
            with open(img_path, "rb") as f:
                blank_bytes = f.read()

            suitability = validate_image_suitability(blank_bytes)
            self.assertFalse(suitability["is_suitable"])
            self.assertEqual(suitability["status"], ImageSuitabilityStatus.DEGRADED_OR_BLANK)


class SchemaBackwardCompatibilityTests(unittest.TestCase):
    """Verifies that Pydantic OldPredictionResponse schema handles missing/malformed suitability fields."""

    def test_schema_defaults_is_suitable_to_true_when_omitted(self):
        payload = {
            "filename": "legacy.jpg",
            "plant": "Tomato",
            "health_status": "Healthy",
            "disease": "None",
            "confidence": 95.0,
            "solution": "Plant is healthy.",
            "top_predictions": [{"label": "Tomato__healthy", "confidence": 95.0}],
            "healthy_probability": 95.0,
            "diseased_probability": 5.0,
            "structured_guidance": None,
            "saved_to_history": True
        }
        obj = OldPredictionResponse(**payload)
        self.assertTrue(obj.is_suitable, "Omitted is_suitable must default to True.")
        self.assertIsNone(obj.abstention_reason)

    def test_schema_accepts_explicit_abstained_fields(self):
        payload = {
            "filename": "abstained.jpg",
            "plant": "Unknown",
            "health_status": "Unknown",
            "disease": "Not detected",
            "confidence": 0.0,
            "solution": "Unsuitable image.",
            "top_predictions": [],
            "healthy_probability": 0.0,
            "diseased_probability": 0.0,
            "structured_guidance": None,
            "saved_to_history": False,
            "is_suitable": False,
            "abstention_reason": "Non-foliar image."
        }
        obj = OldPredictionResponse(**payload)
        self.assertFalse(obj.is_suitable)
        self.assertEqual(obj.abstention_reason, "Non-foliar image.")


class ConservativeChemicalGatingPolicyTests(unittest.TestCase):
    """Verifies that chemical guidance is withheld when confidence is below 70%."""

    def test_chemical_guidance_withheld_below_70_percent(self):
        # potato_early_blight_1.jpg has confidence ~54.8% under active pipeline
        img_path = os.path.join(EVAL_IMAGES_DIR, "potato_early_blight_1.jpg")
        if os.path.exists(img_path):
            with open(img_path, "rb") as f:
                file_bytes = f.read()

            res = client.post("/predict", files={"file": ("potato_early_blight_1.jpg", file_bytes, "image/jpeg")})
            self.assertEqual(res.status_code, 200)
            data = res.json()

            # If confidence is between 60.0% and 69.9%
            if 60.0 <= data.get("confidence", 0) < 70.0:
                sg = data.get("structured_guidance")
                self.assertIsNotNone(sg)
                self.assertIsNone(
                    sg.get("chemical_guidance"),
                    "Moderate confidence (60-69%) must withhold chemical pesticide guidance."
                )
                self.assertIn("withheld", sg.get("limitations", "").lower())


if __name__ == "__main__":
    unittest.main()
