# OLARA AI Waste Scanner — Phase 0 Codebase & Hardware Audit Report

**Audit Date:** 2026-12-03  
**Scope:** Read-only inspection of existing OLARA AI Waste Scanner architecture, persistence, routes, dependencies, automated tests, and local compute environment. No production files were modified during this audit.

---

## 1. Executive Summary

OLARA's current AI Waste Scanner (`GET /scan`) runs **entirely client-side in the browser** via CDN-hosted **TensorFlow.js 4.22.0** using generic pretrained **MobileNet v2** (ImageNet-1000) and **COCO-SSD** (`mobilenet_v2` backbone, COCO-80). Predictions are mapped to OLARA's 54 official Indonesian waste materials via a hardcoded substring array (`KEYWORD_TO_OFFICIAL_ID`), with a pixel-RGB fallback (`heuristicColorAnalysis`).

While the Laravel persistence, UI workflow, Eco-Points integration, and Pickup/Drop-off redirections are clean, tested, and functional, the **ML inference layer is a prototype heuristic rather than a domain-trained waste classifier**. It cannot reliably separate waste materials (e.g., PET vs. HDPE, OCC cardboard vs. duplex, aluminum cans vs. steel cans, contaminated vs. clean plastics), artificially inflates confidence scores (`>= 75%`), fabricates material guesses on unknown/non-waste images instead of abstaining, and labels all COCO-SSD bounding boxes with the single top global prediction.

---

## 2. Files Inspected

| Component | File Path | Role in Current System |
| :--- | :--- | :--- |
| Scanner Controller | `app/Http/Controllers/AiScannerController.php` | Serves `/scan`, defines 54 official materials (`getWasteMaterialsList()`), persists scans (`saveAnalysis()`), awards Eco-Points, handles redirects |
| Scanner View & JS | `resources/views/scanner/index.blade.php` | Camera/upload UI, loads TFJS + MobileNet + COCO-SSD, runs `runDetection()`, maps `KEYWORD_TO_OFFICIAL_ID`, manages manual selector & form submission |
| Model | `app/Models/WasteAnalysis.php` | Eloquent model for `waste_analyses` table (`belongsTo(User::class)`) |
| Migration | `database/migrations/2026_09_19_000002_create_waste_analyses_table.php` | Schema for `waste_analyses` |
| User Model | `app/Models/User.php` | `addPoints()`, `deductPoints()`, `updateRecyclerLevel()` (applies `1.2x` multiplier for `premium` tier) |
| Routes | `routes/web.php` | `GET /scan` (`scanner.index`) and `POST /scan/save` (`scanner.save`) inside `auth` middleware |
| Tests | `tests/Feature/OlaraCoreTest.php` | Verifies `POST /scan/save` persistence and `+10` Eco-Points (`scan_bonus`) |
| Dependencies | `composer.json`, `package.json`, `phpunit.xml`, `.gitignore` | Laravel 13.17, Pest 5.2, Tailwind CSS 4.0, Vite 8.0 |

---

## 3. Current Production Inference & Persistence Flow

### 3.1 How Predictions Are Generated (`resources/views/scanner/index.blade.php`)
1. On `DOMContentLoaded`, `loadAiModels()` loads three scripts from jsDelivr CDN:
   - `@tensorflow/tfjs@4.22.0`
   - `@tensorflow-models/mobilenet@2.1.1` (`{ version: 2, alpha: 1.0 }`)
   - `@tensorflow-models/coco-ssd@2.2.3` (`{ base: 'mobilenet_v2' }`)
2. Users either activate live rear camera (`navigator.mediaDevices.getUserMedia`, which triggers `#cameraHelpModal` on insecure HTTP contexts like `http://olara.test`) or upload an image file via `#cameraFileInput`.
3. `captureAndDetect()` / `handleFileUpload()` draws the image onto an off-screen `<canvas>` and calls `runDetection(imageCanvas, imgW, imgH)`:
   - Runs `cocoModel.detect(imageCanvas)` (COCO-80 bounding boxes).
   - Runs `mobilenetModel.classify(imageCanvas, 6)` (top-6 ImageNet-1000 labels).
   - Calls `resolveWasteCandidates(cocoDets, mobilenetPredictions, imageCanvas)`.

### 3.2 How Predictions Map to Official Material IDs
- `AiScannerController::getWasteMaterialsList()` returns **54 official material definitions** (IDs `1–20`, `22–43`, `45–56`; IDs `21` and `44` are absent).
- Blade embeds this list into JS as `OFFICIAL_WASTE_MATERIALS` and indexes it in `OFFICIAL_MATERIALS_MAP`.
- `resolveWasteCandidates()` loops over MobileNet labels and COCO-SSD classes, checking `lowerLabel.includes(kw)` against `KEYWORD_TO_OFFICIAL_ID` (which only maps **38 of the 54 IDs**).
- If neither model yields a keyword match, `heuristicColorAnalysis(canvas)` computes average RGB pixel values and returns one of 3 hardcoded guesses:
  - Brown/warm pixels -> ID `1` (`Kardus`, confidence `88%`)
  - Bright neutral/grey pixels -> ID `7` (`Kaleng`, confidence `85%`)
  - Blue/green-dominant pixels -> ID `13` (`Pet Bening`, confidence `86%`)
  - Anything else -> ID `1` (`Kardus`, confidence `82%`)

