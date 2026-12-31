# CropSense — Preliminary AI Crop Leaf Disease Screening

CropSense is an academic web application that provides preliminary screening of crop leaf images using a local PyTorch MobileNetV2 classifier (134 classes) with input suitability checks, fail-closed chemical guidance policies, bilingual UI (English/Hindi), and FastAPI serving both the API and static frontend.

> **Important Limitation:** CropSense is a **preliminary screening tool only**, not a definitive laboratory or agronomic diagnosis. Field lighting, cluttered backgrounds, overlapping symptoms, non-leaf scenes, and unseen crops or diseases may cause errors or abstentions. Always consult a qualified agronomist or agricultural extension officer before applying chemical treatments.

## Architecture

* **Backend**: FastAPI, SQLAlchemy, PyTorch (CPU-only in production), Pillow, NumPy
* **Frontend**: Static HTML/CSS/JS mounted at `/app` (redirects to `/app/home.html`)
* **Model**: MobileNetV2 (`backend/crop_sense_model.pth`, 134 classes, local CPU inference)
* **Leaf Detector**: Safe pass-through in `backend/leaf_detector.py` (no generic COCO YOLO cropping)
* **Uploads**: Disabled by default (`PERSIST_UPLOADS=false`) for public academic deployment so uploaded images are not retained on disk
* **Database**: Ephemeral SQLite database on `/tmp` for Render Free Tier (`sqlite:////tmp/cropsense/cropsense_prod.db`), or managed PostgreSQL via `DATABASE_URL`

## Model Checkpoint Provisioning

The trained checkpoint is excluded from Git (`.gitignore`). Do **not** commit model weights to the repository.

Expected verified artifact:
* Target path: `backend/crop_sense_model.pth`
* Exact size: `9,829,643` bytes
* SHA-256: `cd3d7a003ec3a0550ebd98386f78cfb5e75a0541960c3a660ead56bc9a3d324a`
* Classifier head shape: `(134, 1280)`

For cloud/CI builds, upload `backend/crop_sense_model.pth` to private or controlled HTTPS object storage (e.g., Cloudflare R2, S3 presigned URL, or GCS) and pass the direct HTTPS URL as the build-time `MODEL_WEIGHTS_URL` argument. `backend/utils/download_weights.py` enforces HTTPS, size caps, SHA-256 verification, and atomic replacement without printing URLs/tokens.

Verify local artifacts anytime:
```bash
python -m backend.utils.verify_model_artifact
```

## Local Setup

```bash
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate

pip install -r backend/requirements-prod.txt
cp backend/.env.example .env
# Edit .env (set DEBUG=true only for local development if you want unauthenticated /history and /telemetry/abstentions)

# Place verified backend/crop_sense_model.pth locally, then verify:
python -m backend.utils.verify_model_artifact

# Start server (single worker):
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Open `http://127.0.0.1:8000/app/home.html`.

## Security Defaults & Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `DEBUG` | `false` | Fail-closed production mode; keep `false` publicly |
| `DATABASE_URL` | `sqlite:///./cropsense_app.db` | Set to `sqlite:////tmp/cropsense/cropsense_prod.db` on Render Free Tier |
| `UPLOAD_DIRECTORY` | `backend/uploads` | Private storage path (unused while `PERSIST_UPLOADS=false`) |
| `PERSIST_UPLOADS` | `false` | Keeps user-uploaded images off disk in public academic deployment |
| `MAX_UPLOAD_SIZE` | `5242880` | 5 MB hard upload cap enforced incrementally (returns HTTP `413`) |
| `CONFIDENCE_THRESHOLD` | `60.0` | Low-confidence abstention threshold (%) |
| `ALLOWED_ORIGINS` | localhost dev list | Set to `https://<your-domain>` in production |
| `TELEMETRY_API_KEY` | unset | Required via `X-Telemetry-Key` for `/telemetry/abstentions` in prod |
| `HISTORY_API_KEY` | unset | Required via `X-History-Key` for `/history` in prod |
| `ALLOW_PUBLIC_HISTORY` | `false` | Keep `false` publicly; per-user accounts/login are disabled |
| `MODEL_WEIGHTS_URL` | unset | Build-time only HTTPS URL for `crop_sense_model.pth` |

## API Endpoints

* `GET /` — Service status and `/app/home.html` link
* `GET /app/home.html` — Web UI (English & Hindi)
* `GET /app/login.html` — Disabled authentication notice (no user accounts active)
* `GET /health` & `GET /api/v1/health` — Returns HTTP `200` when healthy (`database: connected`, `model: loaded`), HTTP `503` when degraded
* `POST /predict` & `POST /api/v1/predict` — Leaf image screening (`image/jpeg`, `image/png`, max 5 MB)
* `GET /history` & `GET /api/v1/history` — Protected (`X-History-Key`); HTTP `403` publicly
* `GET /telemetry/abstentions` & `GET /api/v1/telemetry/abstentions` — Protected (`X-Telemetry-Key`); HTTP `403` publicly

## Docker Build & Run

```bash
docker build \
  --build-arg MODEL_WEIGHTS_URL="https://<your-storage-url>/crop_sense_model.pth" \
  -t cropsense:prod .

docker run --rm -p 8000:8000 \
  -e DEBUG=false \
  -e PERSIST_UPLOADS=false \
  -e ALLOW_PUBLIC_HISTORY=false \
  -e ALLOWED_ORIGINS="https://<your-domain>" \
  -e TELEMETRY_API_KEY="<strong-random-key>" \
  -e HISTORY_API_KEY="<strong-random-key>" \
  cropsense:prod
```

The multi-stage `Dockerfile` keeps `MODEL_WEIGHTS_URL` strictly inside the builder stage so it never enters runtime image layers or environment metadata, installs CPU-only PyTorch wheels, sets single-thread/low-arena memory caps (`OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MALLOC_ARENA_MAX=2`), runs as non-root `cropsense` (uid 1000), and runs one Uvicorn worker (`--workers 1`).

## Render Free Tier Deployment

1. Host the verified `backend/crop_sense_model.pth` at a direct HTTPS URL.
2. Push only the intended production files to GitHub.
3. In Render: **New → Blueprint** and select this repository (`render.yaml`, configured with `plan: free` and no persistent disk).
4. Set `MODEL_WEIGHTS_URL` (HTTPS URL to checkpoint) and `ALLOWED_ORIGINS` (`https://<service>.onrender.com`) in Render environment settings.
5. Deploy and probe: `/health` (`200`), `/app/home.html` (`200`), `/history` (`403` without key), `/telemetry/abstentions` (`403` without key), `/predict` with a valid leaf image (`200`) and >5 MB file (`413`).

### Free-Tier Limitations

* **Ephemeral database**: `/tmp/cropsense/cropsense_prod.db` is wiped whenever the instance restarts, redeploys, or spins down. Prediction history and abstention records do **not** persist across restarts. (Use a managed PostgreSQL database or a paid persistent disk if persistence is needed.)
* **No stored uploads**: `PERSIST_UPLOADS=false` keeps uploaded images off disk entirely.
* **512 MB RAM ceiling**: PyTorch CPU + MobileNetV2 + FastAPI fits tightly in 512 MB with one Uvicorn worker (`--workers 1`) and single-threaded BLAS/OpenMP. Very high-resolution images (even under the 5 MB compressed JPEG limit) expand into large float32 NumPy arrays during input validation and can trigger OOM restarts.
* **Cold starts & idle spin-down**: Free web services spin down after inactivity; the first request after sleep incurs container wake-up plus PyTorch/model import latency (~30–60+ seconds).
