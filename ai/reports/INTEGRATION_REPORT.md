# OLARA AI Waste Intelligence — Phase 9 Laravel Integration Report

**Phase:** Phase 9 (STEP J — Laravel AI Integration)  
**Status:** Complete (Integrated & Verified)  
**Active Model Version:** `olara-waste-v1.0.0-option-a` (`MobileNetV3Small`, TFJS `graph_model`)  
**Rollback Target:** `legacy_mobilenet_coco` (`config/ai.php`)

---

## 1. Phase 9A — Codebase Contract Audit

Preserved backend & UI contracts:
- `GET /scan` (`scanner.index`) and `POST /scan/save` (`scanner.save`) behind `auth` middleware ([`routes/web.php`](file:///c:/Users/Thinkpad/Downloads/olara/routes/web.php)).
- [`AiScannerController::getWasteMaterialsList()`](file:///c:/Users/Thinkpad/Downloads/olara/app/Http/Controllers/AiScannerController.php) remains the single source of truth for OLARA's 54 official waste material definitions (IDs `1–20, 22–43, 45–56`), categories, prices/kg, contamination rates, and sorting recommendations.
- [`WasteAnalysis`](file:///c:/Users/Thinkpad/Downloads/olara/app/Models/WasteAnalysis.php) persistence and `+10` Eco-Points (`scan_bonus` via `User::addPoints`) plus `pickup` / `dropoff` / `save` redirects remain intact and backward-compatible when `material_id` is omitted.

---

## 2. Phase 9B–9G — Integration Architecture

### Backend Files Created / Updated
- [`config/ai.php`](file:///c:/Users/Thinkpad/Downloads/olara/config/ai.php): Model registry with versioning (`olara-waste-v1.0.0-option-a` and `legacy_mobilenet_coco`), calibration thresholds (`high: 0.70`, `medium: 0.45`), `coco_crop_strategy: hybrid_multi_crop`, `fallback_enabled: true`, and `max_upload_bytes: 10485760`.
- [`app/Http/Requests/StoreWasteAnalysisRequest.php`](file:///c:/Users/Thinkpad/Downloads/olara/app/Http/Requests/StoreWasteAnalysisRequest.php): Strict FormRequest validation for `material_id`, `material_name`, allowed `category`, bounded `confidence_rate` (`0–100`), `contamination_rate` (`0–100`), `estimated_price_per_kg` (`0–150000`), `weight_kg` (`0.1–10000`), `action_type`, and `submission_token`.
- [`app/Http/Controllers/AiScannerController.php`](file:///c:/Users/Thinkpad/Downloads/olara/app/Http/Controllers/AiScannerController.php):
  - Passes `$aiConfig` to `scanner.index`.
  - Authoritatively resolves `material_id` or exact official material name from catalog and overrides client-supplied `material_name`, `category`, `estimated_price_per_kg`, and `contamination_rate`.
  - Enforces 5-minute duplicate-submission lock via `submission_token` and atomic `DB::transaction()` around `WasteAnalysis::create()` + `User::addPoints()`.

### Frontend Engine & View
- [`public/js/olara-scanner.js`](file:///c:/Users/Thinkpad/Downloads/olara/public/js/olara-scanner.js):
  - Loads `/models/olara-waste-model/metadata.json` (`high_confidence_threshold` aligned to `0.7`) and `model.json` via `@tensorflow/tfjs@4.22.0`.
  - Runs warmup inside `tf.tidy()` and exact preprocessing `(pixel / 127.5) - 1.0` at `224x224` RGB + temperature scaling `T = 0.8623` (`applyTemperatureScaling`).
  - Handles 3 direct/residual IDs (`1`, `24`, `56`), 13 hierarchical sub-material confirmations (`metal`, `paper`, `plastic`), `< 0.45` abstain without fabricating predictions, explicit non-buyback notice for `organic`/`residual_trash`, non-waste dominance alerts via COCO-SSD, and explicit Legacy Fallback mode (completely removing fake RGB color heuristics).
- [`resources/views/scanner/index.blade.php`](file:///c:/Users/Thinkpad/Downloads/olara/resources/views/scanner/index.blade.php): Adds `#modelVersionPill`, `#aiAdvisoryBanner`, `#subMaterialConfirmPanel`, hidden `material_id`/`submission_token`, honest model-scope note, and corrected timbangan copy matching backend `+10` Eco-Points.

---

## 3. Phase 9C — Empirical COCO-SSD Crop Benchmark Decision

Measured in Chromium WebGL via [`ai/scripts/benchmark_coco_crop.py`](file:///c:/Users/Thinkpad/Downloads/olara/ai/scripts/benchmark_coco_crop.py) ([`ai/evaluation/coco_crop_benchmark.json`](file:///c:/Users/Thinkpad/Downloads/olara/ai/evaluation/coco_crop_benchmark.json)):

| Bucket (`n`) | Strategy A (Full Frame) Acc / Avg ms | Strategy B (COCO Primary Crop) Acc / Avg ms | Strategy C (Hybrid Multi-Crop) Any-Match / Avg ms | Valid Bbox Hit Rate |
|---|---:|---:|---:|---:|
| `clean_test` (`35`) | **91.43%** / **88.88 ms** | 85.71% / 706.58 ms | **91.43%** / 352.79 ms | 40.0% |
| `dark_background` (`14`) | 35.71% / 130.59 ms | 42.86% / 556.19 ms | 35.71% / 444.59 ms | 14.29% |
| `multi_object_collage` (`10`) | 70.00% / 140.07 ms | 80.00% / 615.51 ms | 70.00% / 449.45 ms | 20.0% (`multi: 0%`) |
| `ood_textile` (`10`) | False Recyclable 30.0% | False Recyclable 30.0% | False Recyclable 30.0% | 40.0% |

**Decision:** Unconditional COCO-SSD primary cropping (Strategy B) **degraded clean single-object accuracy by -5.72 percentage points** (`85.71%` vs `91.43%`) and increased latency ~8x (`706.58 ms` vs `88.88 ms`). Therefore `hybrid_multi_crop` was implemented: **full-frame classification is primary**, while COCO-SSD runs for HUD boxes, non-waste dominance alerts (`person`, `laptop`, etc.), and multi-object crop inspection only when `>= 2` valid boxes are detected.
