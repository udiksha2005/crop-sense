"""
Model Provisioning and Verification Regression Tests
===================================================
Verifies:
1. validate_checkpoint_integrity succeeds on the genuine 134-class model.
2. validate_checkpoint_integrity fails on truncated, non-existent, or hash-mismatched files.
3. validate_checkpoint_integrity fails on PyTorch state dicts with mismatched output shapes.
4. provision_weights preserves local valid checkpoints and rejects invalid downloads.
5. verify_artifacts strictly enforces SHA-256 and (134, 1280) shape checks.
"""

import os
import unittest
import tempfile
import torch
import torch.nn as nn

from backend.utils.download_weights import (
    validate_checkpoint_integrity,
    provision_weights,
    compute_sha256,
    TARGET_FILE,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
    EXPECTED_CLASSES_COUNT,
)
from backend.utils.verify_model_artifact import verify_artifacts


class ModelProvisioningTests(unittest.TestCase):

    def test_01_genuine_checkpoint_validation(self):
        """Genuine local checkpoint passes full cryptographic and architectural checks."""
        self.assertTrue(os.path.exists(TARGET_FILE), f"Production checkpoint missing at {TARGET_FILE}")
        is_valid, msg = validate_checkpoint_integrity(TARGET_FILE)
        self.assertTrue(is_valid, f"Genuine checkpoint failed validation: {msg}")
        self.assertEqual(os.path.getsize(TARGET_FILE), EXPECTED_SIZE)
        self.assertEqual(compute_sha256(TARGET_FILE), EXPECTED_SHA256)

    def test_02_nonexistent_file_fails(self):
        """Missing file fails validation cleanly without raising uncaught exceptions."""
        is_valid, msg = validate_checkpoint_integrity("nonexistent_model.pth")
        self.assertFalse(is_valid)
        self.assertIn("does not exist", msg)

    def test_03_corrupt_size_fails(self):
        """Files with incorrect sizes fail validation before loading."""
        with tempfile.NamedTemporaryFile(suffix=".pth", delete=False) as f:
            f.write(b"corrupt payload of small size")
            tmp_name = f.name

        try:
            is_valid, msg = validate_checkpoint_integrity(tmp_name)
            self.assertFalse(is_valid)
            self.assertIn("Size mismatch", msg)
        finally:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)

    def test_04_shape_mismatch_fails_safely(self):
        """A checkpoint with incorrect output shape (e.g., 15 classes) fails validation."""
        mock_sd = {
            "classifier.1.weight": torch.zeros(15, 1280),
            "classifier.1.bias": torch.zeros(15),
        }
        with tempfile.NamedTemporaryFile(suffix=".pth", delete=False) as f:
            tmp_name = f.name
            torch.save(mock_sd, tmp_name)

        try:
            is_valid, msg = validate_checkpoint_integrity(tmp_name)
            self.assertFalse(is_valid)
            self.assertTrue("Size mismatch" in msg or "SHA-256 mismatch" in msg)
        finally:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)

    def test_04b_explicit_shape_mismatch_detection(self):
        """When size and hash match expected constants, shape mismatch is specifically caught."""
        import backend.utils.download_weights as dw
        mock_sd = {
            "classifier.1.weight": torch.zeros(15, 1280),
            "classifier.1.bias": torch.zeros(15),
        }
        with tempfile.NamedTemporaryFile(suffix=".pth", delete=False) as f:
            tmp_name = f.name
            torch.save(mock_sd, tmp_name)

        orig_size = dw.EXPECTED_SIZE
        orig_hash = dw.EXPECTED_SHA256
        try:
            dw.EXPECTED_SIZE = os.path.getsize(tmp_name)
            dw.EXPECTED_SHA256 = dw.compute_sha256(tmp_name)

            is_valid, msg = dw.validate_checkpoint_integrity(tmp_name)
            self.assertFalse(is_valid)
            self.assertIn("Classifier shape mismatch", msg)
        finally:
            dw.EXPECTED_SIZE = orig_size
            dw.EXPECTED_SHA256 = orig_hash
            if os.path.exists(tmp_name):
                os.remove(tmp_name)

    def test_05_provision_weights_preserves_local_checkpoint(self):
        """provision_weights returns True and keeps existing valid checkpoint without downloading."""
        self.assertTrue(provision_weights())

    def test_06_missing_url_fails_safely_when_model_absent(self):
        """When target model is absent and MODEL_WEIGHTS_URL is empty, provisioning fails fast."""
        import backend.utils.download_weights as dw
        original_target = dw.TARGET_FILE
        try:
            dw.TARGET_FILE = os.path.join(tempfile.gettempdir(), "test_missing_model.pth")
            old_url = os.environ.get("MODEL_WEIGHTS_URL")
            if "MODEL_WEIGHTS_URL" in os.environ:
                del os.environ["MODEL_WEIGHTS_URL"]

            result = dw.provision_weights()
            self.assertFalse(result, "provision_weights must fail when checkpoint is missing and URL is empty")
        finally:
            dw.TARGET_FILE = original_target
            if old_url is not None:
                os.environ["MODEL_WEIGHTS_URL"] = old_url

    def test_07_verify_artifacts_succeeds_on_production_tree(self):
        """verify_artifacts succeeds on the verified local production repository tree."""
        self.assertTrue(verify_artifacts())

    def test_08_atomic_safeguard_preserves_target_on_corrupt_download(self):
        """An invalid download staged into .download.tmp does not overwrite the target file."""
        import backend.utils.download_weights as dw
        from unittest.mock import patch

        temp_dir = tempfile.mkdtemp()
        dummy_target = os.path.join(temp_dir, "test_target.pth")
        original_target = dw.TARGET_FILE

        try:
            with open(dummy_target, "w") as f:
                f.write("ORIGINAL_VALID_CONTENT")

            dw.TARGET_FILE = dummy_target

            # Simulate download_to_staging writing corrupt bytes
            def mock_download(url, staging_path):
                with open(staging_path, "wb") as f:
                    f.write(b"CORRUPT_DOWNLOAD_BYTES")

            with patch.dict(os.environ, {"MODEL_WEIGHTS_URL": "https://example.com/mock_weights.pth"}):
                with patch("backend.utils.download_weights.download_to_staging", side_effect=mock_download):
                    success = dw.provision_weights()
                    self.assertFalse(success)

            # Target file must still have original content and temporary staging file must be removed
            with open(dummy_target, "r") as f:
                content = f.read()
            self.assertEqual(content, "ORIGINAL_VALID_CONTENT")
            self.assertFalse(os.path.exists(dummy_target + ".download.tmp"))
        finally:
            dw.TARGET_FILE = original_target
            if os.path.exists(dummy_target):
                os.remove(dummy_target)
            if os.path.exists(temp_dir):
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
