# OLARA AI Waste Intelligence Pipeline (`ai/`)

Reproducible dataset curation, deduplication, training, evaluation, and TensorFlow.js export pipeline under **Option A (Strict Commercial Provenance)**.

> **Scope Note:** Steps D–I are complete. Existing Laravel production files (`app/`, `resources/`, `routes/`, `database/`, `config/`, `tests/`) are untouched pending STEP J approval.

---

## 1. Approved Data Sources & Licensing (Option A)

1. **TrashNet** (`C:\Users\Thinkpad\Downloads\Trash Net\dataset-resized`) — `garythung/trashnet`, **MIT License**.
2. **RealWaste Subset** (`C:\Users\Thinkpad\Downloads\New Trash\new-dataset-trash-type-v2`) — UCI ML Repository ID `908` (DOI `10.24432/C5SS4G`), **CC BY 4.0** (verified via `524x524` image dimensions and official RealWaste filename prefix pattern; `Textile Trash` (`55` images) held out strictly for OOD testing).
3. **Excluded Sources:** All `mostafaabla` non-commercial images, all `494` `aug_*` synthetic files, unattributed `New Trash` files, and `C:\Users\Thinkpad\Downloads\Recycling dataset` (`NawanolT/Garbage-Dataset`). Original Downloads directories were never modified, moved, or deleted.

**Label Coverage:** `7` canonical classes (`cardboard`, `glass`, `metal`, `organic`, `paper`, `plastic`, `residual_trash`) covering `3` direct/residual OLARA material IDs (`1, 24, 56`) and `13` hierarchical confirmation IDs (`2, 3, 4, 5, 6, 7, 9, 13, 14, 17, 19, 30, 42`); `37` IDs remain `INSUFFICIENT_DATA` and ID `55` is `NON_VISUAL_SERVICE`.

---

## 2. Environment Setup (Windows PowerShell, Python 3.11 CPU-only)

```powershell
# Create isolated virtual environment with Python 3.11
uv venv ai\.venv --python 3.11
.\ai\.venv\Scripts\Activate.ps1

# Install pinned dependencies
pip install -r ai\requirements.txt

# Install tensorflowjs without Linux-only deps (tensorflow_decision_forests, jax)
pip install tensorflowjs==4.22.0 --no-deps
```

Verified package versions: TensorFlow `2.18.1`, `tf-keras` `2.18.0`, `tensorflowjs` `4.22.0`.

---

## 3. Pipeline Execution Order

Run all scripts from the repository root (`c:\Users\Thinkpad\Downloads\olara`) inside `ai\.venv`:

```powershell
# 1. Read-only raw Downloads inventory
.\ai\.venv\Scripts\python.exe ai\scripts\inspect_datasets.py

# 2. Strict Option A provenance filtering & image integrity validation
.\ai\.venv\Scripts\python.exe ai\scripts\validate_dataset.py

# 3. Exact SHA-256 & perceptual hash conflict removal / near-duplicate grouping
.\ai\.venv\Scripts\python.exe ai\scripts\deduplicate.py

# 4. Deterministic group-aware stratified 70/15/15 split (224x224 RGB) + OOD holdout
.\ai\.venv\Scripts\python.exe ai\scripts\prepare_dataset.py

# 5. Train MobileNetV2 & MobileNetV3-Small according to ai/config/training_config.yaml
.\ai\.venv\Scripts\python.exe ai\scripts\train.py

# 6. Evaluate on untouched test set, calibrate temperature scaling, run stress & OOD tests
.\ai\.venv\Scripts\python.exe ai\scripts\evaluate.py

# 7. Export winning model to TFJS GraphModel (with Grappler remap fix for WebGL)
.\ai\.venv\Scripts\python.exe ai\scripts\export_tfjs.py

# 8. Verify Python vs. Chromium WebGL parity across test + OOD samples
.\ai\.venv\Scripts\python.exe ai\scripts\verify_browser_inference.py
```

---

## 4. Key Artifacts & Reports

- Configuration: `ai/config/training_config.yaml`, `ai/requirements.txt`
- Taxonomy & Provenance: `ai/labels/olara_label_mapping.json`, `ai/labels/LABEL_MAPPING_REPORT.md`, `ai/datasets/DATASET_CATALOG.md`, `ai/datasets/metadata/source_manifests.json`
- Reports: `ai/AUDIT_REPORT.md`, `ai/reports/LOCAL_DATASET_INVENTORY.md`, `ai/reports/DATASET_REPORT.md`, `ai/reports/TRAINING_REPORT.md`, `ai/reports/MODEL_EVALUATION.md`, `ai/reports/DEPLOYMENT_REPORT.md`
- Evaluation Outputs: `ai/evaluation/metrics.json`, `ai/evaluation/per_class_report.csv`, `ai/evaluation/confusion_matrix.png`, `ai/evaluation/browser_parity.json`
- Exported Browser Model: `public/models/olara-waste-model/` (`model.json`, `group1-shard1of1.bin`, `metadata.json`)
