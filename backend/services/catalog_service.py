"""
Supported Crops & Diseases Catalog Service
==========================================

Dynamically builds a read-only catalog of supported crops, canonical conditions,
and grouped duplicate aliases directly from backend/classes.json and the active
VERIFIED_EQUIVALENT_PAIRS mapping in backend/model_loader.py.

Never hardcodes unsupported crops or modifies model weights, thresholds, or aliases.
"""

from collections import defaultdict
from functools import lru_cache
from typing import Dict, Any, List

from backend.model_loader import classes, VERIFIED_EQUIVALENT_PAIRS, ALIAS_TO_CANONICAL_MAP

# Display-only normalization for known dataset spelling variants.
# Does NOT alter model class labels or ALIAS_TO_CANONICAL_MAP.
DISPLAY_CROP_NORMALIZATION = {
    "Gauva": "Guava",
    "Bellpepper": "Pepper bell",
}

CATALOG_DISCLAIMER = (
    "Preliminary screening only — model coverage is strictly limited to these 134 trained "
    "classes (108 canonical conditions across 27 crop categories). Some labels represent "
    "post-harvest produce (Healthy/Rotten) rather than leaves, and the model does not claim "
    "universal accuracy across all crops, lighting conditions, or field diseases."
)


def _parse_crop_and_condition(label: str) -> tuple[str, str]:
    """Split a raw/canonical model label into readable crop and condition names."""
    if "___" in label:
        crop, condition = label.split("___", 1)
    elif "__" in label:
        crop, condition = label.split("__", 1)
    elif "_" in label:
        crop, condition = label.split("_", 1)
    else:
        crop, condition = label, "Unknown"
    crop_clean = crop.replace("_", " ").strip()
    crop_display = DISPLAY_CROP_NORMALIZATION.get(crop_clean, crop_clean)
    condition_clean = condition.replace("_", " ").strip()
    return crop_display, condition_clean


@lru_cache(maxsize=1)
def build_supported_crops_catalog() -> Dict[str, Any]:
    """Build and cache the exact supported crops & diseases catalog."""
    raw_by_canonical: Dict[str, List[str]] = defaultdict(list)
    for raw_label in classes:
        canonical = ALIAS_TO_CANONICAL_MAP.get(raw_label, raw_label)
        raw_by_canonical[canonical].append(raw_label)

    crops_map: Dict[str, Dict[str, Any]] = {}
    for canonical_label in sorted(raw_by_canonical.keys()):
        raw_labels = sorted(raw_by_canonical[canonical_label])
        crop_name, condition_name = _parse_crop_and_condition(canonical_label)
        aliases = [lbl for lbl in raw_labels if lbl != canonical_label]

        entry = crops_map.setdefault(
            crop_name,
            {
                "crop": crop_name,
                "canonical_count": 0,
                "raw_count": 0,
                "conditions": [],
            },
        )
        entry["conditions"].append(
            {
                "canonical_label": canonical_label,
                "condition": condition_name,
                "is_healthy": "healthy" in canonical_label.lower(),
                "is_rotten": "rotten" in canonical_label.lower(),
                "aliases": aliases,
                "raw_labels": raw_labels,
            }
        )
        entry["canonical_count"] += 1
        entry["raw_count"] += len(raw_labels)

    crops_list = sorted(crops_map.values(), key=lambda c: c["crop"].lower())
    for crop_entry in crops_list:
        crop_entry["conditions"].sort(
            key=lambda item: (0 if item["is_healthy"] else (2 if item["is_rotten"] else 1), item["condition"].lower())
        )

    return {
        "raw_class_count": len(classes),
        "canonical_class_count": len(raw_by_canonical),
        "duplicate_alias_pairs_count": len(VERIFIED_EQUIVALENT_PAIRS),
        "crop_count": len(crops_list),
        "disclaimer": CATALOG_DISCLAIMER,
        "crops": crops_list,
    }
