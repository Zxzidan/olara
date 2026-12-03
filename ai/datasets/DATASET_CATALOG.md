# OLARA AI — Dataset Licensing & Compatibility Catalog

**Audit Date:** 2026-12-03  
**Purpose:** Primary-source legal, licensing, provenance, and technical evaluation of candidate public waste datasets prior to downloading or model training.  
**Rule:** Datasets with Non-Commercial (`-NC`), web-scraped non-commercial restrictions, or unverified commercial rights are excluded from commercial OLARA deployment.

---

## Summary Decision Matrix

| ID | Dataset Name | Primary Source | Verified License | Commercial Compatibility | Download Size | Verified Images / Annotations | Decision | Download Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A** | **TrashNet** | `github.com/garythung/trashnet` / Kaggle `feyzazkefe/trashnet` | **MIT License** | **APPROVED** (with MIT copyright/permission notice) | ~42.8 MB (`dataset-resized.zip`) / ~3.63 GB (`dataset-original.zip`) | ~2,527 RGB images (6 classes) | **Tier 1 Approved** (studio baseline) | `NOT_DOWNLOADED` |
| **B** | **Garbage Classification (12 Classes)** | Kaggle `mostafaabla/garbage-classification` | Open Database container; **Contents: © Original Authors (web-scraped, non-commercial)** | **REJECTED / INCOMPATIBLE** | — | ~15,150–15,515 images (12 classes) | **EXCLUDED** (non-commercial scraped data) | `EXCLUDED_LICENSE_INCOMPATIBLE` |
| **C** | **TACO (Trash Annotations in Context)** | `zenodo.org/records/3354286` / `github.com/pedropro/TACO` | **CC BY 4.0** (verified via Zenodo API `cc-by-4.0`) | **APPROVED** (with attribution to Proença & Simões) | **1,058.85 MB** (`TACO.zip`) | **1,500 images**, **4,784 annotations** (60 categories) | **Tier 1 Approved** (primary real-world & bbox source) | `NOT_DOWNLOADED` |
| **D** | **ZeroWaste** | `ai.bu.edu/zerowaste/` | **CC BY-NC 4.0** (Non-Commercial) | **REJECTED / INCOMPATIBLE** | — | ZeroWaste-f: 4,503 labeled; ZeroWaste-s: 6,212 unlabeled; ZeroWaste-w: 1,410 | **EXCLUDED** (`-NC` prohibits commercial use) | `EXCLUDED_LICENSE_INCOMPATIBLE` |
| **E** | **WaRP (Waste Recycling Plant)** | `github.com/AIRI-Institute/WaRP` / Kaggle `parohod/warp-waste-recycling-plant-dataset` | **UNVERIFIED ON GITHUB** (`LICENSE` 404, GitHub API `license: null`; Kaggle mirror inaccessible without auth) | **HOLD / UNVERIFIED** | — | WaRP-D: 2,452 train + 522 val; WaRP-C: 8,823 train + 1,583 test (28 classes) | **HOLD** until Kaggle license & credentials verified | `BLOCKED_PENDING_LICENSE_AND_AUTH` |
| **F** | **TrashBusters Combined** | `huggingface.co/datasets/TrashBusters/combined` | **MIT** (dataset card & 4 listed Kaggle sub-datasets) | **CONDITIONAL** (`household_garbage` MIT subset clean; `garbage_dataset` & `tricascade` require provenance caution) | **2.07 GB** (`2,068,691,097` bytes Parquet) | **29,849 images** (20,894 train / 4,477 val / 4,478 test; 57 `original_label`s) | **Tier 2 Conditional** (recommend `household_garbage` MIT subset + dedup) | `NOT_DOWNLOADED` |

---

## Detailed Dataset Assessments

### A. TrashNet
- **Download Source:**
  - Official GitHub: `https://github.com/garythung/trashnet` (`data/dataset-resized.zip` via Git LFS / Hugging Face mirror)
  - Kaggle Mirror: `https://www.kaggle.com/datasets/feyzazkefe/trashnet`
- **License (Code vs. Data):**
  - Repository `LICENSE` (inspected directly at `raw.githubusercontent.com/garythung/trashnet/master/LICENSE`): **MIT License**, Copyright (c) 2017 Gary Thung.
  - **Code vs. Image Distinction:** MIT applies to the repository software and distributed dataset archive. As noted in academic reviews, photographed consumer packaging items do not carry individual brand trademark releases, so commercial deployments should retain MIT attribution and avoid displaying raw dataset photos as brand endorsements.
