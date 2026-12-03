# OLARA AI — Model Training & Validation Comparison Report (Phase 6)

**Seed:** `42` | **Input:** `224×224×3` (`[-1, 1]`) | **Batch Size:** `16`  
**Selection Policy:** Winner selected strictly on **validation** Macro F1, per-class recall, SavedModel footprint, and CPU inference latency. Test set remained 100% untouched.

## 1. Architecture Comparison (Validation Set)

| Model | Total Params | SavedModel Size | Train Time | Val Accuracy | Val Macro F1 | Val Weighted F1 | CPU p50 Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mobilenet_v2` | 2,266,951 | 25.56 MB | 1881.17s | 0.8557 | **0.8502** | 0.8541 | 724.58 ms |
| `mobilenet_v3_small` **(Selected)** | 943,159 | 12.39 MB | 825.47s | 0.8641 | **0.8593** | 0.8637 | 225.42 ms |

## 2. Per-Class Validation Recall Comparison

| Canonical Class | `mobilenet_v2` | `mobilenet_v3_small` |
| :--- | :---: | :---: |
| `cardboard` | 0.8952 | 0.8857 |
| `glass` | 0.9255 | 0.9255 |
| `metal` | 0.8485 | 0.8788 |
| `organic` | 0.9815 | 1.0000 |
| `paper` | 0.8692 | 0.8538 |
| `plastic` | 0.8169 | 0.8099 |
| `residual_trash` | 0.6316 | 0.7193 |

## 3. Model Selection Decision

- **Selected Winner:** `mobilenet_v3_small`
- **Rationale:** Achieved highest validation Macro F1 (0.8593), Weighted F1 (0.8637), with SavedModel size 12.39 MB and CPU p50 latency 225.42 ms.
