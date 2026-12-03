# OLARA AI — Dataset Preparation & Split Report (Phase 4)

**Provenance Policy:** Option A (Strict Commercial Provenance: TrashNet `MIT` + RealWaste UCI ID `908` `CC BY 4.0`)  
**Total Clean Active Images:** **4,715** (normalized RGB `224×224` JPEG)  
**OOD Unsupported Holdout (`Textile Trash`):** **55** images (isolated for Phase 7 abstention testing)  
**Class Imbalance Ratio (max/min):** `2.61:1`  
**Leakage Checks:** SHA-256 overlap = `0`, Group ID overlap = `0`, Exact pHash overlap = `0`.

## 1. Deduplication & Conflict Removal Summary

- Validated input images: `4817`
- Exact SHA-256 cross-class conflict clusters removed (all copies purged): `3`
- Exact SHA-256 same-class duplicates removed: `0`
- Perceptual cross-class near-duplicate conflicts removed (`Hamming <= 4`): `96`
- Same-class exact perceptual clones removed: `0`
- Final unique images: `4715` across `4537` near-duplicate groups (`83` multi-item groups kept intact inside single splits)

## 2. Train / Validation / Test Split Distribution (70 / 15 / 15)

| Canonical Class | Train | Validation | Test | Total | Share |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `cardboard` | 481 | 105 | 105 | **691** | 14.7% |
| `glass` | 435 | 94 | 93 | **622** | 13.2% |
| `metal` | 607 | 132 | 131 | **870** | 18.5% |
| `organic` | 252 | 54 | 54 | **360** | 7.6% |
| `paper` | 603 | 130 | 130 | **863** | 18.3% |
| `plastic` | 656 | 142 | 141 | **939** | 19.9% |
| `residual_trash` | 258 | 57 | 55 | **370** | 7.8% |
| **Total** | **3292** | **714** | **709** | **4715** | **100.0%** |

## 3. Source Attribution Per Split

| Split | TrashNet (MIT) | RealWaste (CC BY 4.0) | Total |
| :--- | :---: | :---: | :---: |
| `train` | 1700 | 1592 | **3292** |
| `validation` | 369 | 345 | **714** |
| `test` | 367 | 342 | **709** |

## 4. Training-Only Augmentation Policy

Augmentation is applied **only inside the training `tf.data` pipeline** (`train.py`), never on disk or on validation/test images:
- Random horizontal flip (`0.5` probability)
- Small rotation (`±8%` of `2π`, ~`±28°`)
- Moderate zoom (`±12%`)
- Brightness jitter (`±12%`) and contrast jitter (`±15%`)

No color hue shifts or vertical flips are applied that could alter transparent/colored resin or upright container cues.