- **Commercial-Use Compatibility:** **Permitted (MIT License)** with copyright/permission notice retained.
- **Number of Images:** ~2,527 RGB images (`paper`: 594, `glass`: 501, `plastic`: 482, `metal`: 410, `cardboard`: 403, `trash`: 137).
- **Available Classes:** 6 coarse classes (`cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`).
- **Annotation Format:** Image-level classification (directory-per-class).
- **Relevance to OLARA:** Useful as a clean baseline for `Kardus` (ID 1), `Arsip (HVS) Putih` (ID 3), `Beling / Kaca` (ID 24), and coarse recyclable fractions.
- **Download Status:** `NOT_DOWNLOADED` (awaiting Phase 2 approval).
- **Limitations:**
  - Plain white posterboard studio backgrounds cause severe domain shift on cluttered floors, tables, and bags.
  - Only 6 coarse labels — cannot distinguish PET vs. HDPE, aluminum vs. steel cans, or contaminated vs. clean plastics.

---

### B. Garbage Classification — 12 Classes (`mostafaabla/garbage-classification`)
- **Download Source:** `https://www.kaggle.com/datasets/mostafaabla/garbage-classification`
- **License (Code vs. Data):**
  - Container listed as Open Database, while contents are marked **© Original Authors / Creators**.
  - Author documentation explicitly states that web-scraped images remain property of original owners and are provided **for research and educational purposes (non-commercial use)**.
- **Commercial-Use Compatibility:** **NOT PERMITTED / INCOMPATIBLE**.
- **Number of Images:** ~15,150–15,515 images.
- **Available Classes (12):** `paper`, `cardboard`, `biological`, `metal`, `plastic`, `green-glass`, `brown-glass`, `white-glass`, `clothes`, `shoes`, `batteries`, `trash`.
- **Annotation Format:** Folder-per-class classification.
- **Relevance to OLARA:** Would cover `Baju Bekas` (ID 45) and `Sepatu Bekas` (ID 34), but **cannot be used** under commercial licensing rules.
- **Download Status:** `EXCLUDED_LICENSE_INCOMPATIBLE`.
- **Limitations:** Web-scraped images without commercial clearance; mixed sub-dataset provenance.

---

### C. TACO (Trash Annotations in Context)
- **Download Source:**
  - Zenodo Official Archive: `https://zenodo.org/records/3354286` (`TACO.zip`, 1,058.85 MB)
  - Official GitHub & Metadata: `https://github.com/pedropro/TACO` (`data/annotations.json`)
- **License (Code vs. Data):**
  - **Dataset License:** **Creative Commons Attribution 4.0 International (CC BY 4.0)** — verified directly via Zenodo API (`metadata.license.id: "cc-by-4.0"`).
  - **Attribution Requirement:** Cite Pedro F. Proença & Pedro Simões (*"TACO: Trash Annotations in Context for Litter Detection"*, arXiv:2003.06975, 2020) and indicate if changes were made.
- **Commercial-Use Compatibility:** **Permitted (CC BY 4.0)** provided attribution is maintained. Note: `annotations.json` contains user-submitted/Flickr-linked metadata; verify image licenses in `annotations.json` `licenses` / `flickr_url` fields during Phase 2 preparation.
- **Number of Images & Annotations (Verified directly from `data/annotations.json`):**
  - **1,500 images**, **4,784 object annotations**, **60 fine-grained categories**.
  - High-count categories: `Cigarette` (667), `Unlabeled litter` (517), `Plastic film` (451), `Clear plastic bottle` (285), `Other plastic` (273), `Other plastic wrapper` (260), `Drink can` (229), `Plastic bottle cap` (209), `Plastic straw` (157), `Broken glass` (138), `Styrofoam piece` (112), `Glass bottle` (104), `Disposable plastic cup` (104), `Pop tab` (99), `Other carton` (93), `Normal paper` (82), `Metal bottle cap` (80), `Plastic lid` (77), `Paper cup` (67), `Corrugated carton` (64), `Aluminium foil` (62), `Single-use carrier bag` (61), `Other plastic bottle` (50), `Drink carton` (45), `Crisp packet` (39), `Disposable food container` (38), `Plastic utensils` (37), `Food Can` (34), `Garbage bag` (31), `Meal carton` (30), `Rope & strings` (29), `Scrap metal` (20).
  - Low-count categories (< 15 annotations): `Tissues` (42), `Wrapping paper` (12), `Magazine paper` (12), `Egg carton` (11), `Aerosol` (10), `Metal lid` (10), `Foam food container` (15), `Foam cup` (13), `Spread tub` (9), `Food waste` (8), `Shoe` (7), `Squeezable tube` (7), `Glass jar` (6), `Glass cup` (6), `Aluminium blister pack` (6), `Other plastic container` (6), `Toilet tube` (5), `Six pack rings` (5), `Tupperware` (4), `Plastic glooves` (4), `Paper straw` (4), `Pizza box` (3), `Polypropylene bag` (3), `Battery` (2), `Other plastic cup` (2), `Carded blister pack` (1), `Plastified paper bag` (0).
