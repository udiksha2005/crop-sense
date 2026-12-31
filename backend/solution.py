# backend/solution.py
import json
import os
import re
import copy
import math
from typing import Optional, Dict, Any, List, Tuple

# Load solutions from solutions.json
SOLUTIONS_PATH = os.path.join(os.path.dirname(__file__), "solutions.json")

with open(SOLUTIONS_PATH, "r", encoding="utf-8") as f:
    SOLUTIONS = json.load(f)

FALLBACK_SOLUTION = "No solution available for this disease yet."

# Canonical normalized lookup table mapping (normalized_crop, normalized_disease)
# strictly to verified solutions.json keys.
CANONICAL_LOOKUP = {
    # Apple
    ("apple", "apple scab"): "Apple___Apple_scab",
    ("apple", "scab"): "Apple___Apple_scab",
    ("apple", "black rot"): "Apple___Black_rot",
    ("apple", "cedar apple rust"): "Apple___Cedar_apple_rust",
    ("apple", "rust"): "Apple___Cedar_apple_rust",

    # Blueberry
    ("blueberry", "healthy"): "Blueberry___healthy",

    # Cherry
    ("cherry", "powdery mildew"): "Cherry_(including_sour)___Powdery_mildew",

    # Chili
    ("chili", "leaf curl"): "Chili___Leaf_Curl",
    ("chili", "leaf spot"): "Chili___Leaf_Spot",
    ("chili", "whitefly"): "Chili___Whitefly",
    ("chili", "yellowish"): "Chili___Yellowish",

    # Corn
    ("corn", "cercospora leaf spot gray leaf spot"): "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    ("corn", "gray leaf spot"): "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    ("corn", "common rust"): "Corn_(maize)___Common_rust_",
    ("corn", "northern leaf blight"): "Corn_(maize)___Northern_Leaf_Blight",

    # Grape
    ("grape", "black rot"): "Grape___Black_rot",
    ("grape", "esca black measles"): "Grape___Esca_(Black_Measles)",
    ("grape", "black measles"): "Grape___Esca_(Black_Measles)",
    ("grape", "leaf blight isariopsis leaf spot"): "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",

    # Orange
    ("orange", "haunglongbing citrus greening"): "Orange___Haunglongbing_(Citrus_greening)",
    ("orange", "citrus greening"): "Orange___Haunglongbing_(Citrus_greening)",

    # Peach
    ("peach", "bacterial spot"): "Peach___Bacterial_spot",

    # Pepper bell
    ("pepper bell", "bacterial spot"): "Pepper,_bell___Bacterial_spot",

    # Potato
    ("potato", "early blight"): "Potato___Early_blight",
    ("potato", "late blight"): "Potato___Late_blight",

    # Raspberry
    ("raspberry", "healthy"): "Raspberry___healthy",

    # Rice
    ("rice", "brown spot"): "Rice___Brown_Spot",
    ("rice", "leaf blast"): "Rice___Leaf_Blast",
    ("rice", "neck blast"): "Rice___Neck_Blast",
    ("rice", "hispa"): "Rice___Hispa",

    # Soybean
    ("soybean", "healthy"): "Soybean___healthy",

    # Squash
    ("squash", "powdery mildew"): "Squash___Powdery_mildew",

    # Strawberry
    ("strawberry", "leaf scorch"): "Strawberry___Leaf_scorch",

    # Sugarcane
    ("sugarcane", "rust"): "Sugarcane___Rust",
    ("sugarcane", "bacterial blight"): "Sugarcane___Bacterial_Blight",
    ("sugarcane", "red stripe"): "Sugarcane___Red_Stripe",

    # Tomato
    ("tomato", "bacterial spot"): "Tomato___Bacterial_spot",
    ("tomato", "early blight"): "Tomato___Early_blight",
    ("tomato", "late blight"): "Tomato___Late_blight",
    ("tomato", "leaf mold"): "Tomato___Leaf_Mold",
    ("tomato", "septoria leaf spot"): "Tomato___Septoria_leaf_spot",
    ("tomato", "spider mites two spotted spider mite"): "Tomato___Spider_mites Two-spotted_spider_mite",
    ("tomato", "target spot"): "Tomato___Target_Spot",
    ("tomato", "tomato yellow leaf curl virus"): "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    ("tomato", "tomato mosaic virus"): "Tomato___Tomato_mosaic_virus",

    # Wheat
    ("wheat", "brown rust"): "Wheat___Brown_Rust",
    ("wheat", "yellow rust"): "Wheat___Yellow_Rust",
    ("wheat", "septoria"): "Wheat___Septoria",
}

# Verified crop aliases mapped to canonical crop name
CROP_ALIASES = {
    "apple": "apple",
    "blueberry": "blueberry",
    "cherry": "cherry",
    "cherry including sour": "cherry",
    "chili": "chili",
    "chilli": "chili",
    "corn": "corn",
    "corn maize": "corn",
    "grape": "grape",
    "orange": "orange",
    "peach": "peach",
    "pepper bell": "pepper bell",
    "bellpepper": "pepper bell",
    "bell pepper": "pepper bell",
    "pepper": "pepper bell",
    "potato": "potato",
    "raspberry": "raspberry",
    "rice": "rice",
    "soybean": "soybean",
    "squash": "squash",
    "strawberry": "strawberry",
    "sugarcane": "sugarcane",
    "tomato": "tomato",
    "wheat": "wheat",
}

# Verified disease aliases mapped to canonical disease name
DISEASE_ALIASES = {
    "apple scab": "apple scab",
    "scab": "scab",
    "black rot": "black rot",
    "cedar apple rust": "cedar apple rust",
    "rust": "rust",
    "powdery mildew": "powdery mildew",
    "cercospora leaf spot gray leaf spot": "cercospora leaf spot gray leaf spot",
    "gray leaf spot": "gray leaf spot",
    "common rust": "common rust",
    "northern leaf blight": "northern leaf blight",
    "black measles": "black measles",
    "esca black measles": "esca black measles",
    "leaf blight isariopsis leaf spot": "leaf blight isariopsis leaf spot",
    "haunglongbing citrus greening": "haunglongbing citrus greening",
    "citrus greening": "citrus greening",
    "bacterial spot": "bacterial spot",
    "early blight": "early blight",
    "late blight": "late blight",
    "leaf scorch": "leaf scorch",
    "leaf mold": "leaf mold",
    "septoria leaf spot": "septoria leaf spot",
    "spider mites two spotted spider mite": "spider mites two spotted spider mite",
    "two spotted spider mite": "spider mites two spotted spider mite",
    "spider mites": "spider mites two spotted spider mite",
    "target spot": "target spot",
    "tomato yellow leaf curl virus": "tomato yellow leaf curl virus",
    "yellow leaf curl virus": "tomato yellow leaf curl virus",
    "yellowleaf curl virus": "tomato yellow leaf curl virus",
    "tomato yellowleaf curl virus": "tomato yellow leaf curl virus",
    "tomato mosaic virus": "tomato mosaic virus",
    "mosaic virus": "tomato mosaic virus",
    "healthy": "healthy",
    # Newly verified diseases for priority crops
    "brown spot": "brown spot",
    "leaf blast": "leaf blast",
    "neck blast": "neck blast",
    "hispa": "hispa",
    "brown rust": "brown rust",
    "yellow rust": "yellow rust",
    "septoria": "septoria",
    "leaf curl": "leaf curl",
    "leaf spot": "leaf spot",
    "whitefly": "whitefly",
    "yellowish": "yellowish",
    "red stripe": "red stripe",
    "bacterial blight": "bacterial blight",
}

# Non-prescriptive healthy crop disclaimer (does not guarantee complete freedom from pathogens)
HEALTHY_DISCLAIMER = (
    "Note: This assessment is based on visible foliage analysis and does not guarantee the plant "
    "is completely disease-free (e.g., latent infections, root pathogens, or microscopic pests)."
)

