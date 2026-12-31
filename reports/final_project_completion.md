# CropSense — Final Project Completion Report

**Project:** CropSense — Preliminary AI Crop Leaf Disease Screening  
**Branch:** `model-improvement`  
**Deployed Commit:** `53520f8` (`feat: add bilingual Supported Crops and Diseases catalog section`)  
**Live Deployment URL:** https://cropsense-8uny.onrender.com/app/home.html  
**Completion Date:** 2026-12-31

---

## 1. Completed Features

* **Core Leaf Disease Screening Pipeline:** FastAPI + PyTorch MobileNetV2 (CPU-only, local inference, zero external inference API dependency) across **27 crops**, **134 raw classes**, and **108 canonical conditions** (26 verified duplicate alias pairs merged via `ALIAS_TO_CANONICAL_MAP`).
* **Input Suitability & Face/Non-Leaf Rejection (`d8592e4`):** Lightweight Pillow + NumPy pre-filter operating on a 256px analysis copy (< 4 MB peak Python RAM) with cross-tone BT.601 YCbCr/HSV skin checks, center-framing rules, and true green foliar chromaticity checks. Rejects unsuitable images with `"Please upload a clear image of a crop leaf."`, skips MobileNetV2 inference, and withholds all treatment advice.
* **Fail-Closed Chemical Safety Policy:** Strips/withholds chemical recommendations whenever input suitability fails, confidence is below policy threshold, or peer-reviewed guidance is unavailable.
* **Supported Crops & Diseases Catalog (`53520f8`):** Dynamic read-only API (`GET /supported-crops`, `GET /api/v1/supported-crops`) and responsive UI tab with summary stat pills (`27 / 108 / 134 / 26`), live search (EN/HI/alias), expandable crop-wise accordions, merged alias notes, suitable-image guide, rejection explanations, and preliminary-screening disclaimer.
* **Bilingual UI (English & Hindi):** Instant client-side switching across analysis results, history, catalog, guides, disclaimers, and error states.
* **Production Hardening & Free-Tier Deployment (`629ba8f`, `782d623`, `e91e67e`):**
  * Multi-stage CPU-only Dockerfile (`torch==2.10.0+cpu`, `torchvision==0.25.0+cpu`), non-root `cropsense` (uid `1000`), build-time-only `MODEL_WEIGHTS_URL`, single Uvicorn worker (`--workers 1`), `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MALLOC_ARENA_MAX=2`.
  * `DEBUG=false`, `PERSIST_UPLOADS=false`, `ALLOW_PUBLIC_HISTORY=false` by default.
  * Incremental 5 MB upload cap (`HTTP 413`), `HTTP 503` degraded health checks, constant-time API-key protection (`HTTP 403` publicly) on `/history` and `/telemetry/abstentions`.
  * Cross-platform LF-normalized SHA-256 verification for `classes.json` and `solutions.json` while retaining strict raw binary SHA-256 verification on `crop_sense_model.pth`.
  * Disabled misleading login/sign-up forms (`frontend/login.html`, `frontend/script/login.js`).
  * Render Blueprint (`render.yaml`, `plan: free`, ephemeral `/tmp/cropsense/cropsense_prod.db`).

---

## 2. Verification & Test Results

### Local Automated Checks

| Suite / Check | Result | Notes |
| :--- | :--- | :--- |
| `node tests/test_frontend_render.js` | **36/36 passed** | Covers XSS escaping, safe URLs, guidance categories, history, EN/HI i18n, dynamic backend URL, and Supported Crops catalog (Tests 32–36) |
| `python -m unittest tests.test_model_provisioning -v` | **9/9 passed** | Verifies checkpoint hash/size/shape, atomic staging, missing URL fail-fast, and `classes.json`/`solutions.json` SHA-256 checks |
| Backend closure suite (synchronous) | **8/8 passed** | `verify_model_artifact`, `catalog_service` (`27/108/134/26`), fail-closed defaults & 403 security guards, `/health` & `/api/v1/health` 200/503, 5 MB upload HTTP 413, traversal & HTTPS guards, fresh SQLite schema init, input validation + leaf E2E |
| Input validation regression suite (`tests/test_input_validation_and_abstention.py`) | **11/11 passed** | Updated 2 outdated assertions (`"crop leaf foliage"` → `"Please upload a clear image of a crop leaf."`); executed synchronously due to Windows sandbox `TestClient` loopback block |
| Final evaluation (`reports/final_model_evaluation.md`) | **Complete** | Canonical accuracy `100.00%` (36/36 provisional PV subset); raw `55.56%` Top-1 / `100.00%` Top-3; E2E `94.44%` (`100.00%` selective accuracy on 34 answered); non-leaf rejection improved `60.00%` → `92.00%`; synthetic faces/selfies/indoor/blank `100.00%` (13/13) |

### Live Render Deployment Verification (`https://cropsense-8uny.onrender.com`)