- **Annotation Format:** COCO JSON (`images`, `annotations` with `bbox` and `segmentation` polygons, `categories` with `supercategory` hierarchy).
- **Relevance to OLARA:** Critical source of **real-world cluttered backgrounds**, **multi-object scenes**, and **granular material labels** (`Clear plastic bottle` -> `Pet Bening`, `Drink can` -> `Alma Kaleng`, `Corrugated carton` -> `Kardus`, `Plastic straw` -> `Sedotan`).
- **Download Status:** `NOT_DOWNLOADED` (awaiting Phase 2 approval for ~1.06 GB download).
- **Limitations:**
  - Relatively small image count (1,500) and severe long-tail imbalance (many categories have < 30 bounding boxes).
  - Requires cropping bounding boxes (with safe padding) to train single-item classifiers and group-aware splitting by source `image_id` so crops from the same photo never leak across train/val/test.

---

### D. ZeroWaste (`ai.bu.edu/zerowaste/`)
- **Download Source:** `https://ai.bu.edu/zerowaste/`
- **License (Code vs. Data):** **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**.
- **Commercial-Use Compatibility:** **NOT PERMITTED / INCOMPATIBLE** (`-NC` explicitly prohibits commercial use without separate authorization from Boston University / facility owners).
- **Number of Images:** ZeroWaste-f (4,503 labeled), ZeroWaste-s (6,212 unlabeled), ZeroWaste-w (1,410 weakly supervised frames).
- **Available Classes (4):** `cardboard`, `soft plastic`, `rigid plastic`, `metal`.
- **Annotation Format:** COCO bounding boxes and segmentation masks.
- **Relevance to OLARA:** Valuable conveyor-belt domain data, but legally unusable for a commercial platform.
- **Download Status:** `EXCLUDED_LICENSE_INCOMPATIBLE`.
- **Limitations:** Non-commercial license; coarse 4-class material labels.

---

### E. WaRP — Waste Recycling Plant (`AIRI-Institute/WaRP`)
- **Download Source:**
  - GitHub: `https://github.com/AIRI-Institute/WaRP`
  - Kaggle: `https://www.kaggle.com/datasets/parohod/warp-waste-recycling-plant-dataset`
- **License (Code vs. Data):**
  - **Direct Inspection Result:** `https://raw.githubusercontent.com/AIRI-Institute/WaRP/master/LICENSE` returned **HTTP 404 Not Found**, and GitHub API `/repos/AIRI-Institute/WaRP` returned `license: null`.
  - Secondary benchmark references cite Apache 2.0 or CC0 on the Kaggle mirror (`parohod/warp-waste-recycling-plant-dataset`), which could not be directly verified because Kaggle CLI/credentials are not configured in this environment.
- **Commercial-Use Compatibility:** **HOLD / UNVERIFIED**. Per project policy, WaRP is NOT approved for use unless the user verifies the Kaggle dataset's explicit license file and provides Kaggle access.
- **Number of Images (from `AIRI-Institute/WaRP/master/README.md`):**
  - `WaRP-D` (Detection, 1920x1080): 2,452 train + 522 validation images (`.txt` bbox labels).
  - `WaRP-C` (Classification crops, 40–703px wide): 8,823 train + 1,583 test crops.
  - `WaRP-S` (Segmentation): 112 images.
- **Available Classes (28):** 17 plastic bottle classes (`bottle-transp`, `bottle-transp-full`, `bottle-blue`, `bottle-blue-full`, `bottle-blue5l`, `bottle-blue5l-full`, `bottle-dark`, `bottle-dark-full`, `bottle-green`, `bottle-green-full`, `bottle-milk`, `bottle-milk-full`, `bottle-multicolor`, `bottle-multicolor-full`, `bottle-oil`, `bottle-oil-full`, `bottle-yogurt`), 3 glass classes (`glass-transp`, `glass-dark`, `glass-green`), 4 detergent classes (`detergent-box`, `detergent-color`, `detergent-transparent`, `detergent-white`), 2 cardboard beverage classes (`juice-cardboard`, `milk-cardboard`), `canister`, `cans`.
- **Download Status:** `BLOCKED_PENDING_LICENSE_AND_AUTH`.
- **Limitations:** Unverified GitHub license, requires Kaggle authentication, and depicts industrial sorting conveyor belts rather than consumer household photos.

