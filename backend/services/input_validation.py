"""
CropSense Input Suitability and Leaf Pre-Validation Module
=========================================================

Provides lightweight, conservative pre-flight checks on image bytes prior
to classification.

Distinguishes between:
1. Clearly invalid files or unsupported formats (empty, non-image, unhandled formats).
2. Unreadable or severely degraded images (corrupted decode, degenerate dimensions,
   extreme aspect ratios, uniform/blank textures).
3. Images that are probably not suitable leaf photographs (non-vegetative scenes,
   urban objects, bare soil/rotting produce lacking foliar chromaticity).
4. Images suitable for attempting disease classification.

Note on Limitations:
This heuristic validation does NOT constitute a full deep-learning leaf detector or
semantic segmentation model. It is a conservative pre-filtering safeguard to prevent
blatantly out-of-domain and non-foliar inputs from triggering unwarranted disease
diagnoses and pesticide recommendations.
"""

from typing import Dict, Any
import io
from PIL import Image
import numpy as np


class ImageSuitabilityStatus:
    SUITABLE = "suitable"
    UNSUITABLE_FORMAT = "unsupported_format"
    CORRUPT_OR_UNREADABLE = "corrupt_or_unreadable"
    DEGRADED_OR_BLANK = "degraded_or_blank"
    NON_FOLIAR = "non_foliar"


