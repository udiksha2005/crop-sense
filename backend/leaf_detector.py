# Leaf detector module
# Note: Generic COCO object detectors (e.g. yolov8n.pt) must not be used to crop crop leaf images
# as they lack plant pathology/leaf detection capabilities.
# This function acts as a safe pass-through preserving the image bytes.

def detect_leaf(image_bytes: bytes) -> bytes:
    """
    Safely pass through the raw image bytes without incorrect generic object cropping.
    Preserves input bytes for downstream preprocessing and classification.
    """
    if not image_bytes:
        raise ValueError("Empty image bytes received for leaf detection.")
    return image_bytes