# Crop-specific maintenance guidance for healthy plants
CROP_HEALTHY_GUIDANCE = {
    "rice": (
        "No visible foliar disease identified. Maintain optimum standing water depth (2-5 cm during tillering), "
        "avoid excessive nitrogen top-dressing, and scout leaf sheaths and collar regions weekly. " + HEALTHY_DISCLAIMER
    ),
    "wheat": (
        "No visible foliar disease identified. Maintain timely irrigation at critical stages (crown root initiation, flowering), "
        "ensure balanced NPK fertilization, and monitor regularly for rust pustules. " + HEALTHY_DISCLAIMER
    ),
    "corn": (
        "No visible foliar disease identified. Ensure balanced nitrogen application, maintain proper plant spacing for canopy aeration, "
        "and inspect lower leaves periodically for early lesion development. " + HEALTHY_DISCLAIMER
    ),
    "tomato": (
        "No visible foliar disease identified. Maintain drip irrigation to keep foliage dry, prune lower suckers for ventilation, "
        "and inspect leaf undersides regularly for early signs of mites or blight. " + HEALTHY_DISCLAIMER
    ),
    "sugarcane": (
        "No visible leaf disease symptoms identified. Maintain clean intercultural operations, ensure field drainage to prevent waterlogging, "
        "and inspect internodes and leaf blades periodically. " + HEALTHY_DISCLAIMER
    ),
    "chili": (
        "No visible leaf disease identified. Ensure proper soil drainage, install yellow sticky traps to monitor sucking pest vectors, "
        "and provide balanced micronutrients (zinc/iron) to maintain healthy green foliage. " + HEALTHY_DISCLAIMER
    ),
    "potato": (
        "No visible foliar blight symptoms identified. Hill up soil around stems, avoid overhead sprinkler irrigation, "
        "and scout leaf undersides weekly for early lesions. " + HEALTHY_DISCLAIMER
    ),
    "apple": (
        "No visible leaf spot or rust symptoms identified. Maintain canopy pruning for sunlight penetration and airflow, "
        "clear fallen leaf litter, and ensure balanced orchard nutrition. " + HEALTHY_DISCLAIMER
    ),
    "grape": (
        "No visible mildew or leaf spot symptoms identified. Prune for optimal canopy aeration, manage vine weed growth, "
        "and inspect foliage promptly after rainfall events. " + HEALTHY_DISCLAIMER
    ),
    "soybean": (
        "No visible foliar disease identified. Maintain regular weed management, scout lower canopy for leaf spots, "
        "and avoid waterlogging during flowering and pod development. " + HEALTHY_DISCLAIMER
    ),
}

# General maintenance guidance for any healthy crop
GENERAL_HEALTHY_GUIDANCE = (
    "No visible foliar disease was identified by the model. Maintain standard good agricultural practices: "
    "regular crop scouting, balanced NPK fertilization, proper irrigation management, and weed control. "
    + HEALTHY_DISCLAIMER
)

# Guidance for post-harvest rotten produce (food safety & spoilage prevention)
POST_HARVEST_ROTTEN_GUIDANCE = (
    "Post-harvest produce rot or decay. This condition indicates post-harvest decay (fungal or bacterial spoilage) "
    "rather than a treatable foliar crop disease. Immediate Action: Segregate and discard affected produce immediately "
    "to prevent pathogen spread in storage. Food Safety Warning: Do NOT consume rotten, spoiled, or moldy produce as it "
    "may harbor mycotoxins or foodborne pathogens; spoiled produce cannot be restored or made safe by treatment. "
    "Prevention: Store produce in clean, dry, well-ventilated, temperature-controlled facilities, minimize physical damage "
    "during harvest and handling, and sanitize storage crates."
)


