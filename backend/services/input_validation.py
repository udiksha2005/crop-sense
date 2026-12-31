"""
CropSense Input Suitability and Leaf Pre-Validation Module
=========================================================

Provides lightweight, memory-safe pre-flight checks on image bytes prior
to MobileNetV2 classification.

Designed for Render's 512 MB RAM ceiling using only Pillow and NumPy on a
downsampled 256px analysis copy (no OpenCV/MediaPipe dependency).

Checks:
1. Format validation and full decode integrity (empty, unsupported, corrupt).
2. Resolution, extreme aspect ratio, low-texture/blank, and synthetic noise checks.
3. True green foliar chromaticity (HSV green leaf hue + Excess Green, preventing
   warm beige walls, yellow indoor lighting, skin tones, bark, and non-green
   produce from passing via positive whole-image ExG alone).
4. Cross-tone YCbCr + HSV human skin dominance and center-framing checks to
   reject human faces/selfies (including outdoor selfies in front of foliage).
"""

from typing import Dict, Any
import io
from PIL import Image
import numpy as np

CLEAR_LEAF_MESSAGE = "Please upload a clear image of a crop leaf."
ANALYSIS_MAX_SIDE = 256


class ImageSuitabilityStatus:
    SUITABLE = "suitable"
    UNSUITABLE_FORMAT = "unsupported_format"
    CORRUPT_OR_UNREADABLE = "corrupt_or_unreadable"
    DEGRADED_OR_BLANK = "degraded_or_blank"
    NON_FOLIAR = "non_foliar"


def _compute_skin_and_foliar_metrics(arr: np.ndarray) -> Dict[str, Any]:
    """Compute cross-tone YCbCr/HSV skin and foliar spatial metrics on a small RGB float32 array."""
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    total = r + g + b + 1e-6
    g_ratio = float((g / total).mean())
    exg = float((2.0 * g - r - b).mean())
    exr = float((1.4 * r - g).mean())

    # HSV channels
    rn, gn, bn = r / 255.0, g / 255.0, b / 255.0
    cmax = np.maximum(np.maximum(rn, gn), bn)
    cmin = np.minimum(np.minimum(rn, gn), bn)
    delta = cmax - cmin

    hue = np.zeros_like(cmax)
    mask_r = (cmax == rn) & (delta > 1e-5)
    mask_g = (cmax == gn) & (delta > 1e-5)
    mask_b = (cmax == bn) & (delta > 1e-5)
    hue[mask_r] = (60.0 * ((gn[mask_r] - bn[mask_r]) / delta[mask_r]) + 360.0) % 360.0
    hue[mask_g] = (60.0 * ((bn[mask_g] - rn[mask_g]) / delta[mask_g]) + 120.0) % 360.0
    hue[mask_b] = (60.0 * ((rn[mask_b] - gn[mask_b]) / delta[mask_b]) + 240.0) % 360.0

    sat = np.where(cmax > 1e-5, delta / (cmax + 1e-6), 0.0)
    mean_saturation = float(sat.mean())
    mean_value = float(cmax.mean())

    # Legacy broad foliar hue metric (kept in metadata for telemetry compatibility)
    foliar_hue_mask = (hue >= 35.0) & (hue <= 150.0) & (delta > 0.1) & (cmax > 0.15)
    foliar_hue_ratio = float(foliar_hue_mask.mean())

    # Strict true green leaf mask: excludes warm beige walls, yellow indoor lighting, skin, and bark
    green_mask = (hue >= 45.0) & (hue <= 165.0) & (sat > 0.14) & (cmax > 0.12) & (g > r)
    green_ratio = float(green_mask.mean())

    # Cross-tone human skin mask (BT.601 YCbCr locus with chrominance saturation guard
    # to avoid flagging neutral gray/taupe studio backgrounds as skin)
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
    skin_mask = (
        (y > 35.0)
        & (cb >= 77.0)
        & (cb <= 127.0)
        & (cr >= 133.0)
        & (cr <= 173.0)
        & (sat >= 0.18)
        & ((r - b) >= 15.0)
    )
    skin_ratio = float(skin_mask.mean())

    # Spatial framing: center 60%x60% box vs surrounding border
    h, w = arr.shape[:2]
    y0, y1 = int(h * 0.2), max(int(h * 0.2) + 1, int(h * 0.8))
    x0, x1 = int(w * 0.2), max(int(w * 0.2) + 1, int(w * 0.8))

    center_mask = np.zeros((h, w), dtype=bool)
    center_mask[y0:y1, x0:x1] = True
    border_mask = ~center_mask

    center_green_ratio = float(green_mask[center_mask].mean())
    border_green_ratio = float(green_mask[border_mask].mean()) if border_mask.any() else 0.0
    center_skin_ratio = float(skin_mask[center_mask].mean())

    return {
        "exg": round(exg, 2),
        "exr": round(exr, 2),
        "g_ratio": round(g_ratio, 3),
        "foliar_hue_ratio": round(foliar_hue_ratio, 3),
        "green_ratio": round(green_ratio, 3),
        "center_green_ratio": round(center_green_ratio, 3),
        "border_green_ratio": round(border_green_ratio, 3),
        "skin_ratio": round(skin_ratio, 3),
        "center_skin_ratio": round(center_skin_ratio, 3),
        "mean_saturation": round(mean_saturation, 3),
        "mean_value": round(mean_value, 3),
    }


