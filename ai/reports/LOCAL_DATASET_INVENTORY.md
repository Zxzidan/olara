# OLARA AI — Local Dataset Inventory & Provenance Audit (STEP A & STEP B)

**Audit Date:** 2026-12-03  
**Machine-Readable Output:** `ai/reports/dataset_inventory.json`  
**Inspection Script:** `ai/scripts/inspect_datasets.py` (executed read-only in `72.05s` across **26,615** total images)  
**Original Sources Policy:** All three Downloads folders were inspected strictly read-only and remain completely untouched.

---

## 1. Executive Comparison of Local Datasets

| Metric | Dataset 1: `Recycling dataset` | Dataset 2: `New Trash` | Dataset 3: `Trash Net` |
| :--- | :--- | :--- | :--- |
| **Local Path** | `C:\Users\Thinkpad\Downloads\Recycling dataset` | `C:\Users\Thinkpad\Downloads\New Trash` | `C:\Users\Thinkpad\Downloads\Trash Net` |
| **Upstream Identity** | `NawanolT/Garbage-Dataset` (*Sustainability*, 2026) | `new-dataset-trash-type-v2` (unattributed composite) | `garythung/trashnet` (`dataset-resized`) |
| **Total Images** | **15,681** | **8,407** | **2,527** |
| **Non-Image Files** | `README.md` (1,090 B) | `new-dataset-trash-type-v2/README.md` (750 B) | None |
| **Total Size** | **146.50 MB** | **390.56 MB** | **41.28 MB** |
| **Folder Hierarchy** | Pre-split `train/` (10,192), `val/` (2,262), `test/` (3,227) × 13 classes | `new-dataset-trash-type-v2/` × 9 classes | `dataset-resized/` × 6 classes |
| **File Extensions** | `.jpg` (15,681) | `.jpg` (7,913), `.jpeg` (494) | `.jpg` (2,527) |
| **Actual PIL Formats & Modes** | `JPEG` (15,681), `RGB` (15,681) | `JPEG` (8,392 `RGB`), **`PNG` (15 `P` palette mode disguised as `.jpg`/`.jpeg`)** | `JPEG` (2,527), `RGB` (2,527) |
| **Dimensions (W × H)** | Uniform `224 × 224` (all 15,681) | Variable: `51×88` to `865×867` (median `400×384`) | Uniform `512 × 384` (all 2,527) |
| **File Size (KB)** | Min `2.68`, Median `9.17`, Max `26.85` | Min `1.21`, Median `13.62`, Max `237.57` | Min `5.47`, Median `15.02`, Max `56.51` |
| **Corrupted Images** | **0** | **0** | **0** |
| **Within-Dataset Exact Dupes (SHA-256)** | 16 extra copies (16 clusters) | 3 extra copies (3 clusters) | 3 extra copies (3 clusters) |
| **Within-Dataset Exact dHash Dupes** | 31 extra copies (24 clusters) | 28 extra copies (26 clusters) | 8 extra copies (6 clusters) |
| **Within-Dataset Cross-Class Conflicts** | 0 SHA-256 (`2` dHash) | **3 SHA-256** (`15` dHash) | **3 SHA-256** (`4` dHash) |
| **Pre-Augmented Files** | None observed by filename | **494 `aug_*` files** (397 in `e-waste`, 97 in `trash`) | None |
| **Repository / Local License** | GitHub repo: **MIT**; images from 12 public datasets, social media & author photos | **No LICENSE file**; contains non-commercial `mostafaabla` images | GitHub repo: **MIT** (`garythung/trashnet`) |
| **Commercial Clearance** | **REVIEW REQUIRED** (social media & mixed public sources) | **RESTRICTED / CONTAMINATED** (`mostafaabla` non-commercial + no license) | **APPROVED** (MIT with notice; standard packaging caveat) |

---

## 2. Detailed Dataset Findings

### Dataset 1 — Recycling Dataset (`C:\Users\Thinkpad\Downloads\Recycling dataset`)
- **Provenance (`README.md`):** *Garbage-Dataset* from Theera-Ampornpunt et al., *"Sustainable Waste Management Through Deep Learning: A Knowledge Distillation Framework for Real-Time Garbage Classification,"* *Sustainability*, vol. 18, no. 13, Art. no. 6392, Jun. 2026 (`doi: 10.3390/su18136392`), GitHub `NawanolT/Garbage-Dataset`.
- **License Nuance:** While the GitHub repository itself carries an **MIT License**, `README.md` explicitly states: *"Dataset sources include public datasets, social media platforms, and original photographs taken by the authors."* Under commercial software due diligence, a repository MIT license does **not** automatically confer commercial rights to third-party social media photographs or unspecified upstream datasets.
- **Class Distribution (13 Classes, Pre-Split):**