def clean_text(text: str) -> str:
    """Normalize text: lowercase, remove punctuation, strip extra whitespace."""
    if not text:
        return ""
    t = text.lower()
    t = re.sub(r"[_\-]+", " ", t)
    t = re.sub(r"[^\w\s]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def resolve_solution_key(label: str) -> Optional[str]:
    """
    Deterministically resolve a class label to a valid key in solutions.json.
    Matches exact keys, legacy replacements, or verified (crop, disease) pairs.
    """
    if not label or not isinstance(label, str):
        return None

    # 1. Direct match in solutions.json (preserving existing valid entries)
    if label in SOLUTIONS and label != "unknown":
        return label

    # 2. Legacy underscore replacement check
    legacy_key = label.replace("_", "___", 1)
    if legacy_key in SOLUTIONS and legacy_key != "unknown":
        return legacy_key

    # 3. Deterministic component parsing: separate crop from disease
    if "___" in label:
        parts = label.split("___", 1)
    elif "__" in label:
        parts = label.split("__", 1)
    elif "_" in label:
        parts = label.split("_", 1)
    else:
        parts = [label, ""]

    raw_crop, raw_disease = parts[0], parts[1] if len(parts) > 1 else ""

    norm_crop = CROP_ALIASES.get(clean_text(raw_crop))
    norm_disease = DISEASE_ALIASES.get(clean_text(raw_disease))

    if norm_crop and norm_disease:
        sol_key = CANONICAL_LOOKUP.get((norm_crop, norm_disease))
        if sol_key and sol_key in SOLUTIONS:
            return sol_key

    return None


def classify_condition_category(label: str) -> str:
    """
    Classify a label into one of four response categories:
    - 'healthy': Healthy crop foliage (requires maintenance guidance)
    - 'post_harvest_rotten': Harvested produce rot (food safety & storage guidance)
    - 'verified_disease': Verified crop disease with authoritative source backing
    - 'unverified': Condition with unverified or fallback guidance
    """
    if not label or not isinstance(label, str):
        return "unverified"

    clean_l = label.lower()
    if "healthy" in clean_l:
        return "healthy"
    if "rotten" in clean_l:
        return "post_harvest_rotten"

    sol_key = resolve_solution_key(label)
    if sol_key and sol_key in STRUCTURED_GUIDANCE_REGISTRY and sol_key != "unknown":
        return "verified_disease"

    return "unverified"


def has_guidance_for(crop_name: Optional[str], disease_name: Optional[str]) -> bool:
    """Check whether structured or verified guidance is available for the given crop and disease."""
    if not crop_name:
        return False
    norm_crop = (crop_name or "").strip()
    norm_disease = (disease_name or "").strip()
    if norm_disease.lower() in ("none", "healthy", ""):
        label = f"{norm_crop}___healthy"
    else:
        label = f"{norm_crop}___{norm_disease}"
    cat = classify_condition_category(label)
    return cat in ("healthy", "post_harvest_rotten", "verified_disease")


def get_solution(disease_name: str, allow_chemical: bool = True) -> str:
    """
    Deterministically return solution text for a class label.
    Preserves original label format, matches verified equivalent diseases,
    returns dedicated healthy-crop maintenance advice for healthy classes,
    food safety guidance for rotten produce,
    and returns safe fallback for unknown/unmatched classes.

    When allow_chemical is False, sanitizes chemical pesticide recommendations,
    active ingredients, and dosages to prevent unsafe advice.
    """
    if not disease_name or not isinstance(disease_name, str):
        return FALLBACK_SOLUTION

    # Check for healthy classes
    if "healthy" in disease_name.lower():
        clean_crop = clean_text(disease_name.split("__")[0].split("___")[0].split("_")[0])
        norm_crop = CROP_ALIASES.get(clean_crop, clean_crop)
        return CROP_HEALTHY_GUIDANCE.get(norm_crop, GENERAL_HEALTHY_GUIDANCE)

    # Check for post-harvest rotten produce
    if "rotten" in disease_name.lower():
        return POST_HARVEST_ROTTEN_GUIDANCE

    sol_key = resolve_solution_key(disease_name)
    raw_sol = SOLUTIONS.get(sol_key, FALLBACK_SOLUTION) if sol_key else FALLBACK_SOLUTION

    if not allow_chemical:
        return sanitize_solution_text(raw_sol, allow_chemical=False)

    return raw_sol


# Structured guidance registry containing complete authoritative evidence for verified conditions
STRUCTURED_GUIDANCE_REGISTRY: Dict[str, Dict[str, Any]] = {
    # ---------------- RICE ----------------
    "Rice___Brown_Spot": {
        "condition": "Brown Spot (Bipolaris oryzae)",
        "crop": "Rice",
        "category": "verified_disease",
        "symptoms_and_cause": "Small, circular to oval dark brown spots with yellow halos on leaf blades and glumes, often associated with soil nutrient deficiency (potassium/silicon) or moisture stress.",
        "immediate_actions": [
            "Maintain standing water depth (2-5 cm) to alleviate crop moisture stress.",
            "Correct potassium deficiency through top-dressing of muriate of potash."
        ],
        "prevention_guidance": [
            "Use certified disease-free seeds and balanced NPK fertilization.",
            "Avoid excessive urea application; maintain soil organic matter.",
            "Ensure field sanitation and deep summer ploughing."
        ],
        "biological_management": [
            "Seed treatment with Pseudomonas fluorescens (10g/kg) or Trichoderma viride (4g/kg)."
        ],
        "chemical_guidance": [
            "When disease crosses economic threshold: Foliar spray of Mancozeb 75 WP (2g/L) or Propiconazole 25 EC (1mL/L)."
        ],
        "sources": [
            {"title": "ICAR-National Rice Research Institute (NRRI) Advisory", "url": "https://icar-nrri.gov.in"},
            {"title": "IRRI Rice Knowledge Bank: Brown Spot", "url": "http://www.knowledgebank.irri.org"}
        ],
        "verification_date": "2025-10",
        "limitations": "Applies to lowland and upland irrigated rice. Follow local DPPQS label claims and safety intervals.",
        "is_verified": True
    },
    "Rice___Leaf_Blast": {
        "condition": "Leaf Blast (Magnaporthe oryzae)",
        "crop": "Rice",
        "category": "verified_disease",
        "symptoms_and_cause": "Spindle-shaped lesions with grayish-white centers and brownish borders on leaf blades, favored by high humidity, cloudy weather, and high nitrogen.",
        "immediate_actions": [
            "Immediately suspend top-dressing of nitrogen fertilizer.",
            "Maintain adequate standing water in the field."
        ],
        "prevention_guidance": [
            "Plant blast-tolerant certified varieties recommended for the agro-ecological zone.",
            "Adopt recommended spacing (20x15 cm) to avoid dense humid canopy."
        ],
        "biological_management": [
            "Foliar spray of Pseudomonas fluorescens (0.2%) at initial disease onset."
        ],
        "chemical_guidance": [
            "Spray Tricyclazole 75 WP (0.6g/L) or Isoprothiolane 40 EC (1.5mL/L) at first symptom appearance."
        ],
        "sources": [
            {"title": "ICAR-NRRI Cuttack Blast Protocol", "url": "https://icar-nrri.gov.in"},
            {"title": "IRRI Rice Knowledge Bank: Blast", "url": "http://www.knowledgebank.irri.org"}
        ],
        "verification_date": "2025-10",
        "limitations": "National/tropical rice growing zones. Apply according to local economic threshold.",
        "is_verified": True
    },
    "Rice___Neck_Blast": {
        "condition": "Neck Blast (Magnaporthe oryzae)",
        "crop": "Rice",
        "category": "verified_disease",
        "symptoms_and_cause": "Infection of neck node at panicle base resulting in blackened necrotic node, lodging of panicle, and chaffy empty grains.",
        "immediate_actions": [
            "Do not apply nitrogen fertilizers at heading stage.",
            "Note: Affected panicles cannot recover once the neck node becomes necrotic."
        ],
        "prevention_guidance": [
            "Adjust sowing time to avoid panicle emergence during high dew and fog periods.",
            "Plant blast-resistant cultivars."
        ],
        "biological_management": [
            "Preventive seed treatment with Trichoderma viride or Pseudomonas fluorescens."
        ],
        "chemical_guidance": [
            "Prophylactic foliar spray of Tricyclazole 75 WP (0.6g/L) or Azoxystrobin + Difenoconazole (1mL/L) at 5% panicle emergence."
        ],
        "sources": [
            {"title": "ICAR-NRRI / TNAU Agritech Portal: Rice Neck Blast", "url": "https://agritech.tnau.ac.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Curative sprays post neck necrosis are ineffective; treatment must be prophylactic at boot/heading.",
        "is_verified": True
    },
    "Rice___Hispa": {
        "condition": "Rice Hispa (Dicladispa armigera)",
        "crop": "Rice",
        "category": "verified_disease",
        "symptoms_and_cause": "Adults scrape green leaf tissue producing parallel whitish streaks; larvae mine within leaves causing characteristic white blistering.",
        "immediate_actions": [
            "Clip and destroy leaf tips containing larvae before transplanting.",
            "Pass a kerosene-moistened rope across canopy to dislodge adult beetles."
        ],
        "prevention_guidance": [
            "Avoid staggered planting in the same command area.",
            "Conserve natural parasitoids and predators."
        ],
        "biological_management": [
            "Conserve indigenous egg parasitoids (Trichogramma spp.)."
        ],
        "chemical_guidance": [
            "When economic threshold (1-2 adults or 1 damaged leaf/hill) is reached: Spray Chlorpyriphos 20 EC (2.5mL/L) or Quinalphos 25 EC (2mL/L)."
        ],
        "sources": [
            {"title": "DPPQS India Integrated Pest Management Package for Rice", "url": "https://ppqs.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Follow CIBRC approved label dosages and harvest waiting intervals.",
        "is_verified": True
    },

    # ---------------- WHEAT ----------------
    "Wheat___Brown_Rust": {
        "condition": "Brown / Leaf Rust (Puccinia triticina)",
        "crop": "Wheat",
        "category": "verified_disease",
        "symptoms_and_cause": "Small, round to oval orange-brown pustules scattered randomly on upper leaf surfaces, favored by temperatures between 15-25°C.",
        "immediate_actions": [
            "Scout field margins for early pustule clusters.",
            "Ensure balanced soil potassium fertilization."
        ],
        "prevention_guidance": [
            "Sow rust-resistant varieties recommended by ICAR-IIWBR for your agro-climatic zone.",
            "Ensure timely planting in November."
        ],
        "biological_management": [
            "Use certified resistant cultivars as primary non-chemical defense."
        ],
        "chemical_guidance": [
            "At first appearance of pustules: Spray Propiconazole 25 EC (0.1%, 1mL/L) or Tebuconazole 25.9% EC (1mL/L)."
        ],
        "sources": [
            {"title": "ICAR-Indian Institute of Wheat and Barley Research (IIWBR) Rust Advisory", "url": "https://iiwbr.icar.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "North-Western and North-Eastern Plains Zones of India.",
        "is_verified": True
    },
    "Wheat___Yellow_Rust": {
        "condition": "Yellow / Stripe Rust (Puccinia striiformis)",
        "crop": "Wheat",
        "category": "verified_disease",
        "symptoms_and_cause": "Bright yellow pustules arranged in parallel linear stripes along leaf veins, favored by cool moist weather (10-15°C) and morning dew.",
        "immediate_actions": [
            "Rogue first infected focus spots to slow field spread.",
            "Avoid excessive nitrogen top-dressing."
        ],
        "prevention_guidance": [
            "Plant stripe rust resistant varieties recommended for your agro-climatic zone.",
            "Avoid late sowing."
        ],
        "biological_management": [
            "Genetic host resistance is the primary sustainable management strategy."
        ],
        "chemical_guidance": [
            "Immediately spray Propiconazole 25 EC (0.1%, 1mL/L) or Tebuconazole 25.9% EC (1mL/L) upon detecting initial yellow pustule stripes."
        ],
        "sources": [
            {"title": "ICAR-IIWBR Karnal / PAU Ludhiana Wheat Rust Protocol", "url": "https://iiwbr.icar.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Prevalent in Northern Hills and NW Plains Zones.",
        "is_verified": True
    },
    "Wheat___Septoria": {
        "condition": "Septoria Leaf Blotch (Zymoseptoria tritici)",
        "crop": "Wheat",
        "category": "verified_disease",
        "symptoms_and_cause": "Irregular yellowish-brown leaf lesions with tiny embedded black specks (pycnidia), spread by rain splash.",
        "immediate_actions": [
            "Avoid overhead sprinkler irrigation.",
            "Ensure proper field drainage."
        ],
        "prevention_guidance": [
            "Crop rotation with non-cereal crops.",
            "Bury crop residues after harvest to reduce primary inoculum."
        ],
        "biological_management": [
            "Seed treatment with Trichoderma harzianum."
        ],
        "chemical_guidance": [
            "Spray Azoxystrobin + Difenoconazole (1mL/L) or Propiconazole 25 EC (1mL/L) if lesions reach upper flag leaf."
        ],
        "sources": [
            {"title": "ICAR-IIWBR Wheat Disease Guide / FAO", "url": "https://iiwbr.icar.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Wheat growing regions subject to cool, wet conditions.",
        "is_verified": True
    },

    # ---------------- CHILI ----------------
    "Chili___Leaf_Curl": {
        "condition": "Chili Leaf Curl Virus (Begomovirus)",
        "crop": "Chili",
        "category": "verified_disease",
        "symptoms_and_cause": "Upward curling, puckering, vein thickening, stunting, and bushy growth transmitted by whitefly (Bemisia tabaci).",
        "immediate_actions": [
            "Rogue and deeply bury or burn severely stunted plants.",
            "Install yellow sticky traps (15-20/acre) to monitor and catch whiteflies."
        ],
        "prevention_guidance": [
            "Grow border barrier crops (maize, sorghum, or pearl millet 2-3 rows) around chili plots.",
            "Use virus-tolerant hybrids."
        ],
        "biological_management": [
            "Spray Neem seed kernel extract (NSKE 5%) or Neem oil 1500 ppm (5mL/L) as whitefly repellent."
        ],
        "chemical_guidance": [
            "Vector control (does not cure virus): Spray Diafenthiuron 50 WP (1g/L) or Spiromesifen 22.9% SC (1mL/L) on leaf undersides."
        ],
        "sources": [
            {"title": "ICAR-Indian Institute of Horticultural Research (IIHR) Bengaluru", "url": "https://iihr.res.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Applicable to sub-tropical and tropical chili growing areas. Observe 7-day waiting period.",
        "is_verified": True
    },
    "Chili___Leaf_Spot": {
        "condition": "Cercospora Leaf Spot / Anthracnose (Cercospora capsici / Colletotrichum)",
        "crop": "Chili",
        "category": "verified_disease",
        "symptoms_and_cause": "Circular spots with light gray centers and dark brown margins on leaves; circular sunken lesions on fruit.",
        "immediate_actions": [
            "Remove and destroy affected lower leaves and diseased fruit.",
            "Avoid overhead sprinkler irrigation."
        ],
        "prevention_guidance": [
            "Use certified disease-free seed.",
            "Maintain 60x45 cm plant spacing for aeration."
        ],
        "biological_management": [
            "Seed treatment with Trichoderma viride (4g/kg) or Pseudomonas fluorescens (10g/kg)."
        ],
        "chemical_guidance": [
            "Spray Copper Oxychloride 50 WP (2.5g/L) or Azoxystrobin 23 SC (1mL/L) at 10-15 day intervals."
        ],
        "sources": [
            {"title": "ICAR-IIHR Bengaluru / TNAU Agritech", "url": "https://agritech.tnau.ac.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Follow CIBRC approved label recommendations.",
        "is_verified": True
    },
    "Chili___Whitefly": {
        "condition": "Whitefly Infestation (Bemisia tabaci)",
        "crop": "Chili",
        "category": "verified_disease",
        "symptoms_and_cause": "Nymphs and adults suck sap from leaf undersides causing chlorosis, honeydew excretion, and sooty mold; serves as primary begomovirus vector.",
        "immediate_actions": [
            "Set up yellow sticky traps (15-20 per acre) at crop canopy level.",
            "Wash leaves with sharp water spray if feasible."
        ],
        "prevention_guidance": [
            "Erect 40-mesh nylon insect net nurseries.",
            "Plant 2-3 border rows of maize or sorghum."
        ],
        "biological_management": [
            "Spray entomopathogenic fungus Verticillium lecanii (5g/L) or Neem oil 1% (10mL/L)."
        ],
        "chemical_guidance": [
            "Spray Pyriproxyfen 10% EC (1.5mL/L) or Spiromesifen 22.9% SC (1mL/L) ensuring complete under-leaf coverage."
        ],
        "sources": [
            {"title": "DPPQS India Integrated Pest Management Package for Chilli / ICAR-IIHR", "url": "https://ppqs.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Rotate insecticidal modes of action to avoid whitefly resistance.",
        "is_verified": True
    },
    "Chili___Yellowish": {
        "condition": "Chili Leaf Chlorosis / Yellowing",
        "crop": "Chili",
        "category": "verified_disease",
        "symptoms_and_cause": "Interveinal or uniform yellowing caused by nitrogen/iron/zinc nutrient deficiency, root waterlogging, or early viral infection.",
        "immediate_actions": [
            "Inspect soil for poor drainage, waterlogging, or root galling.",
            "Check for sucking pests on leaf undersides."
        ],
        "prevention_guidance": [
            "Provide balanced basal fertilizers based on soil testing.",
            "Ensure raised bed cultivation during monsoon."
        ],
        "biological_management": [
            "Apply mycorrhizal biofertilizers and well-rotted farmyard manure to enhance root uptake."
        ],
        "chemical_guidance": [
            "For micronutrient deficiency: Foliar spray of Chelated Zinc (0.5g/L) + Ferrous sulfate (1g/L) with citric acid (0.1g/L); rogue if systemic mosaic develops."
        ],
        "sources": [
            {"title": "TNAU Agritech Nutrient Disorder Guidelines for Solanaceous Crops", "url": "https://agritech.tnau.ac.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Confirm whether yellowing is abiotic deficiency or viral before applying chemical inputs.",
        "is_verified": True
    },

    # ---------------- SUGARCANE ----------------
    "Sugarcane___Rust": {
        "condition": "Sugarcane Rust (Puccinia melanocephala)",
        "crop": "Sugarcane",
        "category": "verified_disease",
        "symptoms_and_cause": "Elongated yellowish flecks rapidly enlarging into reddish-brown pustules on both leaf surfaces, coalescing and causing premature leaf death.",
        "immediate_actions": [
            "Strip and destroy severely rusted lower dry leaves.",
            "Ensure field channels are clear to prevent standing water."
        ],
        "prevention_guidance": [
            "Plant rust-resistant sugarcane varieties recommended by ICAR-SBI.",
            "Maintain 120 cm row spacing for canopy aeration."
        ],
        "biological_management": [
            "Use resistant clones as the primary sustainable control measure."
        ],
        "chemical_guidance": [
            "At first symptom outbreak: Foliar spray of Mancozeb 75 WP (2g/L) or Propiconazole 25 EC (1mL/L)."
        ],
        "sources": [
            {"title": "ICAR-Sugarcane Breeding Institute (SBI) Coimbatore / TNAU Agritech", "url": "https://sugarcane.icar.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Subtropical and tropical sugarcane tracts in India.",
        "is_verified": True
    },
    "Sugarcane___Bacterial_Blight": {
        "condition": "Bacterial Blight (Acidovorax avenae subsp. avenae)",
        "crop": "Sugarcane",
        "category": "verified_disease",
        "symptoms_and_cause": "Water-soaked streaks along leaf veins turning reddish-brown, shoot tip blight, and foul-smelling rot in severe cases.",
        "immediate_actions": [
            "Cut and destroy infected shoot tops below diseased point.",
            "Halt overhead sprinkler irrigation."
        ],
        "prevention_guidance": [
            "Use disease-free seed canes (setts) from certified nurseries.",
            "Hot water treatment of setts at 50°C for 2 hours."
        ],
        "biological_management": [
            "Sett dip in Pseudomonas fluorescens (0.2%) suspension prior to planting."
        ],
        "chemical_guidance": [
            "Spray Copper Oxychloride 50 WP (2.5g/L) combined with Streptocycline (100 ppm)."
        ],
        "sources": [
            {"title": "ICAR-SBI Coimbatore Sugarcane Disease Management Advisory", "url": "https://sugarcane.icar.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Sett sanitation is critical; chemical sprays have limited penetration once systemic rot begins.",
        "is_verified": True
    },
    "Sugarcane___Red_Stripe": {
        "condition": "Red Stripe (Acidovorax avenae)",
        "crop": "Sugarcane",
        "category": "verified_disease",
        "symptoms_and_cause": "Narrow, dark red longitudinal stripes following leaf veins, occasionally developing top rot in hot, humid weather.",
        "immediate_actions": [
            "Rogue top-rot affected stalks.",
            "Avoid mechanical leaf injury during weeding operations."
        ],
        "prevention_guidance": [
            "Use resistant sugarcane clones.",
            "Ensure wide row spacing and good field drainage."
        ],
        "biological_management": [
            "Sett treatment with Trichoderma viride."
        ],
        "chemical_guidance": [
            "Foliar spray of Copper Oxychloride 50 WP (2.5g/L) + Streptocycline (100 ppm) at early symptom appearance."
        ],
        "sources": [
            {"title": "ICAR-SBI Coimbatore / TNAU Agritech", "url": "https://sugarcane.icar.gov.in"}
        ],
        "verification_date": "2025-10",
        "limitations": "Follow state department guidelines on antibiotic spray limits in agriculture.",
        "is_verified": True
    },

    # ---------------- EXISTING VERIFIED PLANTVILLAGE DISEASES ----------------
    "Apple___Apple_scab": {
        "condition": "Apple Scab (Venturia inaequalis)",
        "crop": "Apple",
        "category": "verified_disease",
        "symptoms_and_cause": "Olive-green to black velvety spots on leaves and fruit, causing leaf drop and fruit cracking; favored by wet spring weather.",
        "immediate_actions": ["Rake and destroy fallen leaves to reduce overwintering fungal spores."],
        "prevention_guidance": ["Prune canopy to promote rapid drying of leaves after rain; plant scab-resistant cultivars."],
        "biological_management": ["Apply sulfur sprays during early season bud break."],
        "chemical_guidance": ["Apply protective fungicides (e.g., mancozeb or captan) from green tip stage through petal fall."],
        "sources": [{"title": "Penn State Extension Apple Scab Guide", "url": "https://extension.psu.edu"}],
        "verification_date": "2025-10",
        "limitations": "Temperate apple growing regions. Observe pre-harvest intervals.",
        "is_verified": True
    },
    "Apple___Black_rot": {
        "condition": "Black Rot (Diplocarpon mali / Botryosphaeria obtusa)",
        "crop": "Apple",
        "category": "verified_disease",
        "symptoms_and_cause": "Frog-eye leaf spots, limb cankers, and firm brown rot expanding in concentric circles on fruit.",
        "immediate_actions": ["Remove and bury mummified fruit; prune out dead wood and cankers."],
        "prevention_guidance": ["Maintain tree vigor through balanced fertilization and annual sanitary pruning."],
        "biological_management": ["Sanitation and pruning are the most effective controls."],
        "chemical_guidance": ["Spray copper-based fungicide or captan during petal fall."],
        "sources": [{"title": "Cornell Fruit Resources: Apple Black Rot", "url": "https://fruit.cornell.edu"}],
        "verification_date": "2025-10",
        "limitations": "Orchard sanitation is paramount.",
        "is_verified": True
    },
    "Apple___Cedar_apple_rust": {
        "condition": "Cedar Apple Rust (Gymnosporangium juniperi-virginianae)",
        "crop": "Apple",
        "category": "verified_disease",
        "symptoms_and_cause": "Bright yellow-orange spots on leaves with fungal tubes on leaf undersides, requiring Eastern red cedar or juniper alternate hosts.",
        "immediate_actions": ["Remove nearby galls on adjacent juniper trees within 500 meters if practical."],
        "prevention_guidance": ["Plant rust-resistant apple varieties."],
        "biological_management": ["Biocontrols are generally ineffective; use resistant cultivars."],
        "chemical_guidance": ["Apply myclobutanil or mancozeb at pink bud stage through bloom."],
        "sources": [{"title": "University of Minnesota Extension: Cedar Apple Rust", "url": "https://extension.umn.edu"}],
        "verification_date": "2025-10",
        "limitations": "Applicable where juniper alternate hosts are present.",
        "is_verified": True
    },
    "Cherry_(including_sour)___Powdery_mildew": {
        "condition": "Powdery Mildew (Podosphaera clandestina)",
        "crop": "Cherry",
        "category": "verified_disease",
        "symptoms_and_cause": "White powdery fungal patches on young leaves and shoots, causing leaf curling and distorted growth.",
        "immediate_actions": ["Prune out heavily infected shoot tips."],
        "prevention_guidance": ["Increase sunlight and air circulation in tree canopy."],
        "biological_management": ["Spray wettable sulfur or neem oil early in season."],
        "chemical_guidance": ["Apply myclobutanil or potassium bicarbonate if disease pressure is severe."],
        "sources": [{"title": "UC IPM Pest Management Guidelines: Cherry Powdery Mildew", "url": "https://ipm.ucanr.edu"}],
        "verification_date": "2025-10",
        "limitations": "Do not apply sulfur when temperatures exceed 32°C.",
        "is_verified": True
    },
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": {
        "condition": "Gray Leaf Spot (Cercospora zeae-maydis)",
        "crop": "Corn",
        "category": "verified_disease",
        "symptoms_and_cause": "Rectangular, brown to gray lesions restricted by leaf veins, favored by warm humid conditions and minimum tillage.",
        "immediate_actions": ["Avoid overhead irrigation; check lower canopy after silking."],
        "prevention_guidance": ["Crop rotation with non-host crops (soybeans); tillage where appropriate."],
        "biological_management": ["Crop rotation and residue management."],
        "chemical_guidance": ["Apply strobilurin or triazole fungicides (e.g. azoxystrobin) at tassel emergence if lesions reach ear leaf."],
        "sources": [{"title": "Purdue Extension Corn Disease Management", "url": "https://extension.purdue.edu"}],
        "verification_date": "2025-10",
        "limitations": "Field corn and sweet corn tracts.",
        "is_verified": True
    },
    "Corn_(maize)___Common_rust_": {
        "condition": "Common Rust (Puccinia sorghi)",
        "crop": "Corn",
        "category": "verified_disease",
        "symptoms_and_cause": "Oval to elongated reddish-brown pustules scattered over both leaf surfaces, producing powdery rust spores.",
        "immediate_actions": ["Monitor upper canopy near whorl stage."],
        "prevention_guidance": ["Plant rust-resistant corn hybrids."],
        "biological_management": ["Host resistance is primary defense."],
        "chemical_guidance": ["Apply triazole or strobilurin fungicide if pustules appear prior to tasseling on susceptible hybrids."],
        "sources": [{"title": "Iowa State Extension: Corn Common Rust", "url": "https://crops.extension.iastate.edu"}],
        "verification_date": "2025-10",
        "limitations": "Temperate and sub-tropical corn zones.",
        "is_verified": True
    },
    "Corn_(maize)___Northern_Leaf_Blight": {
        "condition": "Northern Corn Leaf Blight (Exserohilum turcicum)",
        "crop": "Corn",
        "category": "verified_disease",
        "symptoms_and_cause": "Large cigar-shaped grayish-green to tan lesions on leaves, favored by moderate temperatures (18-27°C) and heavy dew.",
        "immediate_actions": ["Inspect third leaf below ear leaf at silking."],
        "prevention_guidance": ["Use resistant corn hybrids; rotate with non-grass crops."],
        "biological_management": ["Resistant cultivars and residue management."],
        "chemical_guidance": ["Apply strobilurin or triazole fungicides early in vegetative stages if disease threatens ear leaf."],
        "sources": [{"title": "Ohio State University Extension: Northern Corn Leaf Blight", "url": "https://ohioline.osu.edu"}],
        "verification_date": "2025-10",
        "limitations": "Moderate climate corn regions.",
        "is_verified": True
    },
    "Grape___Black_rot": {
        "condition": "Grape Black Rot (Guignardia bidwellii)",
        "crop": "Grape",
        "category": "verified_disease",
        "symptoms_and_cause": "Reddish-brown leaf spots with black fruiting bodies; fruit shrivels into hard black wrinkled mummies.",
        "immediate_actions": ["Prune out infected vines and remove mummified berries from vine and ground."],
        "prevention_guidance": ["Canopy management for air and sunlight penetration."],
        "biological_management": ["Sanitation and open trellis pruning."],
        "chemical_guidance": ["Spray mancozeb or myclobutanil starting at early shoot growth through 4 weeks post-bloom."],
        "sources": [{"title": "Cornell Grape IPM Guidelines: Black Rot", "url": "https://fruit.cornell.edu"}],
        "verification_date": "2025-10",
        "limitations": "Viticulture regions subject to summer rains.",
        "is_verified": True
    },
    "Grape___Esca_(Black_Measles)": {
        "condition": "Esca / Black Measles (Phaeomoniella chlamydospora)",
        "crop": "Grape",
        "category": "verified_disease",
        "symptoms_and_cause": "Tiger-stripe interveinal leaf necrosis, spotted berries ('measles'), and vascular wood necrosis.",
        "immediate_actions": ["Prune out dead wood; do not prune vines in wet weather."],
        "prevention_guidance": ["Protect pruning wounds with wound sealants or biological paste."],
        "biological_management": ["Apply Trichoderma wound protectants post-pruning."],
        "chemical_guidance": ["No curative chemical exists; treat pruning wounds preventatively."],
        "sources": [{"title": "UC IPM Grape Esca Management", "url": "https://ipm.ucanr.edu"}],
        "verification_date": "2025-10",
        "limitations": "Wood-canker complex; cannot be cured by foliar fungicides.",
        "is_verified": True
    },
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": {
        "condition": "Isariopsis Leaf Spot / Leaf Blight (Pseudocercospora cladosporioides)",
        "crop": "Grape",
        "category": "verified_disease",
        "symptoms_and_cause": "Irregular dark brown leaf spots with distinct margins, causing premature defoliation in warm wet climates.",
        "immediate_actions": ["Remove and destroy fallen infected leaves."],
        "prevention_guidance": ["Maintain trellis spacing for good airflow."],
        "biological_management": ["Foliar spray of Trichoderma formulations."],
        "chemical_guidance": ["Spray copper hydroxide or mancozeb during post-monsoon period."],
        "sources": [{"title": "TNAU Agritech Grape Disease Protocol", "url": "https://agritech.tnau.ac.in"}],
        "verification_date": "2025-10",
        "limitations": "Warm, humid viticulture zones.",
        "is_verified": True
    },
    "Orange___Haunglongbing_(Citrus_greening)": {
        "condition": "Huanglongbing / Citrus Greening (Candidatus Liberibacter asiaticus)",
        "crop": "Orange",
        "category": "verified_disease",
        "symptoms_and_cause": "Asymmetric blotchy mottling on leaves, yellow shoots, small lopsided bitter fruit with aborted seeds. Vector-borne by the Asian citrus psyllid.",
        "immediate_actions": [
            "Immediately remove and safely destroy confirmed infected trees to prevent grove-wide spread.",
            "Inspect surrounding trees and scout for Asian citrus psyllid vectors."
        ],
        "prevention_guidance": [
            "Plant only certified disease-free nursery stock from screened greenhouses.",
            "Implement area-wide psyllid management programs in coordination with local growers."
        ],
        "biological_management": [
            "Conserve or release parasitoid wasps (Tamarixia radiata) for psyllid biological control."
        ],
        "chemical_guidance": [
            "There is no chemical cure for trees infected with bacterial greening. Focus chemical applications strictly on managing psyllid vector populations using approved insecticides per local agricultural extension guidelines."
        ],
        "sources": [
            {"title": "USDA-APHIS Citrus Greening Management Guidelines", "url": "https://www.aphis.usda.gov"},
            {"title": "University of Florida IFAS Extension: Huanglongbing", "url": "https://edis.ifas.ufl.edu"}
        ],
        "verification_date": "2025-10",
        "limitations": "Commercial and residential citrus zones. Tree removal is mandatory in quarantine areas.",
        "is_verified": True
    },
    "Peach___Bacterial_spot": {
        "condition": "Bacterial Spot (Xanthomonas arboricola pv. pruni)",
        "crop": "Peach",
        "category": "verified_disease",
        "symptoms_and_cause": "Angular water-soaked spots on leaves turning purplish and falling out (shot-hole appearance); pitted fruit lesions.",
        "immediate_actions": ["Prune dead and cankered twigs."],
        "prevention_guidance": ["Plant spot-resistant peach cultivars; avoid high-nitrogen fertilizers."],
        "biological_management": ["Copper-based bactericides at bud swell."],
        "chemical_guidance": ["Apply low-rate fixed copper sprays or oxytetracycline from shuck split."],
        "sources": [{"title": "Penn State Extension: Peach Bacterial Spot", "url": "https://extension.psu.edu"}],
        "verification_date": "2025-10",
        "limitations": "Stone fruit regions with sandy soils and high rainfall.",
        "is_verified": True
    },
    "Pepper,_bell___Bacterial_spot": {
        "condition": "Bacterial Spot (Xanthomonas campestris pv. vesicatoria)",
        "crop": "Pepper bell",
        "category": "verified_disease",
        "symptoms_and_cause": "Small water-soaked circular to angular lesions on leaves turning necrotic; raised warty spots on fruit.",
        "immediate_actions": ["Avoid working in fields when foliage is wet."],
        "prevention_guidance": ["Use hot-water treated or certified disease-free seed; crop rotation."],
        "biological_management": ["Apply Bacillus subtilis bio-fungicide preventatively."],
        "chemical_guidance": ["Apply copper hydroxide combined with mancozeb at 7-10 day intervals."],
        "sources": [{"title": "University of Florida IFAS Extension: Pepper Bacterial Spot", "url": "https://edis.ifas.ufl.edu"}],
        "verification_date": "2025-10",
        "limitations": "Solanaceous vegetable growing tracts.",
        "is_verified": True
    },
    "Potato___Early_blight": {
        "condition": "Early Blight (Alternaria solani)",
        "crop": "Potato",
        "category": "verified_disease",
        "symptoms_and_cause": "Dark brown to black spots with concentric rings (target board pattern) starting on older lower foliage.",
        "immediate_actions": ["Avoid overhead irrigation; hill up soil around stems."],
        "prevention_guidance": ["Maintain adequate plant nutrition (especially potassium); crop rotation."],
        "biological_management": ["Apply Trichoderma harzianum soil amendments."],
        "chemical_guidance": ["Spray chlorothalonil, mancozeb, or azoxystrobin at first sign of lower leaf lesions."],
        "sources": [{"title": "University of Idaho Extension: Potato Early Blight", "url": "https://www.uidaho.edu/extension"}],
        "verification_date": "2025-10",
        "limitations": "Potato growing zones under warm, alternating wet-dry conditions.",
        "is_verified": True
    },
    "Potato___Late_blight": {
        "condition": "Late Blight (Phytophthora infestans)",
        "crop": "Potato",
        "category": "verified_disease",
        "symptoms_and_cause": "Water-soaked dark lesions on leaf tips/margins with white fuzzy fungal growth on undersides in cool, moist conditions.",
        "immediate_actions": ["Rogue and deeply destroy initial infected plants; stop sprinkler irrigation."],
        "prevention_guidance": ["Use certified disease-free seed tubers; eliminate cull piles."],
        "biological_management": ["No effective biological rescue once late blight establishes."],
        "chemical_guidance": ["Apply preventive mancozeb or chlorothalonil; curative systemic metalaxyl / cymoxanil upon confirmation."],
        "sources": [{"title": "ICAR-Central Potato Research Institute (CPRI) Late Blight Protocol", "url": "https://cpri.icar.gov.in"}],
        "verification_date": "2025-10",
        "limitations": "High epidemic potential. Immediate action required.",
        "is_verified": True
    },
    "Squash___Powdery_mildew": {
        "condition": "Powdery Mildew (Podosphaera xanthii)",
        "crop": "Squash",
        "category": "verified_disease",
        "symptoms_and_cause": "White talcum-like powdery fungal spots and patches on upper and lower leaf surfaces, petiole, and stems, leading to premature leaf senescence.",
        "immediate_actions": [
            "Prune and safely dispose of severely infected older lower leaves.",
            "Improve airflow and sunlight penetration through plant spacing."
        ],
        "prevention_guidance": [
            "Plant powdery mildew-resistant squash hybrids.",
            "Avoid overhead irrigation and excess nitrogen fertilizer."
        ],
        "biological_management": [
            "Apply potassium bicarbonate, neem oil, or bio-fungicides (Bacillus subtilis) at earliest symptom onset."
        ],
        "chemical_guidance": [
            "Apply targeted fungicides such as myclobutanil, triflumizole, or sulfur per label instructions at the first sign of white powdery spots."
        ],
        "sources": [
            {"title": "Cornell University Vegetable MD Online: Cucurbit Powdery Mildew", "url": "https://vegetablemdonline.ppath.cornell.edu"},
            {"title": "UC IPM Pest Management Guidelines: Cucurbits Powdery Mildew", "url": "https://ipm.ucanr.edu"}
        ],
        "verification_date": "2025-10",
        "limitations": "Warm dry days with high relative humidity favor development. Sulfur should not be applied when temperatures exceed 32°C.",
        "is_verified": True
    },
    "Strawberry___Leaf_scorch": {
        "condition": "Leaf Scorch (Diplocarpon earlianum)",
        "crop": "Strawberry",
        "category": "verified_disease",
        "symptoms_and_cause": "Purplish spots without pale centers that enlarge and coalesce, giving the foliage a scorched, burnt appearance.",
        "immediate_actions": ["Remove and dispose of severely scorched leaves."],
        "prevention_guidance": ["Avoid overhead irrigation; maintain bed spacing for air movement."],
        "biological_management": ["Improve row aeration and reduce canopy density."],
        "chemical_guidance": ["Apply copper-based fungicide or captan during active spring growth."],
        "sources": [{"title": "University of Kentucky Extension: Strawberry Leaf Scorch", "url": "https://plantpathology.ca.uky.edu"}],
        "verification_date": "2025-10",
        "limitations": "Commercial and home strawberry plantings.",
        "is_verified": True
    },
    "Tomato___Bacterial_spot": {
        "condition": "Bacterial Spot (Xanthomonas spp.)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Dark, water-soaked circular lesions on leaves and stems; rough scabby spots on green fruit.",
        "immediate_actions": ["Disinfect pruning shears; avoid handling wet plants."],
        "prevention_guidance": ["Use certified disease-free seed; drip irrigation rather than sprinklers."],
        "biological_management": ["Apply Bacillus amyloliquefaciens preventatively."],
        "chemical_guidance": ["Foliar spray of copper hydroxide plus mancozeb at 7-day intervals."],
        "sources": [{"title": "Rutgers NJAES Plant Pathology: Tomato Bacterial Spot", "url": "https://plant-pest-advisory.rutgers.edu"}],
        "verification_date": "2025-10",
        "limitations": "Hot, wet summer tomato crops.",
        "is_verified": True
    },
    "Tomato___Early_blight": {
        "condition": "Early Blight (Alternaria solani)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Concentric ring target lesions on lower older leaves, yellowing surrounding tissue and causing leaf drop.",
        "immediate_actions": ["Prune bottom 12 inches of foliage to prevent soil splash."],
        "prevention_guidance": ["Mulch around base of plants; practice 3-year crop rotation."],
        "biological_management": ["Seedling treatment with Trichoderma viride."],
        "chemical_guidance": ["Apply chlorothalonil, mancozeb, or azoxystrobin starting at fruit set."],
        "sources": [{"title": "NC State Extension: Early Blight of Tomato", "url": "https://content.ces.ncsu.edu"}],
        "verification_date": "2025-10",
        "limitations": "Solanaceous field and tunnel crops.",
        "is_verified": True
    },
    "Tomato___Late_blight": {
        "condition": "Late Blight (Phytophthora infestans)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Large greasy brown blotches on leaves and stems with white mold on undersides during cool, damp weather.",
        "immediate_actions": ["Remove and bag entire infected plants immediately to protect neighbors."],
        "prevention_guidance": ["Avoid planting near potato fields; select resistant tomato hybrids."],
        "biological_management": ["Host resistance is essential; bio-pesticides ineffective in epidemics."],
        "chemical_guidance": ["Apply chlorothalonil protectively, or metalaxyl / cymoxanil curatively."],
        "sources": [{"title": "Cornell Vegetable MD Online: Late Blight of Tomato", "url": "https://vegetablemdonline.ppath.cornell.edu"}],
        "verification_date": "2025-10",
        "limitations": "High pathogen sporulation rate. Monitor national blight alerts.",
        "is_verified": True
    },
    "Tomato___Leaf_Mold": {
        "condition": "Leaf Mold (Passalora fulva)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Pale yellow patches on upper leaf surfaces with olive-green velvety mold on the underside; prevalent in high-humidity greenhouses.",
        "immediate_actions": ["Increase greenhouse ventilation and lower relative humidity below 85%."],
        "prevention_guidance": ["Space plants generously; water at soil level only."],
        "biological_management": ["Increase airflow and lower humidity."],
        "chemical_guidance": ["Spray copper-based fungicide or chlorothalonil."],
        "sources": [{"title": "University of Massachusetts Extension: Tomato Leaf Mold", "url": "https://ag.umass.edu"}],
        "verification_date": "2025-10",
        "limitations": "Predominantly greenhouse and high-tunnel tomato production.",
        "is_verified": True
    },
    "Tomato___Septoria_leaf_spot": {
        "condition": "Septoria Leaf Spot (Septoria lycopersici)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Numerous small circular spots with grayish-white centers, dark brown borders, and tiny black fruiting specks.",
        "immediate_actions": ["Pinch off lower spotted leaves."],
        "prevention_guidance": ["Mulch under plants to stop rain splash from soil."],
        "biological_management": ["Trichoderma soil inoculation and heavy organic mulching."],
        "chemical_guidance": ["Apply chlorothalonil, mancozeb, or copper fungicide every 7-10 days."],
        "sources": [{"title": "Missouri Botanical Garden: Septoria Leaf Spot of Tomato", "url": "https://www.missouribotanicalgarden.org"}],
        "verification_date": "2025-10",
        "limitations": "Humid summer field conditions.",
        "is_verified": True
    },
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "condition": "Two-Spotted Spider Mite (Tetranychus urticae)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Fine yellow stippling on leaf surfaces, bronzing, and delicate silk webbing on leaf undersides in hot dry weather.",
        "immediate_actions": ["Hose plants down with strong water spray to knock mites off."],
        "prevention_guidance": ["Avoid dusty field borders; maintain adequate soil moisture."],
        "biological_management": ["Release predatory mites (Phytoseiulus persimilis) or spray Neem oil 1%."],
        "chemical_guidance": ["Apply selective miticides (e.g. spiromesifen or bifenazate) covering leaf undersides."],
        "sources": [{"title": "UC IPM Pest Management: Tomato Spider Mites", "url": "https://ipm.ucanr.edu"}],
        "verification_date": "2025-10",
        "limitations": "Hot, dry climates and greenhouse crops.",
        "is_verified": True
    },
    "Tomato___Target_Spot": {
        "condition": "Target Spot (Corynespora cassiicola)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Brown circular lesions with faint concentric rings and yellow halos on foliage; sunken target-like lesions on fruit.",
        "immediate_actions": ["Prune lower canopy leaves for aeration."],
        "prevention_guidance": ["Avoid overhead irrigation; destroy old crop debris."],
        "biological_management": ["Mulching and pruning lower suckers."],
        "chemical_guidance": ["Apply azoxystrobin or chlorothalonil at first sign of lesions."],
        "sources": [{"title": "University of Florida IFAS: Target Spot of Tomato", "url": "https://edis.ifas.ufl.edu"}],
        "verification_date": "2025-10",
        "limitations": "Warm, humid tomato cultivation regions.",
        "is_verified": True
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "condition": "Tomato Yellow Leaf Curl Virus (TYLCV)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Severe leaf curling, cup-shaped leaves with yellow margins, stunted erect growth, transmitted by silverleaf whitefly.",
        "immediate_actions": ["Rogue and bag infected plants immediately to prevent whitefly acquisition."],
        "prevention_guidance": ["Install yellow sticky traps; plant TYLCV-resistant hybrids."],
        "biological_management": ["Spray Neem oil 1500 ppm or release Encarsia parasitoids."],
        "chemical_guidance": ["Vector control only: Spray pyriproxyfen or spiromesifen to control whiteflies."],
        "sources": [{"title": "UC IPM Guidelines: Tomato Yellow Leaf Curl", "url": "https://ipm.ucanr.edu"}],
        "verification_date": "2025-10",
        "limitations": "Cannot be cured once plant is infected. Focus on vector exclusion.",
        "is_verified": True
    },
    "Tomato___Tomato_mosaic_virus": {
        "condition": "Tomato Mosaic Virus (ToMV)",
        "crop": "Tomato",
        "category": "verified_disease",
        "symptoms_and_cause": "Mottled light and dark green mosaic pattern on leaves, leaf distortion, stunting, and internal brown necrosis of fruit.",
        "immediate_actions": ["Rogue and destroy infected plants; disinfect all stakes and tools."],
        "prevention_guidance": ["Wash hands with soapy water before handling plants; do not use tobacco near tomatoes."],
        "biological_management": ["Tool sanitation with 20% nonfat dry milk or 10% trisodium phosphate."],
        "chemical_guidance": ["No chemical cure exists for plant viruses."],
        "sources": [{"title": "University of Minnesota Extension: Tomato Mosaic Virus", "url": "https://extension.umn.edu"}],
        "verification_date": "2025-10",
        "limitations": "Mechanically transmitted by hands, tools, and seed. Strict sanitation required.",
        "is_verified": True
    },
}


def get_structured_guidance(label: str) -> Dict[str, Any]:
    """
    Establish a backward-compatible structured guidance schema containing:
    - condition and affected crop
    - symptoms and possible cause, where verified
    - immediate low-risk management actions
    - prevention guidance
    - biological management options
    - chemical guidance only when supported by authoritative sources
    - sources (title and URL)
    - verification date
    - limitations / applicability notes
    - is_verified status indicator
    """
    if not label or not isinstance(label, str):
        return {
            "condition": "Unknown",
            "crop": "Unknown",
            "category": "unverified",
            "symptoms_and_cause": None,
            "immediate_actions": ["Upload a clearer image of a single crop leaf."],
            "prevention_guidance": ["Monitor crops regularly."],
            "biological_management": None,
            "chemical_guidance": None,
            "sources": [],
            "verification_date": None,
            "limitations": "Input label is invalid or unspecified.",
            "is_verified": False
        }

    category = classify_condition_category(label)

    # 1. Parse crop and condition text
    parts = label.replace("___", "_").replace("__", "_").split("_")
    raw_crop = parts[0] if parts else "Plant"
    clean_crop_name = CROP_ALIASES.get(clean_text(raw_crop), raw_crop).capitalize()
    condition_name = " ".join(parts[1:]).strip().capitalize() if len(parts) > 1 else "Unknown Condition"

    # 2. Healthy category
    if category == "healthy":
        clean_crop_key = clean_text(raw_crop)
        norm_crop = CROP_ALIASES.get(clean_crop_key, clean_crop_key)
        crop_specific_text = CROP_HEALTHY_GUIDANCE.get(norm_crop, GENERAL_HEALTHY_GUIDANCE)

        return {
            "condition": "Healthy Foliage (No Visible Disease)",
            "crop": clean_crop_name,
            "category": "healthy",
            "symptoms_and_cause": "No foliar disease symptoms observed by the visual classifier.",
            "immediate_actions": [
                "Continue regular crop scouting across the field.",
                "Inspect lower canopy, stem bases, and leaf sheaths periodically for early pathogen signs."
            ],
            "prevention_guidance": [
                "Maintain balanced NPK fertilization and avoid excess nitrogen.",
                "Ensure proper soil moisture and field drainage.",
                "Maintain plant spacing for optimal canopy ventilation."
            ],
            "biological_management": None,
            "chemical_guidance": None,
            "sources": [
                {"title": "ICAR Good Agricultural Practices (GAP) Guidelines", "url": "https://icar.org.in"}
            ],
            "verification_date": "2025-10",
            "limitations": HEALTHY_DISCLAIMER,
            "is_verified": True
        }

    # 3. Post-harvest rotten produce
    if category == "post_harvest_rotten":
        return {
            "condition": "Post-Harvest Produce Decay",
            "crop": clean_crop_name,
            "category": "post_harvest_rotten",
            "symptoms_and_cause": "Post-harvest fungal or bacterial decay and spoilage on harvested produce. Not a treatable foliar crop infection.",
            "immediate_actions": [
                "Segregate and discard spoiled produce immediately to prevent cross-contamination.",
                "Do NOT consume spoiled produce; fungal mycotoxins and bacterial rot cannot be made safe by cooking or treatment."
            ],
            "prevention_guidance": [
                "Store produce in clean, dry, well-ventilated, temperature-appropriate facilities.",
                "Handle produce gently during harvesting and transit to avoid bruises, cuts, and punctures.",
                "Sanitize storage crates and packing bins between batches."
            ],
            "biological_management": None,
            "chemical_guidance": None,
            "sources": [
                {"title": "FAO Post-Harvest Quality & Food Safety Guidelines", "url": "https://www.fao.org"}
            ],
            "verification_date": "2025-10",
            "limitations": "Applies strictly to post-harvest harvested produce; spoiled produce cannot be restored.",
            "is_verified": True
        }

    # 4. Verified disease category
    if category == "verified_disease":
        sol_key = resolve_solution_key(label)
        if sol_key and sol_key in STRUCTURED_GUIDANCE_REGISTRY:
            return copy.deepcopy(STRUCTURED_GUIDANCE_REGISTRY[sol_key])

    # 5. Unverified / Fallback category
    return {
        "condition": condition_name,
        "crop": clean_crop_name,
        "category": "unverified",
        "symptoms_and_cause": None,
        "immediate_actions": [
            "Isolate symptomatic plant parts until diagnosis is confirmed by an agricultural extension specialist."
        ],
        "prevention_guidance": [
            "Maintain general field sanitation and avoid overhead irrigation on symptomatic foliage."
        ],
        "biological_management": None,
        "chemical_guidance": None,
        "sources": [],
        "verification_date": None,
        "limitations": "Guidance for this specific condition has not yet been verified with authoritative sources. Do not apply unverified chemical treatments. Consult your nearest Krishi Vigyan Kendra (KVK) or extension specialist.",
        "is_verified": False
    }


# ==============================================================================
# PHASE 2G: CENTRALIZED CHEMICAL-GUIDANCE SAFETY GATE & SANITIZATION
# ==============================================================================

# Regex patterns identifying chemical treatments, formulations, active ingredients,
# and dosages in legacy PlantVillage strings to prevent exposure when chemical advice is withheld.
LEGACY_CHEMICAL_PATTERNS = [
    r",?\s*apply fungicide\s*\([^)]*\)",
    r",?\s*apply fungicide like [a-zA-Z]+",
    r",?\s*apply triazole fungicide if severe",
    r",?\s*apply fungicides early",
    r",?\s*use fungicides like [a-zA-Z\s]+",
    r",?\s*use fungicides",
    r",?\s*apply myclobutanil",
    r",?\s*spray copper-based fungicide",
    r",?\s*spray copper fungicide",
    r",?\s*use copper fungicide",
    r",?\s*apply copper fungicide",
    r",?\s*apply copper sprays",
    r",?\s*use copper-based spray",
    r",?\s*apply chlorothalonil or mancozeb",
    r",?\s*apply metalaxyl fungicide",
    r",?\s*apply mancozeb or chlorothalonil",
    r",?\s*apply fungicide with metalaxyl",
    r",?\s*use miticide if needed",
    r",?\s*apply azoxystrobin or chlorothalonil",
    r",?\s*spray sulfur or neem oil",
    r",?\s*use mancozeb spray",
]


def sanitize_solution_text(text: str, allow_chemical: bool = True) -> str:
    """
    Sanitize a legacy solution string to ensure no chemical pesticide recommendations,
    active ingredients, or dosages are returned when chemical guidance is withheld.
    Preserves cultural and agronomic advice, replacing chemical instructions with a
    clear recommendation to consult a qualified local agricultural extension officer or KVK.
    """
    if not text or not isinstance(text, str):
        return text or ""
    if allow_chemical:
        return text

    # Case 1: Structured advisory containing 'Chemical' section
    if "Chemical" in text:
        pattern = r"\s*Chemical[^:]*:\s*.*?(?=(?:\s*Source:|$))"
        replacement = " Chemical guidance withheld under safety policy. Consult your local Krishi Vigyan Kendra (KVK) or agricultural extension officer. "
        sanitized = re.sub(pattern, replacement, text)
        sanitized = re.sub(r"\s+", " ", sanitized).strip()
        return sanitized

    # Case 1b: Vector management chemical section
    if "Vector Management" in text:
        pattern = r"\s*Vector Management:\s*.*?(?=(?:\s*Note:|\s*Source:|$))"
        replacement = " Vector chemical guidance withheld under safety policy. Consult your local Krishi Vigyan Kendra (KVK). "
        sanitized = re.sub(pattern, replacement, text)
        sanitized = re.sub(r"\s+", " ", sanitized).strip()
        return sanitized

    # Case 2: Legacy PlantVillage strings
    sanitized = text
    for pat in LEGACY_CHEMICAL_PATTERNS:
        sanitized = re.sub(pat, "", sanitized, flags=re.IGNORECASE)

    # Clean up punctuation: double commas, leading comma, trailing comma before period
    sanitized = re.sub(r",\s*,+", ",", sanitized)
    sanitized = re.sub(r"^\s*,\s*", "", sanitized)
    sanitized = re.sub(r",\s*\.", ".", sanitized)
    sanitized = re.sub(r"\s+", " ", sanitized).strip()

    if "healthy" not in text.lower() and "rotten" not in text.lower() and "no solution" not in text.lower():
        if not sanitized.endswith("."):
            sanitized += "."
        sanitized += " Chemical guidance withheld pending expert verification. Consult your local Krishi Vigyan Kendra (KVK) or agricultural extension officer."

    return sanitized


def evaluate_chemical_safety(
    label: Optional[str],
    confidence: Any,
    suitability: Any,
    structured_guidance: Optional[Dict[str, Any]] = None
) -> Tuple[bool, str]:
    """
    Centralized, fail-closed safety policy governing whether chemical guidance
    can be unlocked.

    Requirements for unlocking chemical guidance:
    1. Image suitability must be positively established (suitability dict with is_suitable == True).
    2. Confidence must be a valid, finite float >= 70.0% (never lowered).
    3. Condition category must be strictly 'verified_disease'.
    4. Structured guidance must be verified (is_verified == True) and contain authoritative chemical guidance.
    5. Any missing metadata, error, or exception results in fail-closed (chemical guidance withheld).

    Returns:
        (allow_chemical: bool, reason: str)
    """
    try:
        # 1. Suitability check: Must have valid suitability dict with is_suitable == True
        if not suitability or not isinstance(suitability, dict):
            return False, "Image suitability metadata is missing or malformed."

        if suitability.get("is_suitable") is not True:
            reason = suitability.get("reason") or "Image was deemed unsuitable for diagnosis."
            return False, f"Image suitability could not be established: {reason}"

        # 2. Confidence check: Must be a valid float >= 70.0%
        if confidence is None:
            return False, "Confidence score is missing."
        try:
            conf_val = float(confidence)
            if math.isnan(conf_val) or math.isinf(conf_val):
                return False, "Confidence score is not a finite number."
        except (ValueError, TypeError):
            return False, "Confidence score is invalid or malformed."

        if conf_val < 70.0:
            return False, f"Confidence score ({conf_val:.1f}%) is below the chemical safety threshold (70.0%)."

        # 3. Label check & Category check
        if not label or not isinstance(label, str):
            return False, "Prediction label is missing or invalid."

        category = classify_condition_category(label)
        if category != "verified_disease":
            if category == "healthy":
                return False, "Plant is assessed as healthy foliage; chemical treatment is not applicable."
            elif category == "post_harvest_rotten":
                return False, "Produce exhibits post-harvest decay; chemical crop treatments are unsafe and ineffective."
            else:
                return False, "Condition is unverified or lacks authoritative, peer-reviewed treatment backing."

        # 4. Structured guidance verification
        if not structured_guidance or not isinstance(structured_guidance, dict):
            return False, "Structured guidance is missing or malformed."

        if not structured_guidance.get("is_verified"):
            return False, "Condition guidance has not been verified against authoritative sources."

        chem_guidance = structured_guidance.get("chemical_guidance")
        if not chem_guidance or not isinstance(chem_guidance, (list, tuple)) or len(chem_guidance) == 0:
            return False, "No authoritative chemical treatment protocol exists for this condition."

        # All safety criteria satisfied
        return True, "All safety requirements met for verified disease chemical guidance."

    except Exception as e:
        # FAIL-CLOSED on any error during safety evaluation
        return False, f"Safety evaluation encountered an exception: {str(e)}"


def apply_chemical_safety_policy(
    prediction_dict: Dict[str, Any],
    suitability: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Enforces centralized fail-closed chemical guidance policy on a prediction response dictionary.
    Modifies prediction_dict in-place (and returns it) so that:
    1. If chemical advice is not authorized:
       - structured_guidance['chemical_guidance'] is set to None.
       - structured_guidance['limitations'] is updated with a farmer-friendly explanation
         and recommendation to consult an agricultural extension officer or local KVK.
       - 'solution' is sanitized to strip chemical pesticide names, dosages, and recommendations.
    2. If chemical advice is authorized:
       - structured_guidance and solution remain intact with required safety caveats.
    """
    try:
        label = prediction_dict.get("label")
        if not label:
            plant = prediction_dict.get("plant", "")
            disease = prediction_dict.get("disease", "")
            if plant and disease and plant != "Unknown" and disease != "Not detected":
                label = f"{plant}___{disease}"
            else:
                label = ""

        confidence = prediction_dict.get("confidence")
        sg = prediction_dict.get("structured_guidance")

        # Fallback to suitability in prediction_dict if not explicitly passed
        if suitability is None:
            if "is_suitable" in prediction_dict:
                suitability = {
                    "is_suitable": prediction_dict.get("is_suitable"),
                    "reason": prediction_dict.get("abstention_reason")
                }
            else:
                suitability = None

        allow_chemical, reason = evaluate_chemical_safety(
            label=label,
            confidence=confidence,
            suitability=suitability,
            structured_guidance=sg
        )

        if not allow_chemical:
            # Strip chemical guidance from structured_guidance
            if sg and isinstance(sg, dict):
                sg["chemical_guidance"] = None
                withheld_notice = (
                    "Chemical treatment guidance is withheld under CropSense safety policy. "
                    "Consult your local Krishi Vigyan Kendra (KVK) or agricultural extension officer for safe, verified advice."
                )
                current_lim = sg.get("limitations") or ""
                if withheld_notice not in current_lim:
                    if current_lim:
                        sg["limitations"] = f"{current_lim} {withheld_notice}"
                    else:
                        sg["limitations"] = withheld_notice

            # Sanitize solution string to strip any chemical pesticide names or dosages
            if "solution" in prediction_dict and prediction_dict["solution"]:
                prediction_dict["solution"] = sanitize_solution_text(
                    prediction_dict["solution"],
                    allow_chemical=False
                )

        return prediction_dict

    except Exception:
        # Fail-closed in case of any unhandled error
        if "structured_guidance" in prediction_dict and isinstance(prediction_dict["structured_guidance"], dict):
            prediction_dict["structured_guidance"]["chemical_guidance"] = None
        if "solution" in prediction_dict and isinstance(prediction_dict["solution"], str):
            prediction_dict["solution"] = (
                "Guidance withheld due to a safety evaluation check. "
                "Please consult your nearest Krishi Vigyan Kendra (KVK) or agricultural extension specialist."
            )
        return prediction_dict
