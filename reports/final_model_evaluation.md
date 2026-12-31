# CropSense — Final Post-Fix Model & Input Validation Evaluation

**Evaluated commit:** `d8592e4` (`model-improvement`, post face/non-leaf rejection fix)  
**Deployed commit:** `53520f8` (live at `https://cropsense-8uny.onrender.com/app/home.html`; adds read-only Supported Crops & Diseases catalog with **zero** changes to model weights, `input_validation.py`, `ALIAS_TO_CANONICAL_MAP`, thresholds, or chemical safety rules, so all evaluation metrics below apply identically)  
**Comparison baseline:** `e91e67e` (pre-fix `backend/services/input_validation.py`, executed in memory via `git show`)  
**Model checkpoint:** `backend/crop_sense_model.pth` (MobileNetV2, 134 raw / 108 canonical classes, `9,829,643` bytes, SHA-256 `cd3d7a003ec3a0550ebd98386f78cfb5e75a0541960c3a660ead56bc9a3d324a`)  
**Confidence threshold:** `60.0%` (`CONFIDENCE_THRESHOLD`, unchanged)  
**Rights compliance:** Only openly licensed / existing authorized local datasets were used (`CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-3.0/4.0`, `CC BY 2.0`, `Public Domain`). **No rights-held datasets (e.g., RoCoLe) were used.**  
**Model/threshold changes:** None.

---

## 1. Executive Summary

| Area | Key Result |
| :--- | :--- |
| Input validation regression suite (`tests/test_input_validation_and_abstention.py`) | **11/11 passed** (2 outdated message assertions updated; run synchronously inside Windows sandbox due to `TestClient` loopback block) |
| Canonical disease classification (`eval_dataset`, n = 36, 17 classes) | **100.00%** Top-1, **100.00%** Top-3, Macro F1 = **1.0000** *(provisional — see training overlap caveat)* |
| Raw 134-class unmerged output (`eval_dataset`, n = 36) | **55.56%** Top-1 (20/36), **100.00%** Top-3 (36/36), Macro F1 = **0.5882** (all 16 errors are duplicate alias pairs) |
| End-to-end pipeline accuracy (`validator + conf ≥ 60%`) | Before: **97.22%** (35/36 answered, 100% selective accuracy) → After: **94.44%** (34/36 answered, **100.00%** selective accuracy) |
| Non-leaf rejection (all 50 negatives: real + synthetic faces/indoor/blank) | Before: **60.00%** (30/50, 20 FP) → After: **92.00%** (46/50, **4 FP**) |
| Synthetic faces/selfies/indoor/blank rejection (n = 13) | Before: **46.15%** (6/13, 7 FP) → After: **100.00%** (13/13, **0 FP**) |
| Valid leaf acceptance (n = 64: `eval_dataset` + `pilot_dataset`) | Before: **100.00%** (64/64) → After: **96.88%** (62/64, 2 FN) |
| Peak validation Python memory (12 MP `4000×3000` selfie) | **`3.43 MB`** (Render 512 MB RAM safe) |

---

## 2. Input Validation Regression Suite

Two outdated assertions in `tests/test_input_validation_and_abstention.py` (lines 61 and 85) were updated from `"crop leaf foliage"` to `"Please upload a clear image of a crop leaf."`.

All **11/11** regression checks passed (executed synchronously via `process_prediction` because `starlette.testclient.TestClient` hangs on the Windows sandbox loopback self-pipe):

1. `test_rotten_corn_cob_triggers_safe_abstention` — **PASS**
2. `test_urban_object_triggers_safe_abstention` — **PASS**
3. `test_valid_leaf_passes_suitability_and_predicts` — **PASS** (`backend/uploads/test/2.jpg`)
4. `test_empty_file_rejected_http_400` — **PASS**
5. `test_corrupt_non_image_file_rejected_http_400` — **PASS**
6. `test_unsupported_format_rejected` — **PASS**
7. `test_degenerate_dimensions_flagged_unsuitable` — **PASS**
8. `test_blank_solid_synthetic_image_abstained` — **PASS**
9. `test_schema_defaults_is_suitable_to_true_when_omitted` — **PASS**
10. `test_schema_accepts_explicit_abstained_fields` — **PASS**
11. `test_chemical_guidance_withheld_below_70_percent` — **PASS** (`potato_early_blight_1.jpg` canonical confidence = `98.59%`, `is_suitable = True`)

Separately verified in commit `d8592e4`: uploading an outdoor green-background selfie through `process_prediction` never invokes `predict_local`, sets `structured_guidance = None`, returns `plant = "Unknown"`, `disease = "Not detected"`, `confidence = 0.0`, `saved_to_history = False`, includes `"Please upload a clear image of a crop leaf."`, and appends `"Chemical guidance withheld..."` with zero pesticide/treatment terms.

