# CropSense — Preliminary AI Crop Leaf Disease Screening

CropSense is an academic web application for preliminary screening of crop leaf images using a local CPU-only PyTorch MobileNetV2 classifier. It combines conservative input suitability validation (including lightweight human-face and non-leaf rejection), verified duplicate-alias probability aggregation, fail-closed chemical safety policies, a searchable Supported Crops & Diseases catalog, and a bilingual (English/Hindi) interface served directly from FastAPI.

**Live Deployment:** https://cropsense-8uny.onrender.com/app/home.html  
**Health Endpoint:** https://cropsense-8uny.onrender.com/health  
**Production CORS Origin:** `https://cropsense-8uny.onrender.com`

> **Preliminary Screening Disclaimer:** CropSense is a **preliminary screening tool only** — not a definitive laboratory or agronomic diagnosis. It covers only the trained crops and conditions listed in the catalog and does **not** guarantee universal accuracy. Field lighting, cluttered backgrounds, overlapping symptoms, non-leaf scenes, and unseen crops or diseases may cause errors or abstentions. Always consult a qualified agronomist or local agricultural extension officer / KVK before applying any chemical treatment.

---

## Features

* **Leaf Disease Screening**: Classifies uploaded or camera-captured crop leaf images across **27 supported crops**, **134 raw model classes**, and **108 canonical conditions** (26 verified duplicate alias pairs merged automatically).
* **Input Suitability & Face/Non-Leaf Rejection**: Lightweight Pillow + NumPy pre-filter (256px analysis copy, < 4 MB peak Python RAM) rejects empty, corrupt, unsupported, blank, noisy, indoor, non-foliar, and human face/selfie images before inference with `"Please upload a clear image of a crop leaf."` and zero treatment advice.
* **Fail-Closed Chemical Safety Policy**: Withholds pesticide/chemical recommendations when images are unsuitable, confidence is insufficient, or authoritative peer-reviewed guidance is unavailable.
* **Supported Crops & Diseases Catalog**: Dynamically derived from `backend/classes.json` and `VERIFIED_EQUIVALENT_PAIRS` — searchable (EN/HI/alias), expandable crop-wise list with counts, merged alias tags, suitable-image guide, and rejection explanations.
* **Bilingual Interface (English & Hindi)**: Instant client-side switching across analysis results, history, catalog, guides, and safety disclaimers.
* **Production Hardening**: `DEBUG=false` by default, incremental 5 MB upload limit (`HTTP 413`), `HTTP 503` degraded health checks, fail-closed protected `/history` and `/telemetry/abstentions` (`HTTP 403` without API key), `PERSIST_UPLOADS=false`, disabled misleading login forms, non-root Docker runtime, and single Uvicorn worker for Render's 512 MB free tier.

---

## Technology Stack

* **Backend**: Python 3.11, FastAPI `0.123.3`, Starlette `0.50.0`, Uvicorn `0.38.0`, Pydantic `2.12.5`, Pydantic Settings `2.14.2`, SQLAlchemy `2.0.46`, `psycopg2-binary 2.9.12`, `python-multipart 0.0.20`, `python-dotenv 1.2.1`, `requests 2.32.5`
* **ML & Image Processing**: PyTorch `2.10.0+cpu`, TorchVision `0.25.0+cpu` (MobileNetV2 architecture, CPU-only inference), Pillow `12.0.0`, NumPy `2.4.2`
* **Frontend**: Responsive HTML5, CSS3, Vanilla JavaScript (zero frontend build step; served statically at `/app`)
* **Database**: SQLite (ephemeral `/tmp/cropsense/cropsense_prod.db` on Render free tier; local `cropsense_app.db` in dev) or PostgreSQL via `DATABASE_URL`
* **Deployment & Containers**: Multi-stage Docker (`python:3.11-slim`, non-root user uid `1000`), Render Blueprint (`render.yaml`, `plan: free`, single Uvicorn worker)

---

## System Architecture & Prediction Workflow