| Class | Train | Val | Test | Total | Share |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `Plastic` | 4,642 | 1,072 | 1,428 | **7,142** | 45.5% |
| `Foam` | 834 | 192 | 257 | **1,283** | 8.2% |
| `Metal` | 710 | 164 | 219 | **1,093** | 7.0% |
| `Glass` | 602 | 139 | 185 | **926** | 5.9% |
| `Food` | 571 | 132 | 176 | **879** | 5.6% |
| `Appliance` | 569 | 131 | 175 | **875** | 5.6% |
| `Cardboard` | 534 | 124 | 164 | **822** | 5.2% |
| `Paper-Other` | 512 | 118 | 158 | **788** | 5.0% |
| `Paper-White` | 395 | 91 | 121 | **607** | 3.9% |
| `Other` | 363 | 83 | 112 | **558** | 3.6% |
| `Construction-Metal` | 167 | 39 | 51 | **257** | 1.6% |
| `Paper-Milk_Carton` | 158 | 36 | 49 | **243** | 1.5% |
| `Construction-Nonmetal` | 135 | 31 | 42 | **208** | 1.3% |
| **Total** | **10,192** | **2,262** | **3,227** | **15,681** | **100%** |

- **Technical Notes:**
  - Every image is already resized to `224×224` RGB JPEG (low disk size ~9.57 KB mean, mild JPEG compression).
  - Severe class imbalance (`Plastic` = 7,142 vs. `Construction-Nonmetal` = 208, ratio `34.3:1`).
  - Cross-dataset dHash check revealed overlap with `New Trash` (e.g., `Appliance` contains battery images matching `battery*.jpg`, so `Appliance` is broader than large white goods).

---

### Dataset 2 — New Trash (`C:\Users\Thinkpad\Downloads\New Trash`)
- **Provenance (`README.md` + Filename Forensics):** No author attribution and **no LICENSE file** are present. `README.md` only documents a *cluster-based downsampling* method (ResNet50 2048-d features + `MiniBatchKMeans` selecting ~1,000 images per class).
- **Sub-Source Composition (Observed via Filename Prefixes):**
  - **`cardboard` (893):** `cardboard` (588, TrashNet/legacy), `Cardboard` (305, RealWaste-style).
  - **`e-waste` (993):** **`aug` (397 pre-augmented)**, `pcb` (75), `Mouse` (71), `Player` (64), `Printer` (62), `Television` (61), `Washing_Machine` (60), `Mobile` (57), `Keyboard` (53), `Microwave` (49), `battery` (44).
  - **`glass` (948):** `white-glass` (248), `brown-glass` (218), `green-glass` (202) [*all `mostafaabla`*], `Glass` (141), `glass` (139).
  - **`metal` (901):** `Metal` (470), `metal` (431).
  - **`organic` (967):** `biological` (413, *`mostafaabla`*), `organic` (194), `Vegetation` (191), `Food Organics` (169).
  - **`paper` (853):** `paper` (554), `Paper` (299).
  - **`plastic` (891):** `Plastic` (476), `plastic` (415).
  - **`textile` (985):** `clothes` (700, *`mostafaabla`*), `shoes` (230, *`mostafaabla`*), `Textile Trash` (55, *RealWaste*).
  - **`trash` (976):** `battery` (368, *`mostafaabla`*), `trash` (272), `Miscellaneous Trash` (239), **`aug` (97 pre-augmented)**.
- **Critical Provenance & Quality Hazards:**
  1. **License Contamination:** Embeds thousands of images from `mostafaabla/garbage-classification` (`clothes`, `shoes`, `white/brown/green-glass`, `biological`, `battery`), which are explicitly **web-scraped for non-commercial use only**.
  2. **Massive Duplication with `Trash Net`:** **1,546** exact SHA-256 identical files (`new_trash__vs__trash_net`), meaning over 61% of `Trash Net` is duplicated verbatim inside `New Trash`.
  3. **Data Leakage Risk (`aug_*`):** **494** pre-augmented files (`aug_0_*.jpeg`) would leak augmented variants across splits if not stripped before splitting.
  4. **Label Mixing:** `textile` mixes `shoes` (230) with `clothes` (700); `trash` contains 368 `battery` images while `e-waste` also contains 44 `battery` images.
  5. **Format Mismatch:** 15 files are actually `PNG` in palette mode (`P`) saved with `.jpg`/`.jpeg` extensions.

---