---

## 3. Production-Aligned Disease Classification Metrics

**Dataset:** `tests/eval_dataset/manifest.json` — **36 labeled leaf images** across **17 classes** and 5 crops (Apple, Corn, Bell Pepper, Potato, Tomato), sourced from `spMohanty/PlantVillage-Dataset`.  
**Pipeline:** `detect_leaf` (pass-through) → `preprocess_image` (RGB, 224×224 BILINEAR) → `predict_local` (MobileNetV2 + 26-pair alias aggregation) → confidence threshold `60.0%`.

> **Critical Training-Overlap Disclosure:** The original `crop_sense_model.pth` was trained on PlantVillage without a committed train/val/test split manifest. Potential overlap between these 36 `eval_dataset` images and the model's training set **cannot be ruled out**. These metrics are a **verification baseline**, not proof of out-of-sample field generalization.

### 3.1 Summary Metrics

| Evaluation Mode | Sample Size | Top-1 Acc | Top-3 Acc | Selective Acc (Answered) | Macro Precision | Macro Recall | Macro F1 | Weighted F1 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Raw 134-class (no alias merge)** | 36 | **55.56%** (20/36) | **100.00%** (36/36) | N/A | 0.6471 | 0.5588 | 0.5882 | 0.5833 |
| **Canonical (26 alias pairs merged)** | 36 | **100.00%** (36/36) | **100.00%** (36/36) | N/A | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| **E2E Before Fix (`e91e67e`, ≥ 60%)** | 36 | **97.22%** (35/36) | 100.00% | **100.00%** (35/35) | 1.0000 | 0.9706 | 0.9804 | 0.9815 |
| **E2E After Fix (`d8592e4`, ≥ 60%)** | 36 | **94.44%** (34/36) | 100.00% | **100.00%** (34/34) | 1.0000 | 0.9412 | 0.9608 | 0.9630 |

*Every one of the 16 raw Top-1 mismatches is a verified duplicate alias pair (e.g., `Corn___Gray_Leaf_Spot` vs. `Corn__gray_leaf_spot`, `Pepper__bell___Bacterial_spot` vs. `Pepper_bell__bacterial_spot`, `Tomato_Early_blight` vs. `Tomato__early_blight`, `Potato___Early_blight` vs. `Potato__early_blight`). Zero cross-disease or cross-crop misclassifications occurred on this 36-image PlantVillage subset.*

### 3.2 Per-Class Metrics (Canonical vs. E2E Post-Fix, 17 Tested Classes)

| Canonical Class | Support | Raw Top-1 F1 | Canonical P / R / F1 | E2E Post-Fix P / R / F1 | Notes |
| :--- | ---: | ---: | :---: | :---: | :--- |
| `Apple__Healthy` | 2 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — |
| `Apple__rust` | 2 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — |
| `Apple__scab` | 2 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — |
| `Corn__common_rust` | 2 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — |
| `Corn__gray_leaf_spot` | 2 | 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | Raw split to `Corn___Gray_Leaf_Spot` |
| `Corn__healthy` | 2 | 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | Raw split to `Corn___Healthy` |
| `Corn__northern_leaf_blight` | 2 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / **0.50** / **0.67** | 1 validator abstention (`corn_northern_leaf_blight_1.jpg`) |
| `Pepper_bell__bacterial_spot` | 3 | 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | Raw split to `Pepper__bell___Bacterial_spot` |
| `Pepper_bell__healthy` | 3 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — |
| `Potato__Healthy` | 2 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / **0.50** / **0.67** | 1 low-conf abstention (`potato_none_2.jpg`, 56.17% < 60%) |
| `Potato__early_blight` | 2 | 0.67 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1 raw alias split |
| `Potato__late_blight` | 2 | 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | Raw split to `Potato___Late_Blight` |
| `Tomato__early_blight` | 2 | 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | Raw split to `Tomato_Early_blight` |
| `Tomato__healthy` | 2 | 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — |
| `Tomato__late_blight` | 2 | 0.67 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1 raw alias split |
| `Tomato__leaf_mold` | 2 | 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | Raw split to `Tomato_Leaf_Mold` |
| `Tomato__septoria_leaf_spot` | 2 | 0.67 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1 raw alias split |

### 3.3 Confusion Matrix (E2E Post-Fix Canonical, n = 36)

Because there were **0** cross-class misclassifications among answered predictions, the 17×17 canonical confusion matrix is strictly diagonal except for **2** abstentions routed to `ABSTAIN`:

| Ground Truth Class | Support | Predicted Correct | Misclassified (Other Class) | `ABSTAIN` | Abstention Cause |
| :--- | ---: | ---: | ---: | ---: | :--- |
| All 15 other tested classes | 32 | 32 | 0 | 0 | — |
| `Corn__northern_leaf_blight` | 2 | 1 | 0 | 1 | `corn_northern_leaf_blight_1.jpg` (validator: `possible_face_or_skin_dominated`; model pred would have been correct at 98.12%) |
| `Potato__Healthy` | 2 | 1 | 0 | 1 | `potato_none_2.jpg` (confidence `56.17% < 60.0%`; model pred would have been correct) |
| **Total** | **36** | **34** | **0** | **2** | — |

### 3.4 Raw Alias-Level Mismatches (16/36)

All 16 raw mismatches were between verified equivalent alias pairs (resolved cleanly by `ALIAS_TO_CANONICAL_MAP`):

* `corn_gray_leaf_spot_{1,2}.jpg`: `Corn__gray_leaf_spot` → `Corn___Gray_Leaf_Spot` (canonical: 97.43%, 99.25%)
* `corn_none_{1,2}.jpg`: `Corn__healthy` → `Corn___Healthy` (canonical: 99.73%, 99.24%)
* `potato_early_blight_1.jpg`: `Potato__early_blight` → `Potato___Early_blight` (raw 54.84% → canonical 98.59%)
* `potato_late_blight_{1,2}.jpg`: `Potato__late_blight` → `Potato___Late_Blight` (canonical: 99.91%, 99.76%)
* `bell_pepper_bacterial_spot_{1,2,3}.jpg`: `Pepper_bell__bacterial_spot` → `Pepper__bell___Bacterial_spot` (canonical: 99.19%, 97.68%, 100.0%)
* `tomato_early_blight_{1,2}.jpg`: `Tomato__early_blight` → `Tomato_Early_blight` (canonical: 93.08%, 99.99%)
* `tomato_late_blight_2.jpg`: `Tomato__late_blight` → `Tomato_Late_blight` (canonical: 90.95%)
* `tomato_leaf_mold_{1,2}.jpg`: `Tomato__leaf_mold` → `Tomato_Leaf_Mold` (canonical: 99.99%, 99.97%)
* `tomato_septoria_leaf_spot_2.jpg`: `Tomato__septoria_leaf_spot` → `Tomato_Septoria_leaf_spot` (raw 57.50% → canonical 99.92%)

---

## 4. Input Rejection Performance (Before vs. After `d8592e4`)

Evaluated across **114 images**: **64 real positive leaves** (`eval_dataset` 36 + `pilot_dataset` 28) and **50 non-leaf negatives** (`eval_dataset` OOD 4 + `pilot_dataset` 33 + 13 synthetic face/selfie/indoor/blank test cases).

### 4.1 Overall Binary Gate Metrics (Positive = Leaf Accepted, Negative = Non-Leaf Rejected)

| Metric | Before Fix (`e91e67e`) | After Fix (`d8592e4`) | Change |
| :--- | ---: | ---: | ---: |
| **True Positives (leaves accepted)** | 64 / 64 | 62 / 64 | −2 |
| **False Negatives (leaves wrongly rejected)** | 0 / 64 | 2 / 64 | +2 |
| **True Negatives (non-leaves rejected)** | 30 / 50 | 46 / 50 | **+16** |
| **False Positives (non-leaves wrongly accepted)** | 20 / 50 | 4 / 50 | **−16** |
| **Leaf Acceptance Rate (TPR / Recall)** | 100.00% | **96.88%** | −3.12 pp |
| **Non-Leaf Rejection Rate (TNR / Specificity)** | 60.00% | **92.00%** | **+32.00 pp** |
| **Real-Only Non-Leaf Rejection Rate (n = 37)** | 64.86% (24/37) | **89.19%** (33/37) | **+24.32 pp** |
| **Overall Binary Accuracy** | 82.46% (94/114) | **94.74%** (108/114) | **+12.28 pp** |
| **Precision (Accepted = Actual Leaf)** | 76.19% (64/84) | **93.94%** (62/66) | **+17.75 pp** |
| **F1 Score** | 0.8649 | **0.9538** | **+0.0889** |

### 4.2 Breakdown by Category