### 3.3 How Confidence, Prices, Contamination & Recommendations Are Calculated
- **Confidence**:
  - MobileNet branch (`line 764`): `Math.round(Math.min(99, Math.max(75, pred.probability * 100)))` — floored at **75%**.
  - COCO-SSD branch (`line 789`): `Math.round(Math.min(99, Math.max(78, det.score * 100)))` — floored at **78%**.
  - Heuristic branch: hardcoded `82%–88%`.
  - Manual dropdown selection (`onMaterialSelectChange`): hardcoded `98%`.
- **Prices, Contamination & Recommendations**:
  - Sourced directly from the matched item in `OFFICIAL_MATERIALS_MAP` (populated from `AiScannerController::getWasteMaterialsList()`).
  - Contamination percentage is static per material ID (e.g., `3%` for `Pet Bening`, `5%` for `Kardus`), not visually estimated from the photo.
  - Total estimated value is computed client-side as `Math.round(price_per_kg * weight_kg)` and recomputed server-side in `saveAnalysis()`.

### 3.4 How Scan Results Are Saved (`AiScannerController::saveAnalysis`)
- Endpoint: `POST /scan/save` (`scanner.save`, protected by `auth` middleware).
- Validates: `material_name`, `category`, `confidence_rate` (int), `contamination_rate` (int), `estimated_price_per_kg` (numeric), `weight_kg` (numeric, `min:0.1`), `has_scale_photo` (nullable), `recommendation` (nullable string), `action_type` (`pickup` | `dropoff` | `save`).
- Persists `WasteAnalysis` record with `status = 'analyzed'` and `total_estimated_value = round($weight * $price, 2)`.
- Awards **10 Eco-Points** (`$user->addPoints(10, 'scan_bonus', ...)`), which becomes `12` for `premium` users due to the `1.2x` tier multiplier in `User::addPoints()`.
- Redirects based on `action_type`:
  - `'pickup'` -> `route('pickup.index', ['category' => ..., 'weight' => ...])`
  - `'dropoff'` -> `route('dropoff.index', ['category' => ...])`
  - `'save'` / default -> `route('scanner.index')` with flash success message.

---

## 4. Critical Audit Findings & Technical Gaps

1. **Zero Waste-Domain Training**: ImageNet-1000 and COCO-80 do not include waste sorting classes (e.g., crushed PET vs. HDPE, duplex vs. corrugated cardboard, aluminum UBC vs. steel cans, multilayer sachets).
2. **Flawed Keyword Matching (`KEYWORD_TO_OFFICIAL_ID`)**:
   - Covers only **38 of 54** official IDs (16 IDs have no keyword entry at all).
   - Contains Indonesian strings (`'kardus'`, `'duplek'`, `'jelantah'`, `'pet bening'`, `'tutup galon'`, `'baju'`, `'ban bekas'`, `'kabel'`) that English MobileNet/COCO labels never output.
   - Naive `.includes(kw)` substring matching causes false positives (e.g., `'can'` matches `'candle'` / `'pelican'`; `'pot'` matches `'flowerpot'`; `'box'` matches `'mailbox'`).
3. **Misleading Confidence Scores & No Abstention**:
   - Raw probabilities of `0.02` are clamped to `75%` or `78%`.
   - `heuristicColorAnalysis()` guarantees a high-confidence material prediction even for blank walls, faces, keyboards, or unsupported materials. There is no `Unknown / Unsupported` state.
4. **Multi-Object Labeling Defect (`drawBoundingBoxes`, line 884)**:
   - When COCO-SSD returns up to 4 bounding boxes, every box is labeled with `${primaryCandidate.wasteInfo.name} (${primaryCandidate.confidence}%)` rather than classifying each cropped box individually.
5. **Unused `$recentAnalyses` Variable**:
   - `AiScannerController::index()` queries `$user->wasteAnalyses()->take(5)->get()`, but `scanner/index.blade.php` does not render `$recentAnalyses` (recent scan history is instead shown on `home/index.blade.php`).
6. **Scale Photo Checkbox vs. Backend Points Discrepancy**:
   - UI label states `Unggah Bukti Timbangan Digital (+10 Poin Tambahan)` (`line 304`), whereas `saveAnalysis()` awards flat `10` points regardless of `has_scale_photo` (only appending `[+Bonus Timbangan]` to the transaction description). **Existing backend Eco-Points logic and `OlaraCoreTest` expectations (`+10`) must be preserved unless explicitly changed by product rules.**
