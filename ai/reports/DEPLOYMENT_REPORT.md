# OLARA AI Waste Intelligence — TFJS Deployment & Browser Parity Report

**Model Version:** `olara-waste-v1.0.0-option-a`  
**Selected Architecture:** `MobileNetV3Small` (`mobilenet_v3_small`)  
**Export Format:** TensorFlow.js `graph_model`  
**Status:** Ready for STEP J (Awaiting explicit approval before touching Laravel production files)

---

## 1. Exported TensorFlow.js Artifacts

Primary browser serving directory: `public/models/olara-waste-model/` (mirrored in `ai/models/tensorflowjs/mobilenet_v3_small/`).

| Artifact | Size (Bytes) | Role |
|---|---:|---|
| `model.json` | 181,300 | TFJS GraphModel topology & op graph |
| `group1-shard1of1.bin` | 3,700,388 | Single-shard FP32 weights |
| `metadata.json` | 7,176 | Class order, preprocessing, calibration temperature, thresholds, OLARA ID mappings |
| **Total Bundle** | **3,888,864 (~3.7 MB)** | Served statically via `/models/olara-waste-model/` |

---

## 2. Compatibility Engineering & Graph Fix

1. **Windows `tensorflowjs==4.22.0` Converter Environment:** Installed without Linux-only `tensorflow_decision_forests` and `jax` dependencies (`--no-deps`), with minimal `sys.modules` stubs inside `ai/scripts/export_tfjs.py`.
2. **WebGL `_FusedHardSwish` Fix:** TensorFlow 2.18's Grappler `remap` optimizer fused MobileNetV3 HardSwish blocks into `_FusedConv2D` (`_FusedHardSwish`), which `@tensorflow/tfjs@4.22.0`'s WebGL backend rejects. Disabling the `remap` pass in `ai/scripts/export_tfjs.py` preserves standard `Conv2D` / `BiasAdd` / `Relu6` / `Mul` operations that execute natively on WebGL without fallback.

---

## 3. Inference Contract for Browser / STEP J

- **Input Tensor Shape:** `[1, 224, 224, 3]` (RGB image resized to `224x224`)
- **Pixel Normalization:** `(pixel / 127.5) - 1.0` (maps `[0, 255]` to `[-1.0, 1.0]`)
- **Output Classes (7 trained pathways):** `cardboard`, `glass`, `metal`, `organic`, `paper`, `plastic`, `residual_trash`
- **Temperature Scaling Calibration:** `T = 0.8623` (applied to logits prior to softmax: `softmax(logits / T)`). On the untouched test split (`n = 709`), Expected Calibration Error improved from `0.03515` (uncalibrated) to `0.02234` (calibrated).
- **Evaluated Confidence Thresholds:**
  - `high >= 0.60` (`628 / 709` = `88.58%` of test split; conditional accuracy `0.9236`)
  - `medium >= 0.45` (`51 / 709` = `7.19%` of test split; conditional accuracy `0.4902`)
  - `low / abstain < 0.45` (`30 / 709` = `4.23%` of test split)

---

## 4. Python vs. Chromium WebGL Parity Verification

Verified via `ai/scripts/verify_browser_inference.py` in headless system Chrome running `@tensorflow/tfjs@4.22.0` (`webgl` backend) against `ai/evaluation/browser_parity.json` across `18` samples (`14` test + `4` OOD):

| Metric | Measured Result |
|---|---|
| Backend | `webgl` |
| Samples Tested | `18` (`14` test + `4` OOD) |
| Top-1 Prediction Agreement | `100.0%` (`18 / 18`) |
| Global Max Absolute Probability Diff | `0.005612` |
| Browser Model Load Time | `85.8 ms` |
| Browser Inference Latency (p50) | `30.2 ms` |
| Browser Inference Latency (mean) | `71.04 ms` |

---

## 5. Known Risks & STEP J Integration Recommendations

1. **OOD / Unsupported Materials (`Textile Trash`):** On `55` held-out OOD `Textile Trash` images at `T_high = 0.60`, closed-set softmax produced `21 / 55` (`38.18%`) high-confidence false-recyclable predictions (`19` predicted as `paper`). In STEP J, consider raising `T_high` (e.g., `0.70–0.75`) or requiring explicit user confirmation on textured/hierarchical materials before awarding points or finalizing recyclable classification.
2. **Dark/Shifted Background Sensitivity:** Test accuracy drops to `0.3893` (macro F1 `0.3617`) under `dark_shifted_background`. In STEP J, integrate COCO-SSD bounding boxes to crop detected foreground objects before passing crops to `olara-waste-model`.
3. **54-Class Scope Boundary:** Only `3` direct/residual OLARA IDs (`1, 24, 56`) and `13` hierarchical confirmation IDs (`2, 3, 4, 5, 6, 7, 9, 13, 14, 17, 19, 30, 42`) are supported by Option A training data; `37` material IDs remain `INSUFFICIENT_DATA` and ID `55` is `NON_VISUAL_SERVICE`. Keep existing fallback/manual selection flows intact in STEP J.