| Category | n | Type | Before (`e91e67e`) | After (`d8592e4`) | Remaining FP / FN |
| :--- | ---: | :--- | :---: | :---: | :--- |
| `eval_positive_leaves` | 36 | Leaf | 36/36 accepted | **35/36 accepted** | FN: `corn_northern_leaf_blight_1.jpg` |
| `pilot_positive_leaf` (incl. PlantDoc field) | 28 | Leaf | 28/28 accepted | **27/28 accepted** | FN: `pos_pv_009_strawberry_scorch.jpg` |
| `eval_ood_negatives` | 4 | Non-leaf | 3/4 rejected | **3/4 rejected** | FP: `negative_apple_fruit.jpg` |
| `pilot_general_negative` (people, cow, sheep) | 3 | Non-leaf | 2/3 rejected | **3/3 rejected** | None (now rejects `neg_gen_003_dairy_cow.jpg`) |
| `pilot_hard_agricultural_negative` | 24 | Non-leaf | 13/24 rejected | **21/24 rejected** | FP: `neg_agri_001_apple_fruit.jpg`, `neg_agri_018_tomato_flower.jpg`, `neg_agri_023_clover_lawn_weed.jpg` |
| `pilot_synthetic_negative` | 6 | Non-leaf | 6/6 rejected | **6/6 rejected** | None |
| `synthetic_face_indoor_blank` | 13 | Non-leaf | 6/13 rejected | **13/13 rejected** | None (7 newly caught: light/medium/brown/beige/tungsten faces, outdoor green-bg & dark-skin selfies, green-shirt selfie, indoor beige desk) |

### 4.3 Newly Eliminated False Positives (16 Total)

* **Hard agricultural negatives (8):** `neg_agri_003_corn_ear.jpg`, `neg_agri_006_banana_fruit.jpg`, `neg_agri_009_pear_fruit.jpg`, `neg_agri_012_lemon_fruit.jpg`, `neg_agri_019_bark_texture_wood.jpg`, `neg_agri_020_rough_bark_macro.jpg`, `neg_agri_024_pruning_shears.jpg`, `neg_agri_025_garden_trowel.jpg`
* **General negative (1):** `neg_gen_003_dairy_cow.jpg`
* **Synthetic faces / selfies / indoor (7):** `face_light_beige_wall`, `face_medium_tungsten`, `face_brown_beige_wall`, `selfie_outdoor_green_bg`, `selfie_dark_green_bg`, `selfie_green_shirt`, `indoor_desk_beige_tan`

### 4.4 Remaining Disclosed Errors

* **False Positives (4/50 non-leaves still accepted):**
  1. `negative_apple_fruit.jpg` (green fruit)
  2. `neg_agri_001_apple_fruit.jpg` (green fruit)
  3. `neg_agri_018_tomato_flower.jpg` (green calyx/foliage dominates image)
  4. `neg_agri_023_clover_lawn_weed.jpg` (non-crop green clover foliage)
  *(All 4 share genuine green foliar chromaticity; pure color/spatial heuristics cannot reliably separate green fruits, weeds, or flowers from crop leaves.)*
* **False Negatives (2/64 valid leaves abstained safely):**
  1. `corn_northern_leaf_blight_1.jpg` (heavy brown necrosis + warm tan PlantVillage backdrop triggered `possible_face_or_skin_dominated`)
  2. `pos_pv_009_strawberry_scorch.jpg` (reddish-purple scorch + tan backdrop triggered `possible_face_or_skin_dominated`)
  *(Both fail safely with `"Please upload a clear image of a crop leaf."` and zero treatment guidance — intentional conservative trade-off to block human faces/selfies on the live public service.)*

---

## 5. Coverage Gaps & Key Limitations

1. **Untested classes:**
   * **Raw model space:** **117 / 134** classes (87.3%) are untested in `eval_dataset`.
   * **Canonical semantic space:** **91 / 108** classes (84.3%) are untested in `eval_dataset`.
   * Only **17** canonical classes across 5 crops (Apple, Corn, Bell Pepper, Potato, Tomato) have ground-truth accuracy metrics here; `support = 2–3` per class is too small for narrow confidence intervals.
2. **Possible training overlap:** `eval_dataset` images originate from `spMohanty/PlantVillage-Dataset`, which is the same source family documented for training `crop_sense_model.pth`. No committed train/test split manifest exists, so real-world field accuracy will be lower than `100.00%`.
3. **Synthetic face tests vs. real-world selfies:** Only **1** real human photo (`neg_gen_001_people_outdoor.jpg`) exists in the authorized local fixtures (rejected both before and after). The 13 synthetic face/selfie/indoor/blank cases cover diverse skin tones and green backgrounds, but real smartphone selfies should still be spot-checked live on Render.
4. **Heuristic validator trade-off (512 MB RAM constraint):** No CNN/Haar/MediaPipe face detector is bundled in `requirements-prod.txt` so the container stays within Render's free 512 MB RAM limit (`3.43 MB` peak validation memory for a 12 MP photo). Edge cases (e.g., heavily backlit faces in dense greenery, close-up green objects, or severely necrotic brown leaves) remain subject to heuristic limits.
5. **Preliminary screening only:** Output must never be treated as a definitive laboratory diagnosis; the chemical safety policy withholds treatment guidance whenever suitability fails, confidence is below threshold, or guidance is unverified.