```text
Browser (/app/home.html, EN/HI)
        │  POST /predict (multipart image, ≤ 5 MB)
        ▼
FastAPI (backend.main:app, 1 Uvicorn worker)
        │
        ├─ 1. Chunked Upload Limit Check (≤ 5 MB → else HTTP 413)
        ├─ 2. Input Suitability & Face/Non-Leaf Validator (256px PIL + NumPy)
        │       ├─ Empty / Corrupt / Unsupported Format → HTTP 400
        │       └─ Face / Selfie / Blank / Non-Foliar → Safe Abstention
        │          ("Please upload a clear image of a crop leaf.", no ML call, no treatment)
        ├─ 3. Leaf Pass-Through (backend/leaf_detector.py — no COCO YOLO cropping)
        ├─ 4. Preprocess (RGB, 224×224 BILINEAR)
        ├─ 5. MobileNetV2 CPU Inference (134 raw classes → 108 canonical classes via 26 alias pairs)
        ├─ 6. Confidence Gate (CONFIDENCE_THRESHOLD = 60.0%)
        ├─ 7. Structured Guidance & Fail-Closed Chemical Safety Policy
        └─ 8. Screening Notice Attached + Optional DB Record (PERSIST_UPLOADS=false keeps images off disk)
```

---

## Supported Model Coverage

Generated dynamically at runtime by `GET /supported-crops` from `backend/classes.json` and `VERIFIED_EQUIVALENT_PAIRS` (no hardcoded unsupported crops):

* **Supported crop categories:** **27** (Apple, Banana, Carrot, Cassava, Cherry, Chili, Coffee, Corn, Cucumber, Grape, Guava*, Jamun, Jujube, Lemon, Mango, Orange, Peach, Pepper bell*, Pomegranate, Potato, Rice, Soybean, Strawberry, Sugarcane, Tea, Tomato, Wheat)
* **Raw model classes:** **134**
* **Merged duplicate alias pairs:** **26**
* **Unique canonical conditions:** **108**

*\*Display normalization only for dataset spelling variants (`Gauva` → `Guava`, `Bellpepper` → `Pepper bell`); raw model labels and alias mappings are unchanged.*  
*Note: Some legacy trained classes represent post-harvest produce (`Healthy` / `Rotten`) rather than foliar diseases, and non-leaf produce photos may be rejected by the leaf-suitability filter.*

---

## Local Installation & Setup

```bash
git clone https://github.com/udiksha2005/crop-sense.git
cd crop-sense
git checkout model-improvement

python -m venv venv
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate

pip install -r backend/requirements-prod.txt
cp backend/.env.example .env
# For local development only, set DEBUG=true in .env if you want unauthenticated /history & /telemetry/abstentions

# Place the verified 134-class checkpoint at backend/crop_sense_model.pth
# Expected size: 9,829,643 bytes
# Expected SHA-256: cd3d7a003ec3a0550ebd98386f78cfb5e75a0541960c3a660ead56bc9a3d324a
python -m backend.utils.verify_model_artifact

# Start server (single worker)
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Open `http://127.0.0.1:8000/app/home.html`.

### Checkpoint Provisioning for Cloud / Docker Builds

Model weights are excluded from Git (`.gitignore`). During Docker builds, pass a direct HTTPS URL as build-time `MODEL_WEIGHTS_URL`. `backend/utils/download_weights.py` enforces HTTPS, download byte caps, SHA-256 + `(134, 1280)` classifier verification, and atomic replacement without printing signed URLs. The multi-stage `Dockerfile` keeps `MODEL_WEIGHTS_URL` strictly inside the builder stage so it never enters runtime image layers.

---

## API Endpoints

