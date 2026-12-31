import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
import io
import json
import os

# Always resolve paths relative to this file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Device (CPU for laptop)
device = torch.device("cpu")

# Load class names
with open(os.path.join(BASE_DIR, "classes.json"), "r") as f:
    classes = json.load(f)

# Load model architecture
model = models.mobilenet_v2(weights=None)
model.classifier[1] = nn.Linear(model.last_channel, len(classes))

# Load trained weights
model.load_state_dict(
    torch.load(os.path.join(BASE_DIR, "crop_sense_model.pth"), map_location=device)
)

model.to(device)
model.eval()

# Image transform matching historical model training pipeline
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
])
# 26 Verified equivalent duplicate alias pairs in classes.json.
# Both entries represent identical crop pathology conditions resulting from historical dataset merges.
# Format: (alias_variant, canonical_representative)
VERIFIED_EQUIVALENT_PAIRS = [
    # Corn (4 pairs)
    ("Corn___Common_Rust", "Corn__common_rust"),
    ("Corn___Gray_Leaf_Spot", "Corn__gray_leaf_spot"),
    ("Corn___Healthy", "Corn__healthy"),
    ("Corn___Northern_Leaf_Blight", "Corn__northern_leaf_blight"),
    # Pepper bell (2 pairs)
    ("Pepper__bell___Bacterial_spot", "Pepper_bell__bacterial_spot"),
    ("Pepper__bell___healthy", "Pepper_bell__healthy"),
    # Potato (2 pairs)
    ("Potato___Early_blight", "Potato__early_blight"),
    ("Potato___Late_Blight", "Potato__late_blight"),
    # Rice (4 pairs)
    ("Rice___Brown_Spot", "Rice__brown_spot"),
    ("Rice___Healthy", "Rice__healthy"),
    ("Rice___Leaf_Blast", "Rice__leaf_blast"),
    ("Rice___Neck_Blast", "Rice__neck_blast"),
    # Sugarcane (2 pairs)
    ("Sugarcane_Healthy", "Sugarcane__healthy"),
    ("Sugarcane_Red_Rot", "Sugarcane__red_rot"),
    # Tomato (9 pairs)
    ("Tomato_Bacterial_spot", "Tomato__bacterial_spot"),
    ("Tomato_Early_blight", "Tomato__early_blight"),
    ("Tomato_Late_blight", "Tomato__late_blight"),
    ("Tomato_Leaf_Mold", "Tomato__leaf_mold"),
    ("Tomato_Septoria_leaf_spot", "Tomato__septoria_leaf_spot"),
    ("Tomato_Spider_mites_Two_spotted_spider_mite", "Tomato__spider_mites_(two_spotted_spider_mite)"),
    ("Tomato__Tomato_YellowLeaf__Curl_Virus", "Tomato__yellow_leaf_curl_virus"),
    ("Tomato__Tomato_mosaic_virus", "Tomato__mosaic_virus"),
    ("Tomato_healthy", "Tomato__healthy"),
    # Wheat (3 pairs)
    ("Wheat___Brown_Rust", "Wheat__brown_rust"),
    ("Wheat___Healthy", "Wheat__healthy"),
    ("Wheat___Yellow_Rust", "Wheat__yellow_rust"),
]

# Build canonical mapping: maps any alias to its canonical group representative
ALIAS_TO_CANONICAL_MAP = {}
for alias_a, canonical in VERIFIED_EQUIVALENT_PAIRS:
    ALIAS_TO_CANONICAL_MAP[alias_a] = canonical
    ALIAS_TO_CANONICAL_MAP[canonical] = canonical


def predict_local(image_bytes: bytes):
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image = transform(image).unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(image)

    probabilities = torch.softmax(outputs, dim=1)[0]

    healthy_prob = 0.0
    diseased_prob = 0.0

    # Aggregate probabilities across equivalent duplicate alias classes
    agg_probabilities = {}

    for i in range(len(classes)):
        label = classes[i]
        prob = probabilities[i].item() * 100

        if "healthy" in label.lower():
            healthy_prob += prob
        else:
            diseased_prob += prob

        canonical_label = ALIAS_TO_CANONICAL_MAP.get(label, label)
        agg_probabilities[canonical_label] = agg_probabilities.get(canonical_label, 0.0) + prob

    # Sort unique semantic groups by aggregated probability descending
    sorted_predictions = sorted(agg_probabilities.items(), key=lambda x: x[1], reverse=True)

    top_predictions = []
    for label, conf in sorted_predictions[:3]:
        top_predictions.append({
            "label": label,
            "confidence": round(conf, 2)
        })

    best_prediction = top_predictions[0]

    return {
        "label": best_prediction["label"],
        "confidence": best_prediction["confidence"],
        "top_predictions": top_predictions,
        "healthy_probability": round(healthy_prob, 2),
        "diseased_probability": round(diseased_prob, 2)
    }