def validate_image_suitability(image_bytes: bytes) -> Dict[str, Any]:
    """
    Evaluate an uploaded image's suitability for foliar crop disease classification.

    Returns a dict with:
    - is_suitable: bool
    - status: str (from ImageSuitabilityStatus)
    - reason: str (human-readable explanation)
    - metadata: dict of visual metrics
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

        # Re-open after verify() and record original dimensions
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        w, h = img.size
    except Exception as e:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.CORRUPT_OR_UNREADABLE,
            "reason": f"Image file is corrupt, unreadable, or not a valid image: {str(e)}",
            "metadata": {}
        }

    # 2. Geometry & Degeneracy Checks
    if w < 32 or h < 32:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": CLEAR_LEAF_MESSAGE,
            "metadata": {"width": w, "height": h}
        }

    aspect_ratio = max(w, h) / min(w, h)
    if aspect_ratio > 20.0:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": CLEAR_LEAF_MESSAGE,
            "metadata": {"width": w, "height": h, "aspect_ratio": round(aspect_ratio, 2)}
        }

    # Downsample BEFORE float32 NumPy conversion so even large phone photos stay <2 MB RAM
    img.thumbnail((ANALYSIS_MAX_SIDE, ANALYSIS_MAX_SIDE), Image.Resampling.BILINEAR)
    arr = np.asarray(img, dtype=np.float32)

    # 3. Statistical Variance Check (blank, solid color, zero-contrast inputs)
    rgb_std = float(arr.std(axis=(0, 1)).mean())
    if rgb_std < 8.0:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": CLEAR_LEAF_MESSAGE,
            "metadata": {"width": w, "height": h, "rgb_std": round(rgb_std, 2)}
        }

    # 3b. High-Frequency Noise Check (synthetic noise / digital static)
    diff_h = float(np.abs(arr[:, 1:, :] - arr[:, :-1, :]).mean())
    diff_v = float(np.abs(arr[1:, :, :] - arr[:-1, :, :]).mean())
    noise_ratio = (diff_h + diff_v) / (2.0 * rgb_std + 1e-6)
    if noise_ratio > 0.8:
        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.DEGRADED_OR_BLANK,
            "reason": CLEAR_LEAF_MESSAGE,
            "metadata": {
                "width": w,
                "height": h,
                "rgb_std": round(rgb_std, 2),
                "noise_ratio": round(noise_ratio, 2)
            }
        }

    # 4. Foliar Chromaticity + Cross-Tone Human Skin / Face Rejection
    metrics = _compute_skin_and_foliar_metrics(arr)
    metadata = {
        "width": w,
        "height": h,
        "rgb_std": round(rgb_std, 2),
        "noise_ratio": round(noise_ratio, 2),
        **metrics,
    }

    exg = metrics["exg"]
    g_ratio = metrics["g_ratio"]
    green_ratio = metrics["green_ratio"]
    center_green = metrics["center_green_ratio"]
    border_green = metrics["border_green_ratio"]
    skin_ratio = metrics["skin_ratio"]
    center_skin = metrics["center_skin_ratio"]

    # Rule A: Insufficient excess green overall
    low_exg = exg <= 0.0 or (exg < 5.0 and g_ratio < 0.33)

    # Rule B: Insufficient true foliar green pixels (blocks warm beige walls,
    # indoor selfies, grayscale faces, corn ears, bananas, lemons, pears, bark, tools)
    insufficient_foliage = green_ratio < 0.08 or center_green < 0.10

    # Rule C: Human face / skin-dominated image (blocks close-ups and outdoor selfies
    # even when green trees, grass, or green clothing appear in the frame)
    skin_dominated = (
        (center_skin >= 0.25 and center_skin > center_green * 1.4)
        or (skin_ratio >= 0.28 and green_ratio < 0.20)
        or (center_skin >= 0.45 and center_green < 0.28 and center_skin > center_green * 1.9)
    )

    # Rule D: Non-foliar center framed by green background (shadowed/dark-lit selfie
    # or indoor/outdoor object centered against plants/lawn)
    green_framed_non_leaf = (
        border_green > 0.25
        and center_green < border_green * 0.45
        and center_green < 0.20
    )

    if low_exg or insufficient_foliage or skin_dominated or green_framed_non_leaf:
        if skin_dominated:
            reject_tag = "possible_face_or_skin_dominated"
        elif green_framed_non_leaf:
            reject_tag = "non_foliar_center_with_green_background"
        elif insufficient_foliage:
            reject_tag = "insufficient_true_foliar_green"
        else:
            reject_tag = "low_excess_green"
        metadata["rejection_rule"] = reject_tag

        return {
            "is_suitable": False,
            "status": ImageSuitabilityStatus.NON_FOLIAR,
            "reason": CLEAR_LEAF_MESSAGE,
            "metadata": metadata,
        }

    return {
        "is_suitable": True,
        "status": ImageSuitabilityStatus.SUITABLE,
        "reason": "Image passed preliminary suitability checks.",
        "metadata": metadata,
    }