| Method & Path | Access | Purpose |
| :--- | :--- | :--- |
| `GET /` | Public | Service status and link to `/app/home.html` |
| `GET /app/home.html` | Public | Web UI (Leaf Analysis, Supported Crops, History tabs; EN/HI) |
| `GET /app/login.html` | Public | Disabled authentication notice (no user accounts active) |
| `GET /health`, `GET /api/v1/health` | Public | Returns HTTP `200` when healthy (`database: connected`, `model: loaded`), HTTP `503` when degraded |
| `GET /supported-crops`, `GET /api/v1/supported-crops` | Public | Exact catalog of 27 crops, 108 canonical classes, 134 raw classes, and 26 merged alias pairs |
| `POST /predict`, `POST /api/v1/predict` | Public | Leaf image screening (`image/jpeg`, `image/png`, max 5 MB → `413` if exceeded) |
| `GET /history`, `GET /api/v1/history` | Protected | Requires `X-History-Key` matching `HISTORY_API_KEY`; returns HTTP `403` publicly |
| `GET /telemetry/abstentions`, `GET /api/v1/telemetry/abstentions` | Protected | Requires `X-Telemetry-Key` matching `TELEMETRY_API_KEY`; returns HTTP `403` publicly |

---

## Preliminary Evaluation Summary & Limitations

Full details are documented in [reports/final_model_evaluation.md](reports/final_model_evaluation.md) (evaluated at commit `d8592e4`; commit `53520f8` adds read-only catalog display with no model/validator changes).

* **Controlled leaf benchmark (`tests/eval_dataset`, n = 36, 17 classes, PlantVillage provisional baseline):**
  * **Raw 134-class:** `55.56%` Top-1 (20/36), `100.00%` Top-3, Macro F1 `0.5882` *(all 16 mismatches are duplicate alias pairs)*.
  * **Canonical (alias-merged):** `100.00%` Top-1 (36/36), `100.00%` Top-3, Macro F1 `1.0000`.
  * **End-to-end (`validator + conf ≥ 60%`):** `94.44%` overall (34/36 answered, `100.00%` selective accuracy on answered images; 2 safe abstentions).
* **Input rejection gate (n = 114: 64 real leaves + 50 negatives including 13 synthetic faces/selfies/indoor/blank):**
  * Non-leaf rejection improved from **`60.00%` (30/50)** → **`92.00%` (46/50)** (+32.0 pp).
  * Synthetic faces/selfies/indoor/blank rejection improved from **`46.15%` (6/13)** → **`100.00%` (13/13)**.
  * Real leaf acceptance: **`96.88%` (62/64)** (2 severely necrotic/scorch leaves conservatively abstained).
  * Binary gate accuracy / F1: `82.46% / 0.8649` → **`94.74% / 0.9538`**.
* **Key Limitations:**
  * **Untested classes:** `91/108` canonical (`117/134` raw) classes are untested in `eval_dataset`; per-class support is small (`n = 2–3`).
  * **Possible training overlap:** No committed PlantVillage train/val/test split manifest exists, so real-world field accuracy will be lower than `100.00%`.
  * **Heuristic validator trade-off:** Designed for Render's 512 MB RAM ceiling (`3.43 MB` peak Python RAM on a 12 MP photo). Green non-crop objects (e.g., green apples, flowers, clover) can still pass color checks, and heavily necrotic leaves may be conservatively abstained.
  * **Render Free Tier limits:** 512 MB RAM, idle spin-down with ~30–60s cold starts, ephemeral `/tmp` SQLite database (history resets on restart/spin-down), and `PERSIST_UPLOADS=false` (no uploaded images retained).

---

## Deployment (Render Free Tier)

Deployment is managed via [render.yaml](render.yaml) (`plan: free`, Docker runtime, single Uvicorn worker, `healthCheckPath: /health`, `PERSIST_UPLOADS="false"`, `DEBUG="false"`, `ALLOW_PUBLIC_HISTORY="false"`, `DATABASE_URL=sqlite:////tmp/cropsense/cropsense_prod.db`, single-thread BLAS/OMP & `MALLOC_ARENA_MAX=2`).

Required dashboard environment variables:
* `MODEL_WEIGHTS_URL` — Direct HTTPS URL to the verified `crop_sense_model.pth`
* `ALLOWED_ORIGINS` — `https://cropsense-8uny.onrender.com` (exact origin, no trailing slash)

Auto-generated secrets in Render: `SECRET_KEY`, `TELEMETRY_API_KEY`, `HISTORY_API_KEY`.

```bash
# Local Docker build check
docker build \
  --build-arg MODEL_WEIGHTS_URL="https://<your-storage-url>/crop_sense_model.pth" \
  -t cropsense:prod .
```
