# OLARA AI — Option A Official 54-Label Mapping Report

**Provenance Policy:** **Option A (Strict Commercial Provenance)**  
**Source of Truth:** `app/Http/Controllers/AiScannerController.php::getWasteMaterialsList()` (54 IDs: `1–20`, `22–43`, `45–56`)  
**Machine-Readable File:** `ai/labels/olara_label_mapping.json`  
**Updated:** 2026-12-03

---

## 1. Approved & Excluded Sources (Option A)

| Source | License & Verification | Raw Images Used | Status |
| :--- | :--- | :---: | :--- |
| **TrashNet (`dataset-resized`)** (`C:\Users\Thinkpad\Downloads\Trash Net`) | **MIT License** (`garythung/trashnet`) | **2,527** | **INCLUDED** |
| **RealWaste Verified Subset** (`C:\Users\Thinkpad\Downloads\New Trash\new-dataset-trash-type-v2`) | **CC BY 4.0** (UCI ML Repository ID `908`, DOI `10.24432/C5SS4G`, `524×524` exact RealWaste prefix match) | **2,290** active + **55** `Textile Trash` OOD holdout | **INCLUDED** (`Textile Trash` held out for OOD testing only) |
| **`mostafaabla` non-commercial images in `New Trash`** (`clothes`, `shoes`, `white/brown/green-glass`, `biological`, `battery`) | Web-scraped non-commercial restrictions | `0` | **EXCLUDED** |
| **`aug_*` pre-augmented files in `New Trash`** (494 files) | Split leakage risk + unverified provenance | `0` | **EXCLUDED** |
| **Unattributed legacy/mixed files in `New Trash`** (`e-waste` devices, `organic`, lowercase duplicates) | Unverified upstream provenance | `0` | **EXCLUDED** |
| **`Recycling dataset`** (`NawanolT/Garbage-Dataset`) | GitHub MIT repo, mixed social media & 12 public sources | `0` | **EXCLUDED (deferred per Option A)** |

---

## 2. Canonical 7-Class Training Taxonomy

Because TrashNet (6 classes) and RealWaste (9 classes) label items at the **material/pathway level** rather than Indonesian resin subgrades, forcing a prediction to a specific subgrade like `Pet Bening` or `Alma Kaleng` without resin/grade data would violate OLARA's accuracy rules. Therefore, the model trains on **7 commercially cleared canonical classes**:

| Class ID | Canonical Class | TrashNet | RealWaste (`524×524`) | Raw Total | OLARA Mapping Behavior |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **0** | `cardboard` | 403 | 305 | **708** | **Direct (`TRAINING_ELIGIBLE`)** → ID `1` (`Kardus`) |
| **1** | `glass` | 501 | 141 | **642** | **Direct (`TRAINING_ELIGIBLE`)** → ID `24` (`Beling / Kaca`) |
| **2** | `metal` | 410 | 470 | **880** | **Hierarchical (`HIERARCHICAL_CONFIRM_REQUIRED`)** → Prompt confirmation across `Logam`: `Alma Kaleng` (`9`), `Kaleng` (`7`), `Besi` (`5`), `Rongsok` (`6`) |
| **3** | `organic` | 0 | 360 (`Food Organics` 169 + `Vegetation` 191) | **360** | **Residual Non-Buyback** → Abstain from recyclable pricing / `Sampah Campur` (`56`) |
| **4** | `paper` | 594 | 299 | **893** | **Hierarchical (`HIERARCHICAL_CONFIRM_REQUIRED`)** → Prompt confirmation across `Kertas`: `Arsip (HVS) Putih` (`3`), `Duplek` (`2`), `Buku Cetak` (`4`), `Koran` (`42`) |
| **5** | `plastic` | 482 | 476 | **958** | **Hierarchical (`HIERARCHICAL_CONFIRM_REQUIRED`)** → Prompt confirmation across `Plastik`: `Pet Bening` (`13`), `P. Campur` (`19`), `Pet Warna` (`14`), `Aqua Gelas PP A` (`17`), `Botol Kemasan B3` (`30`) |
| **6** | `residual_trash` | 137 | 239 (`Miscellaneous Trash`) | **376** | **Residual (`TRAINING_ELIGIBLE`)** → `Sampah Campur` (`56`) / unsupported abstention |
| **OOD** | `textile_trash` (holdout) | 0 | 55 (`Textile Trash`) | **55** | **`INSUFFICIENT_DATA` (NOT trained)** → Reserved for unsupported-material abstention testing |

---

## 3. Coverage Summary Across All 54 Official OLARA Materials

| Eligibility Status | Count (of 54) | Official Material IDs |
| :--- | :---: | :--- |
| `TRAINING_ELIGIBLE` (Direct visual 1:1 / residual) | **3** | `1` (*Kardus*), `24` (*Beling / Kaca*), `56` (*Sampah Campur*) |
| `HIERARCHICAL_CONFIRM_REQUIRED` (Coarse parent class; user selects variant) | **14** | `2, 3, 4, 42` (*Paper family*); `5, 6, 7, 9` (*Metal family*); `13, 14, 17, 19, 30` (*Plastic family*) — *(exact count: 13 IDs: `2, 3, 4, 5, 6, 7, 9, 13, 14, 17, 19, 30, 42`)* |
| `INSUFFICIENT_DATA` (Manual selection only; never guessed by model) | **37** | `8, 10, 11, 12, 15, 16, 18, 20, 22, 23, 25–29, 31–41, 43, 45–54` |
| `NON_VISUAL_SERVICE` | **1** | `55` (*Jasa pengangkutan, pemilahan, pengolahan*) |
| **Total** | **54** | `3 + 13 + 37 + 1 = 54` |

*(Complete per-ID entries are stored in `ai/labels/olara_label_mapping.json`.)*