---

### F. TrashBusters Combined (`TrashBusters/combined`)
- **Download Source:** `https://huggingface.co/datasets/TrashBusters/combined`
- **License (Code vs. Data):**
  - Hugging Face dataset card declares **MIT License**.
  - Aggregates 4 Kaggle sources (verified via `datasets-server.huggingface.co/statistics` on `train` split):
    1. `household_garbage` (`alistairking/recyclable-and-household-waste-classification`, Kaggle MIT) — **7,521** train rows
    2. `trashnet` (`feyzazkefe/trashnet`, MIT) — **1,212** train rows
    3. `garbage_dataset` (`sumn2u/garbage-classification-v2`, Kaggle MIT) — **3,837** train rows (compiled from curated web sources & DWaste app)
    4. `tricascade` (`salam035/waste-datasets`, Kaggle MIT) — **8,324** train rows
- **Commercial-Use Compatibility:** **CONDITIONAL APPROVAL**:
  - The Hugging Face schema preserves `source_dataset`, `original_label` (57 unique fine-grained labels!), and `image_context` (`real_world`, `default`, `unknown`).
  - **`household_garbage` (`alistairking`)** is MIT-licensed and contains 30 clean household waste classes with `real_world` and `default` contexts — **recommended for Tier 2 use**.
  - `trashnet` inside `TrashBusters/combined` overlaps with standalone TrashNet and must be **excluded/deduplicated**.
  - `garbage_dataset` and `tricascade` carry higher provenance/web-source uncertainty (e.g., mixed web-compiled categories like `B_Animal Dead Body`, `X_Bandai`, `Z_A_Diaper`) and are **not recommended by default** without explicit user sign-off.
- **Number of Images (Verified from HF dataset card):**
  - Total: **29,849 images** (`train`: 20,894; `validation`: 4,477; `test`: 4,478).
  - Download size: **2,068,691,097 bytes (~2.07 GB)** Parquet files.
- **Available Classes:**
  - Harmonized top-level (6): `cardboard` (4,849), `glass` (5,000), `metal` (5,000), `paper` (5,000), `plastic` (5,000), `trash` (5,000).
  - Granular `original_label`s in `household_garbage` train split (verified): `cardboard_boxes` (366), `cardboard_packaging` (358), `aluminum_soda_cans` (346), `glass_food_jars` (341), `steel_food_cans` (336), `aluminum_food_cans` (328), `aerosol_cans` (325), `glass_cosmetic_containers` (324), `glass_beverage_bottles` (317), `magazines` (272), `food_waste` (271), `paper_cups` (271), `newspaper` (266), `office_paper` (265), `styrofoam_food_containers` (265), `eggshells` (263), `styrofoam_cups` (254), `tea_bags` (254), `plastic_food_containers` (242), `plastic_straws` (242), `plastic_detergent_bottles` (239), `plastic_shopping_bags` (236), `plastic_cup_lids` (231), `plastic_trash_bags` (230), `plastic_soda_bottles` (229), `disposable_plastic_cutlery` (228), `plastic_water_bottles` (222), etc.
- **Annotation Format:** Hugging Face Parquet with `image`, `label_name`, `source_dataset`, `original_label`, `image_context`.
- **Relevance to OLARA:** Filtering to `source_dataset == 'household_garbage'` unlocks granular classes missing in TACO/TrashNet alone (specifically `Koran` / `newspaper`, `Kaleng` / `steel_food_cans`, `Botol Kemasan B3` / `plastic_detergent_bottles`, and substantially larger sample counts for `Arsip (HVS) Putih`, `Kardus`, `Alma Kaleng`, `Pet Bening`, and `Sedotan`).
- **Download Status:** `NOT_DOWNLOADED` (awaiting Phase 2 approval).
- **Limitations:**
  - Full Parquet download is ~2.07 GB even if filtering to `household_garbage` (unless downloaded selectively via HF streaming/Parquet row-group filtering).
  - Contains near-duplicates across sub-sources; requires perceptual hash deduplication against standalone TrashNet.
  - `plastic_soda_bottles` mixes clear and colored PET bottles, requiring careful mapping/review.
