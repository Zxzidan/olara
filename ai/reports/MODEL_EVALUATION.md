# OLARA AI — Model Evaluation & Stress Test Report (Phase 7)

**Selected Model:** `mobilenet_v3_small` (`943,159` params, `12.39 MB` SavedModel)  
**Untouched Test Set Size:** `709` images across `7` canonical classes  
**Temperature Scaling (fit on val):** `T = 0.8623` | **ECE (raw → calibrated):** `0.03515` → `0.02234`  
**Calibrated Abstention Thresholds:** High `>= 0.6` | Medium `0.45 – 0.6` | Low/Unknown `< 0.45`

## 1. Held-Out Test Comparison (Both Trained Models)

| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | ECE (Cal) | Size | CPU p50 Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mobilenet_v2` | 0.8505 | 0.8514 | 0.8455 | **0.8469** | 0.8488 | 0.0261 | 25.56 MB | 1012.81 ms |
| `mobilenet_v3_small` **(Selected)** | 0.8660 | 0.8649 | 0.8677 | **0.8651** | 0.8655 | 0.0223 | 12.39 MB | 296.78 ms |

## 2. Per-Class Test Report (`mobilenet_v3_small`)

| Canonical Class | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| `cardboard` | 0.8000 | 0.8762 | 0.8364 | 105 |
| `glass` | 0.8700 | 0.9355 | 0.9016 | 93 |
| `metal` | 0.8527 | 0.8397 | 0.8462 | 131 |
| `organic` | 0.8966 | 0.9630 | 0.9286 | 54 |
| `paper` | 0.8915 | 0.8846 | 0.8880 | 130 |
| `plastic` | 0.9070 | 0.8298 | 0.8667 | 141 |
| `residual_trash` | 0.8367 | 0.7455 | 0.7885 | 55 |

## 3. Confidence-Based Abstention on Test Set

- **High Confidence (`>= 0.6`):** `628/709` (88.58%) — Conditional Accuracy: **0.9236**
- **Medium Confidence (`0.45–0.6`, request confirmation):** `51/709` (7.19%) — Conditional Accuracy: **0.4902**
- **Low Confidence (`< 0.45`, unknown/abstain):** `30/709` (4.23%)

## 4. Difficult Scenario & OOD Stress Tests

| Scenario | Accuracy / Hit Rate | Macro F1 | High Conf % | Medium % | Low/Abstain % | Key Finding |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Low Lighting (`0.45x`) | 0.8096 | 0.8104 | 79.27% | 13.82% | 6.91% | Brightness drop degrades confidence gracefully |
| Gaussian Blur (`r=2.5`) | 0.6728 | 0.6754 | 69.68% | 20.73% | 9.59% | Motion/focus blur increases uncertainty |
| Dark Shifted Background | 0.3893 | 0.3617 | 68.69% | 21.02% | 10.3% | Background shift robustness check |
| Multi-Object 2×2 Collage (50) | 0.7600 (any-of-4) | — | 50.0% | 30.0% | 20.0% | Single-crop classifier needs detector boxes for multi-item scenes |
| **OOD Unsupported (`Textile Trash`, 55)** | — | — | 76.36% (21 high false recyclable) | 18.18% | 5.45% | Closed-set softmax over-confidence risk on unseen textiles documented |
| Synthetic Non-Waste Frames (20) | — | — | 25.0% (0 high false recyclable) | 50.0% | 25.0% | Blank/gradient/noise frames |

## 5. Artifacts Generated

- `ai/evaluation/metrics.json`
- `ai/evaluation/per_class_report.csv`
- `ai/evaluation/confusion_matrix.png`
