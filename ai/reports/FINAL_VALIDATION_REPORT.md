# OLARA AI Waste Intelligence — Phase 12 Final Validation Report

**Validation Date:** 2026-12-03  
**Runtime:** PHP `8.4.27` | Laravel `13.32.0` | Pest `5.2.1` | Node `v24.18.1` | Vite `8.3.0` | `@tensorflow/tfjs@4.22.0`

---

## 1. Automated Verification Summary

| Suite / Check | Scope | Passed | Failed | Skipped | Notes |
|---|---|---:|---:|---:|---|
| `php artisan test --compact` | Full Laravel Feature + Unit suite (`ExampleTest`, `OlaraCoreTest`, `MidtransPaymentTest`, `ProfileTest`, `AiScannerTest`) | **58** | **0** | **0** | `289` assertions in `15.35s` |
| `node --check public/js/olara-scanner.js` | Browser script syntax check | **1** | **0** | **0** | Clean exit `0` |
| `node --test ai/scripts/test_scanner_logic.mjs` | Temperature scaling, thresholds `0.70/0.45`, mapping policy, magic-byte upload guard, COCO-SSD filters | **8** | **0** | **0** | `382.96 ms` |
| `php vendor/bin/pint --dirty --format agent` | PHP code formatting check | **Passed** | **0** | **0** | Zero style violations |
| `npm run build` | Tailwind CSS v4 + Vite 8 asset bundle | **Passed** | **0** | **0** | Built in `7.90s` (`app-BLZ9AEso.css` `143.40 kB`) |
| `ai/scripts/verify_laravel_scanner_e2e.py` | Headless Chrome WebGL rendered Blade E2E (`13` scenarios, desktop+mobile, spoof reject, tensor delta `0`, HTTP 500 fallback) | **Passed** | **0** | **0** | Ran on rendered Blade static harness (`live_herd_available: false`) |
| Physical Smartphone Camera & Live Herd (`http://olara.test`) | Physical device camera (`getUserMedia`), real-room objects, live DB save | — | — | **Manual Pending** | Herd Desktop offline during automation; manual checklist prepared in `REAL_WORLD_TEST_REPORT.md` |

---

## 2. Offline Model & Browser Parity Metrics (No Re-Training Performed)

- **Selected Model:** `mobilenet_v3_small` (`olara-waste-v1.0.0-option-a`, `943,159` params, TFJS bundle `3.7 MB`)
- **Held-Out Test Set (`n = 709`, Option A clean split):**
  - Accuracy: `0.8660` | Macro Precision: `0.8649` | Macro Recall: `0.8677` | Macro F1: **`0.8651`** | Weighted F1: `0.8655`
  - Calibration (`T = 0.8623`): Test ECE improved `0.03515` → **`0.02234`**
- **Python vs. Chromium WebGL Parity (`n = 18`):**
  - Top-1 agreement: **`100.0%` (`18/18`)** | Max abs prob diff: `0.005612` | Load time: `85.8 ms` | Inference p50: `30.2 ms`
- **Desktop E2E Inference Latency (`rendered_blade_static_harness`):**
  - Single-frame UI upload round-trip after warmup: `313.30 ms – 1674.88 ms` (includes full-frame TFJS + COCO-SSD detection + Canvas render); mobile `390×844` cardboard upload: `427.41 ms`; Tensor leak delta across 13 runs: **`0`**.

---

## 3. Known Limitations & Remaining Non-Blocking Items

1. **Taxonomic Coverage (Option A 7-Class Boundary):** AI v1 supports `3` direct/residual official OLARA IDs (`1, 24, 56`) and `13` hierarchical confirmation IDs (`2, 3, 4, 5, 6, 7, 9, 13, 14, 17, 19, 30, 42`). The remaining `37` `INSUFFICIENT_DATA` IDs and `1` `NON_VISUAL_SERVICE` ID (`55`) remain manual-selection only.
2. **Closed-Set OOD Behavior (`Textile Trash`):** At `0.70` threshold in COCO benchmark (`n = 10` textile samples), `30%` still hit high-confidence recyclable classes, while on `n = 55` held-out OOD (`0.60` baseline), `38.18%` hit false-recyclable. UI mitigates this with explicit confirmation gates and user advisories rather than silent auto-fill, except for `cardboard`/`glass` where user verification reminder is shown.
3. **Dark / Cluttered Backgrounds & Multi-Object Collages:** `dark_shifted_background` accuracy dropped to `38.93%` offline and `42.86%` with COCO crop (`benchmark_coco_crop.json`); 2×2 collage produced `34%` abstain in UI E2E when COCO-SSD detected `< 2` waste boxes.
4. **Live Herd Desktop & Smartphone Hardware:** Requires manual checklist execution in [`REAL_WORLD_TEST_REPORT.md`](file:///c:/Users/Thinkpad/Downloads/olara/ai/reports/REAL_WORLD_TEST_REPORT.md) with Herd Desktop running.
5. **Upstream Composer Advisories:** `composer audit` flagged `19` upstream framework/Symfony/CommonMark advisories across `8` packages; awaits explicit user approval for `composer update`.
6. **Third-Party Midtrans Inline CSP Console Message:** Shared `layouts/app.blade.php` includes Midtrans Snap sandbox SDK which emits 1 browser CSP inline warning unrelated to scanner code.