| Probe | Status | Observed Result |
| :--- | :---: | :--- |
| `GET /health` | ✅ **HTTP 200** | `{"status":"healthy","database":"connected","model":"loaded","version":"1.0.0"}` |
| `GET /supported-crops` | ✅ **HTTP 200** | `{"crop_count":27,"canonical_class_count":108,"raw_class_count":134,"duplicate_alias_pairs_count":26}` |
| `GET /history` (no key) | ✅ **HTTP 403** | Protected (`X-History-Key` required) |
| `GET /telemetry/abstentions` (no key) | ✅ **HTTP 403** | Protected (`X-Telemetry-Key` required) |
| `OPTIONS /predict` (`Origin: https://cropsense-8uny.onrender.com`) | ⚠️ **HTTP 400** | `Access-Control-Allow-Origin: None` — see action item below |
| `OPTIONS /predict` (`Origin: https://evil.example.com`) | ✅ **HTTP 400** | `Access-Control-Allow-Origin: None` (properly blocked) |

> **Action Item — `ALLOWED_ORIGINS` on Render:** The live preflight check returned `HTTP 400` for `Origin: https://cropsense-8uny.onrender.com`. Same-origin browser requests from `/app/home.html` work normally, but verify in the Render dashboard that `ALLOWED_ORIGINS` is set to the **exact** origin `https://cropsense-8uny.onrender.com` (no trailing slash, no `/app/home.html` path, no extra spaces).

---

## 3. Security & Repository Hygiene Audit

* **Tracked risky files (`git ls-files`):** **None** — zero `.env`, `.db`/`.sqlite`, `.pth`/`.pt`, `.bak`, `.log`, `uploads/`, datasets, or research directories (`scratch/`, `curation/`, `experiments/`, `validator/`) are tracked.
* **Secret scan (candidate closure files):** **Clean** — zero API tokens, cloud keys, private keys, or outdated Google Drive links.
* **Unnecessary tracked legacy files (non-blocking, not deleted):**
  * `backend/_init.py` (empty typo filename; Python 3 works via namespace packages)
  * `backend/requirements.txt` (legacy dev dependencies including `ultralytics`/`opencv-python`; production Docker uses `backend/requirements-prod.txt`)
* **Local-only sensitive/private files (kept untracked/gitignored):**
  * `.env` (contains unused `HF_API_TOKEN` — remove/rotate locally if previously shared)
  * `cropsense_app.db`, `cropsense.db`, `backend/crop_sense_model.pth`, `yolov8n.pt`, `backend/uploads/`, `backend/logs/`
  * `tests/eval_dataset/`, `tests/pilot_dataset/` (kept local; not pushed)
  * `backend/*.bak`, `backend/experimental/`, `curation/`, `experiments/`, `scratch/`, `validator/`

---

## 4. Known Limitations

1. **Preliminary screening only:** Not a definitive laboratory or agronomic diagnosis; users must confirm with a qualified agronomist / KVK before applying chemical treatments.
2. **Evaluation coverage & possible training overlap:** `91/108` canonical (`117/134` raw) classes are untested in `eval_dataset` (`n = 36`, `support = 2–3` per class). Because `eval_dataset` comes from PlantVillage without a committed train/test split manifest, real-world field accuracy will be lower than `100.00%`.
3. **Heuristic validator trade-offs (512 MB RAM ceiling):** 4/50 negatives (green apple fruits, tomato flower, clover weed) still share green foliar color and can pass; 2/64 valid leaves with heavy necrosis/scorch (`corn_northern_leaf_blight_1.jpg`, `pos_pv_009_strawberry_scorch.jpg`) are conservatively abstained.
4. **Render Free Tier limits:** 512 MB RAM, idle spin-down (~30–60s cold starts), ephemeral `/tmp` SQLite DB (history resets on restart/spin-down), and `PERSIST_UPLOADS=false` (no uploaded images retained).
5. **No user accounts / authentication:** Login forms are intentionally disabled; `/history` and `/telemetry/abstentions` remain blocked (`403`) publicly.
6. **Sandbox test note:** `starlette.testclient.TestClient` and `asyncio.run` hang on this Windows sandbox loopback self-pipe; all affected tests were executed synchronously and core HTTP contracts were verified directly against live Render.

---

## 5. Exact Files Recommended for Final Closure Commit

No commit or push has been made. Recommended explicit list (documentation + verified unit tests only; excludes all datasets, research scripts, backups, and secrets):

* `README.md` (modified)
* `reports/final_model_evaluation.md` (new)
* `reports/final_project_completion.md` (new)
* `tests/test_frontend_render.js` (new — 36/36 passing)
* `tests/test_model_provisioning.py` (new — 9/9 passing)
* `tests/test_input_validation_and_abstention.py` (new — 11/11 passing)

All other untracked files (`curation/`, `experiments/`, `scratch/`, `validator/`, `backend/experimental/`, `backend/*.bak`, `tests/eval_dataset/`, `tests/pilot_dataset/`, and older phase reports/scripts) should remain uncommitted or be reviewed separately.