def validate_image_suitability(image_bytes: bytes) -> Dict[str, Any]:
    """
    Evaluate an uploaded image's suitability for foliar crop disease classification.

    Returns a dict with:
    - is_suitable: bool
    - status: str (from ImageSuitabilityStatus)
    - reason: str (human-readable explanation)
    - metadata: dict of visual metrics (dimensions, std, chromaticity)
    """
    if not image_bytes or len(image_bytes) == 0:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.UNSUITABLE_FORMAT,
            "reason": "Uploaded file is empty.",
            "metadata": {}
        }

    # 1. Decode Check & Format Validation
    try:
        img_buffer = io.BytesIO(image_bytes)
        img = Image.open(img_buffer)
        img_format = img.format.upper() if img.format else "UNKNOWN"
        allowed_formats = {"JPEG", "JPG", "PNG", "WEBP", "BMP", "TIFF", "MPO"}
        if img_format not in allowed_formats:
            return {
                "is_suitable": False,
                "status": ImageSuitabilityStatus.UNSUITABLE_FORMAT,
                "reason": f"Unsupported image format: {img_format}. Supported formats are JPEG, PNG, and WEBP.",
                "metadata": {"format": img_format}
            }

        # Verify complete image can be read (catches truncated/corrupted bytes)
        img.verify()

        # Re-open after verify() (verify can invalidate the PIL image object)
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as e:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.CORRUPT_OR_UNREADABLE,
            "reason": f"Image file is corrupt, unreadable, or not a valid image: {str(e)}",
            "metadata": {}
        }

    w, h = img.size

    # 2. Geometry & Degeneracy Checks
    if w < 32 or h < 32:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": f"Image resolution ({w}x{h}) is too low for disease identification. Minimum size is 32x32 pixels.",
            "metadata": {"width": w, "height": h}
        }

    aspect_ratio = max(w, h) / min(w, h)
    if aspect_ratio > 20.0:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": f"Image has an extreme aspect ratio ({w}x{h}) and cannot be reliably analyzed.",
            "metadata": {"width": w, "height": h, "aspect_ratio": round(aspect_ratio, 2)}
        }

    # 3. Statistical Variance Check (Catches blank, synthetic solid, or zero-contrast inputs)
    arr = np.array(img, dtype=np.float32)
    rgb_std = float(arr.std(axis=(0, 1)).mean())
    if rgb_std < 8.0:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": "Image has insufficient visual texture or appears to be a blank or solid color.",
            "metadata": {"width": w, "height": h, "rgb_std": round(rgb_std, 2)}
        }

    # 3b. High-Frequency Noise Check (catches synthetic noise / digital static)
    diff_h = float(np.abs(arr[:, 1:, :] - arr[:, :-1, :]).mean())
    diff_v = float(np.abs(arr[1:, :, :] - arr[:-1, :, :]).mean())
    noise_ratio = (diff_h + diff_v) / (2.0 * rgb_std + 1e-6)
    if noise_ratio > 0.8:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": "Image has excessive high-frequency noise or appears to be synthetic digital static.",
            "metadata": {
                "width": w,
                "height": h,
                "rgb_std": round(rgb_std, 2),
                "noise_ratio": round(noise_ratio, 2)
            }
        }

    # 4. Foliar Chromaticity & Spectral Features
    # Green leaves (even diseased leaves with chlorosis/necrosis) exhibit characteristic positive excess green
    # (ExG = 2G - R - B > 0). Non-foliar scenes, urban scenes, human clothing/skin, dark soil, rotten produce,
    # and rubber equipment lacking dominant green foliage have ExG <= 0 or degraded green ratios.
    # Note on Remaining Limitations:
    # Color metrics alone (ExG, ExR, HSV) do NOT guarantee botanical leaf identity or solve semantic segmentation.
    # Green non-crop objects (weeds, green fruits, green lawn) share foliar chromaticity.
    # Downstream fail-closed chemical gating ensures chemical advice is never unlocked unless all strict criteria pass.
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    total = r + g + b + 1e-6
    g_ratio = float((g / total).mean())
    exg = float((2 * g - r - b).mean())
    # Agronomic Excess Red index (ExR = 1.4*R - G)
    exr = float((1.4 * r - g).mean())

    # Complementary HSV foliar metrics (subsampled to ~256x256 for sub-5ms performance)
    sy = max(1, arr.shape[0] // 256)
    sx = max(1, arr.shape[1] // 256)
    sub = arr[::sy, ::sx, :]
    r_n, g_n, b_n = sub[:, :, 0] / 255.0, sub[:, :, 1] / 255.0, sub[:, :, 2] / 255.0
    cmax = np.maximum(np.maximum(r_n, g_n), b_n)
    cmin = np.minimum(np.minimum(r_n, g_n), b_n)
    delta = cmax - cmin

    hue = np.zeros_like(cmax)
    mask_r = (cmax == r_n) & (delta > 1e-5)
    mask_g = (cmax == g_n) & (delta > 1e-5)
    mask_b = (cmax == b_n) & (delta > 1e-5)
    hue[mask_r] = (60 * ((g_n[mask_r] - b_n[mask_r]) / delta[mask_r]) + 360) % 360
    hue[mask_g] = (60 * ((b_n[mask_g] - r_n[mask_g]) / delta[mask_g]) + 120) % 360
    hue[mask_b] = (60 * ((r_n[mask_b] - g_n[mask_b]) / delta[mask_b]) + 240) % 360

    # Foliar hue window: 35 to 150 degrees (yellow-green to rich foliage green)
    foliar_hue_mask = (hue >= 35) & (hue <= 150) & (delta > 0.1) & (cmax > 0.15)
    foliar_hue_ratio = float(foliar_hue_mask.mean())
    mean_saturation = float(np.where(cmax > 0, delta / (cmax + 1e-6), 0).mean())
    mean_value = float(cmax.mean())

    if exg <= 0.0 or (exg < 5.0 and g_ratio < 0.33):
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.NON_FOLIAR,
            "reason": (
                "The uploaded image does not appear to contain crop leaf foliage. "
                "Please photograph a single fresh crop leaf in natural daylight."
            ),
            "metadata": {
                "width": w,
                "height": h,
                "rgb_std": round(rgb_std, 2),
                "noise_ratio": round(noise_ratio, 2),
                "exg": round(exg, 2),
                "exr": round(exr, 2),
                "g_ratio": round(g_ratio, 3),
                "foliar_hue_ratio": round(foliar_hue_ratio, 3),
                "mean_saturation": round(mean_saturation, 3),
                "mean_value": round(mean_value, 3)
            }
        }

    return {
        "is_suitable": True,
        "status": ImageSuitabilityStatus.SUITABLE,
        "reason": "Image passed preliminary suitability checks.",
        "metadata": {
            "width": w,
            "height": h,
            "rgb_std": round(rgb_std, 2),
            "noise_ratio": round(noise_ratio, 2),
            "exg": round(exg, 2),
            "exr": round(exr, 2),
            "g_ratio": round(g_ratio, 3),
            "foliar_hue_ratio": round(foliar_hue_ratio, 3),
            "mean_saturation": round(mean_saturation, 3),
            "mean_value": round(mean_value, 3)
        }
    }
