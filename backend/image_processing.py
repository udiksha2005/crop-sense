from PIL import Image
import io

TARGET_SIZE = 224


def preprocess_image(image_bytes: bytes) -> bytes:
    """
    Preprocess image for the AI model.

    Steps:
    1. Convert to RGB
    2. Resize directly to 224x224 matching training pipeline
    3. Return processed image as PNG bytes
    """

    try:
        # Load image from uploaded bytes
        image = Image.open(io.BytesIO(image_bytes))

        # Convert to RGB (important for model)
        image = image.convert("RGB")

        # Direct 224x224 resize matching training pipeline (BILINEAR)
        new_image = image.resize((TARGET_SIZE, TARGET_SIZE), Image.Resampling.BILINEAR)

        # Convert back to bytes
        buffer = io.BytesIO()
        new_image.save(buffer, format="PNG")
        buffer.seek(0)

        return buffer.getvalue()

    except Exception as e:
        raise ValueError(f"Image preprocessing failed: {e}")                                                                                                                               