7. **Implicit `event` Global & Client-Submitted Price**:
   - `selectOfficialMaterialById(id)` (`line 1051`) uses implicit `event` without passing it as a parameter.
   - `POST /scan/save` accepts `estimated_price_per_kg` from hidden form inputs; keeping the form contract intact while preserving `AiScannerController::getWasteMaterialsList()` as the UI/authoritative dictionary ensures full backwards compatibility.

---

## 5. Preserved Functionality & Contracts (Non-Negotiable)

The following contracts MUST remain intact through all upgrades:
- `GET /scan` (`scanner.index`) and `POST /scan/save` (`scanner.save`) routes and `auth` middleware.
- `AiScannerController::getWasteMaterialsList()` 54-item schema (`id`, `name`, `category`, `price_per_kg`, `contamination`, `confidence`, `recommendation`, `image`) as the single source of truth for prices, contamination defaults, and sorting recommendations.
- `WasteAnalysis` Eloquent model and database schema.
- Flat `+10` Eco-Points (`scan_bonus`) on `POST /scan/save` and `OlaraCoreTest` assertions.
- Redirect flows (`pickup` with `category` & `weight`, `dropoff` with `category`, `save`).
- Existing scanner UI elements: live camera + `#cameraHelpModal`, file upload (`#cameraFileInput`), `#materialSearchInput`, `#materialSelectInput` (54 grouped items), `#quickCategoryChips`, `#weightInput` stepper, `#scalePhotoCheck`, and `#actionButtons`.
- Offline/CDN-failure graceful degradation to manual 1-click selection.

---

## 6. Baseline Automated Test Verification

Command run before any edits:
```bash
php artisan test --compact
```
- **Result:** `42 passed (210 assertions)` in `39.89s` (0 skipped, 0 failed).
- Includes `OlaraCoreTest` (`ai scanner page renders and can record waste analysis with scale photo bonus`), `MidtransPaymentTest`, `ProfileTest`, and `ExampleTest`.

---

## 7. Local Hardware & Software Environment Audit

| Resource | Observed Value | Implication for ML Pipeline |
| :--- | :--- | :--- |
| **CPU** | Intel(R) Core(TM) i5-10310U @ 1.70GHz (4 cores / 8 logical) | Lightweight backbones (`MobileNetV3-Small`, `MobileNetV2` alpha `0.35`–`1.0`) & `tf.data` streaming required |
| **RAM** | 15.73 GB total (~8.02 GB free) | Never load full image datasets into RAM; use disk-backed `tf.data` batches (`batch_size` 16–32) |
| **GPU** | Intel(R) UHD Graphics (`nvidia-smi` not found) | **CPU-only training**; limit dataset per class & epochs with early stopping |
| **Disk Free (`C:`)** | 104.51 GB free | Adequate for Tier 1 + Tier 2 datasets (~3.2 GB raw + processed) |
| **Python** | `Python 3.13.15` (default) & `Python 3.11.16` (`uv` managed) | Use **Python 3.11.16** in isolated `ai/.venv` for TensorFlow + `tensorflowjs` wheel compatibility on Windows |
| **ML Packages** | `numpy 2.5.4`, `pillow 12.3.0`, `matplotlib 3.11.2`, `onnxruntime 1.31.1` in global 3.13; **no `tensorflow` / `tensorflowjs` / `kaggle` / `huggingface-cli` installed** | Create dedicated `ai/.venv` (Python 3.11.16) upon Phase 2 approval |
| **Web / Runtime** | Node `v24.18.1`, PHP `8.4.27`, Playwright `1.64.1` (Python), Git | Playwright enables automated headless browser inference testing against `public/models/olara-waste-model/` |

---

## 8. Recommended Architecture (for Phases 2–9)

1. **Classification Backbone**: Transfer learning on **MobileNetV3-Small** vs. **MobileNetV2** (input `224x224`) using frozen-backbone warmup + controlled top-layer fine-tuning, evaluated on CPU latency, model footprint (`< 10–15 MB` TFJS), and Macro F1-score.
2. **Multi-Object Detection**: Evaluate existing **COCO-SSD** purely as a **bounding-box region proposer** (`bbox` crops) paired with the new custom OLARA classifier per crop (fixing the current bug where all boxes share one label), rather than loading a second heavy detector unless evaluation proves COCO-SSD misses too many waste items.
3. **3-Tier Confidence & Abstention Policy**:
   - **High Confidence** (calibrated threshold `>= T_high`, e.g. `>= 0.70`): Display supported OLARA material prediction and enable 1-click actions.
   - **Medium Confidence** (`T_low <= p < T_high`, e.g. `0.45–0.70`): Display tentative prediction + alternative top-k candidates and request user confirmation via dropdown/chips.
   - **Low Confidence / Residual / Non-Waste** (`p < T_low` or predicted `residual_unknown`): Abstain cleanly — never force a fake specific recyclable material or fake price; prompt user to retake photo or choose manually from the 54 official materials.