### Dataset 3 — TrashNet (`C:\Users\Thinkpad\Downloads\Trash Net`)
- **Provenance & License:** Standard `dataset-resized` release from `garythung/trashnet` (**MIT License**).
- **Class Distribution (6 Classes, 2,527 Images):** `paper` (594), `glass` (501), `plastic` (482), `metal` (410), `cardboard` (403), `trash` (137).
- **Quality Findings:**
  - All `512 × 384` RGB JPEG, `0` corrupted files.
  - **3 exact SHA-256 cross-class label conflicts** exist inside TrashNet itself (and are also inherited verbatim by `New Trash`):
    1. `glass/glass115.jpg` == `metal/metal91.jpg` (`sha256: 81546d1362d75fc6`)
    2. `glass/glass176.jpg` == `plastic/plastic152.jpg` (`sha256: c41b99aec8a3257c`)
    3. `glass/glass389.jpg` == `plastic/plastic332.jpg` (`sha256: e971f4f8f50e960e`)
  - All 3 conflicting pairs must be removed or resolved before splitting.
  - **Domain Limitation:** Studio white posterboard backgrounds and coarse labels (`plastic`, `metal`, `paper`).

---

## 3. Cross-Dataset Overlap & Disk Budget

### Cross-Dataset Overlap Measured
- **Exact SHA-256 Overlap:**
  - `new_trash` ↔ `trash_net`: **1,546** shared SHA-256 hashes
  - `recycling_dataset` ↔ `trash_net`: **0** exact SHA-256 (differs due to `224×224` resizing)
  - `recycling_dataset` ↔ `new_trash`: **0** exact SHA-256
- **Exact dHash Overlap (Perceptual Near-Duplicates):**
  - `new_trash` ↔ `trash_net`: **1,544** clusters
  - `new_trash` ↔ `recycling_dataset`: **21** clusters (includes `Appliance` ↔ `battery` and `Plastic` ↔ `battery`)
  - `recycling_dataset` ↔ `trash_net`: **7** clusters (includes `dhash=0000000000000080` near-blank white sheets)

### Disk Space Budget
- Combined raw datasets size: **578.34 MB** (`146.50 + 390.56 + 41.28`).
- Free space on `C:\`: **103.30 GB** (of `237.83 GB` total).
- **Storage Optimization:** Do **not** copy raw datasets redundantly into `ai/datasets/raw/`. Point `prepare_dataset.py` directly at the read-only Downloads paths via `ai/datasets/metadata/source_manifests.json`, writing only clean, deduplicated, normalized `train`/`validation`/`test` splits into `ai/datasets/processed/`.

---

## 4. Preliminary Impact on OLARA's 54 Official Materials

Because **none** of the three local datasets annotate resin sub-types (`Pet Bening` vs. `Pet Biru Mix` vs. `Pet Warna`), cleanliness sub-grades (`Aqua Gelas PP A` vs. `B` vs. `Kotor`), or specific Indonesian items (`Jelantah`, `Tabung Gas`, `Lasegar`, `Mountea`, `Botol Infus LDPE`, `Jerigen Hemodialisa HDPE`), the three local datasets **cannot honestly support 54-class granular resin identification**.

Instead, depending on which provenance policy is approved for Phase 4–6, the local datasets reliably support **material-level & pathway-level classes** that map cleanly to OLARA's taxonomy while marking unsupported granular materials as `INSUFFICIENT_DATA` (manual confirmation/selection required):
- `Cardboard` (`Recycling` + `TrashNet`) → ID `1` (`Kardus`)
- `Paper-White` (`Recycling`) / audited `paper` → ID `3` (`Arsip (HVS) Putih`)
- `Paper-Other` (`Recycling`) → Hierarchical paper (`Kertas` family: confirmation between `Duplek` ID `2`, `Buku` ID `4`, `Koran` ID `42`)
- `Glass` (`Recycling` + `TrashNet`) → ID `24` (`Beling / Kaca`)
- `Metal` (`Recycling` + `TrashNet`) → Hierarchical `Logam` family (`Kaleng` ID `7` / `Alma Kaleng` ID `9` / `Besi` ID `5` / `Rongsok` ID `6` — requires user confirmation because `Metal` combines beverage cans, food tins, and scrap)
- `Plastic` (`Recycling` + `TrashNet`) → Hierarchical `Plastik` family (`Pet Bening` ID `13` / `P. Campur` ID `19` / `Botol Kemasan B3` ID `30` — requires confirmation because `Plastic` combines PET bottles, HDPE containers, cups, and bags)
- `Construction-Metal` (`Recycling`) → `Besi` / `Rongsok` / `Seng` (`Logam` confirmation)
- `Appliance` (`Recycling`) / cleaned `e-waste` → `PCB TV` / `Kabel` (`E-Waste` confirmation; note `Appliance` also contains batteries/small appliances)
- `Foam` + `Food` + `Other` + `Construction-Nonmetal` + `trash` + `Paper-Milk_Carton` → `residual_non_buyback` / `Sampah Campur` (ID `56`) or abstention (`Unsupported / Non-Recyclable`), preventing non-recyclable food/foam/tetra-cartons from masquerading as high-value plastics or metals.
- `Textile` (`Textile Trash` / `clothes` if cleared, `shoes` if cleared) → **Only usable if commercial license is cleared**; currently `mostafaabla` clothes/shoes are non-commercial.
