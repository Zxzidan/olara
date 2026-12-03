# OLARA AI — Official 54-Label Taxonomy & Coverage Report (Phase 1)

**Source of Truth:** `app/Http/Controllers/AiScannerController.php::getWasteMaterialsList()`  
**Machine-Readable Mapping:** `ai/labels/olara_label_mapping.json`  
**Audit Date:** 2026-12-03

---

## 1. Executive Coverage Summary

OLARA defines **54 official material entries** (IDs `1–20`, `22–43`, `45–56`; IDs `21` and `44` are unused). After auditing all 6 candidate datasets for commercial licensing, annotation reliability, and semantic alignment:

| Eligibility Category | Count (of 54) | Official Material IDs | Notes |
| :--- | :---: | :--- | :--- |
| **`TRAINING_ELIGIBLE` (Tier 1: TACO + TrashNet)** | **8** | `1`, `2`, `3`, `9`, `13`, `19`, `24`, `56` | Direct/residual visual classes covered by Tier 1 alone (`Kardus`, `Duplek`, `Arsip HVS`, `Alma Kaleng`, `Pet Bening`, `P. Campur`, `Beling / Kaca`, `Sampah Campur`) |
| **`TRAINING_ELIGIBLE_TIER2` (Unlocked by Tier 2 `household_garbage` MIT subset)** | **3** | `7`, `30`, `42` | `Kaleng` (steel food cans), `Botol Kemasan B3` (detergent HDPE), `Koran` (newspaper) |
| **`HIERARCHICAL_CONFIRM_REQUIRED` (Shared parent visual class)** | **6** | `17`, `18`, `23`, `38`, `47`, `49` | Subgrades/colors not separated in public labels (`Aqua Gelas PP A/B/Kotor`, `Sedotan Bening/Warna`, `Multilayer`) |
| **`INSUFFICIENT_DATA`** | **36** | `4, 5, 6, 8, 10, 11, 12, 14, 15, 16, 20, 22, 25, 26, 27, 28, 29, 31, 32, 33, 34, 35, 36, 37, 39, 40, 41, 43, 45, 46, 48, 50, 51, 52, 53, 54` | Zero or < 30 verified instances in commercially usable datasets; requires local OLARA collection |
| **`NON_VISUAL_SERVICE`** | **1** | `55` | `Jasa pengangkutan, pemilahan, pengolahan` (tariff item, not a visual object) |
| **Total Official Materials** | **54** | `1–20, 22–43, 45–56` | **100% accounted for** |

### Key Takeaway on Honest Claiming
- **Tier 1 alone (TACO + TrashNet)** supports **10 canonical visual classes** covering **8 direct/residual OLARA IDs** (`1, 2, 3, 9, 13, 19, 24, 56`) plus **6 hierarchical confirmation variants** (`17, 18, 23, 38, 47, 49`) — i.e., **14 of 54 official IDs** (with `Kaleng` ID `7` having only 34 crops in TACO).
- **Tier 1 + Tier 2 (`TrashBusters/combined::household_garbage` MIT subset)** unlocks **13 canonical visual classes** covering **11 direct/residual OLARA IDs** (`1, 2, 3, 7, 9, 13, 19, 24, 30, 42, 56`) plus **6 hierarchical confirmation variants** (`17, 18, 23, 38, 47, 49`) — i.e., **17 of 54 official IDs**.
- **36 physical materials** are explicitly marked `INSUFFICIENT_DATA` and **1** (`ID 55`) is `NON_VISUAL_SERVICE`. They will remain selectable in the manual dropdown/search UI and will **never** be falsely claimed as supported by the trained vision model without verified data.

---

## 2. Complete 54-Material Mapping Table

*(Note: Tier 1 counts reflect verified TACO `annotations.json` instances + TrashNet images. Tier 2 counts reflect verified `train`-split counts from `TrashBusters/combined` where `source_dataset == 'household_garbage'`.)*

| ID | Official Name | Category | External Dataset Mappings (Original Labels) | Tier 1 Count | Tier 2 Train Count | Dataset Sources | Training Eligibility | Missing Data Status |
| :---: | :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **1** | Kardus | Kertas | TACO: `Corrugated carton` (64); TrashNet: `cardboard` (403); Tier 2: `cardboard_boxes` (366), `cardboard_packaging` (358) | 467 | 724 | TACO, TrashNet, HH-Garbage | `TRAINING_ELIGIBLE` | `COVERED` |
| **2** | Duplek | Kertas | TACO: `Other carton` (93), `Meal carton` (30), `Egg carton` (11) | 134 | 0 | TACO | `TRAINING_ELIGIBLE` | `COVERED_LOW_COUNT` |
| **3** | Arsip (HVS) Putih | Kertas | TACO: `Normal paper` (82); TrashNet: `paper` (594); Tier 2: `office_paper` (265) | 676 | 265 | TACO, TrashNet, HH-Garbage | `TRAINING_ELIGIBLE` | `COVERED` |
| **4** | Buku Cetak Bersih Tanpa Kulit | Kertas | *None* (`magazines` excluded — glossy ≠ coverless printed book) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **5** | Besi | Logam | TACO: `Scrap metal` (20, ambiguous ferrous/non-ferrous) | 20 | 0 | TACO | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **6** | Rongsok | Logam | TACO: `Scrap metal` (20, ambiguous mixed scrap) | 20 | 0 | TACO | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **7** | Kaleng | Logam | TACO: `Food Can` (34); Tier 2: `steel_food_cans` (336) | 34 | 336 | TACO, HH-Garbage | `TRAINING_ELIGIBLE_TIER2` | `TIER2_REQUIRED` |
| **8** | Alma Panci | Logam | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **9** | Alma Kaleng | Logam | TACO: `Drink can` (229); Tier 2: `aluminum_soda_cans` (346) | 229 | 346 | TACO, HH-Garbage | `TRAINING_ELIGIBLE` | `COVERED` |
| **10** | Seng | Logam | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **11** | Pet Bening Mix +Blues | Plastik | *Hold:* WaRP `bottle-blue` / `bottle-transp` (license unverified) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **12** | Pet Biru Mix | Plastik | *Hold:* WaRP `bottle-blue` / `bottle-blue-full` (license unverified) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **13** | Pet Bening | Plastik | TACO: `Clear plastic bottle` (285); Tier 2: `plastic_water_bottles` (222) | 285 | 222 | TACO, HH-Garbage | `TRAINING_ELIGIBLE` | `COVERED` |
| **14** | Pet Warna | Plastik | *Excluded:* TACO `Other plastic bottle` (50) mixes HDPE & PET; WaRP on hold | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **15** | Lasegar | Plastik | *None* (brand-specific) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **16** | Ember Warna | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **17** | Aqua Gelas PP A | Plastik | TACO: `Disposable plastic cup` (104, family `plastic_cup_pp`) | 104 | 0 | TACO | `HIERARCHICAL_CONFIRM_REQUIRED` | `HIERARCHICAL_ONLY` |
| **18** | Aqua Gelas PP B | Plastik | TACO: `Disposable plastic cup` (104, family `plastic_cup_pp`) | 104 | 0 | TACO | `HIERARCHICAL_CONFIRM_REQUIRED` | `HIERARCHICAL_ONLY` |
| **19** | P. Campur | Plastik | TACO: `Plastic film` (451), `Other plastic` (273), `Other plastic wrapper` (260), `Single-use carrier bag` (61), `Disposable food container` (38), `Plastic utensils` (37), `Garbage bag` (31); Tier 2: `plastic_shopping_bags` (236), `plastic_trash_bags` (230) | 1,151 | 466 | TACO, HH-Garbage | `TRAINING_ELIGIBLE` | `COVERED` |
| **20** | Mountea PP SABLON/ Ale - Ale | Plastik | *None* (brand-specific) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **22** | Jelantah | Minyak & Khusus | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **23** | Multilayer | Plastik | TACO: `Crisp packet` (39, grouped under `plastic_mixed_film`) | 39 | 0 | TACO | `HIERARCHICAL_CONFIRM_REQUIRED` | `INSUFFICIENT_STANDALONE` |
| **24** | Beling / Kaca | Kaca | TACO: `Glass bottle` (104), `Broken glass` (138), `Glass jar` (6), `Glass cup` (6); TrashNet: `glass` (501); Tier 2: `glass_beverage_bottles` (317), `glass_food_jars` (341), `glass_cosmetic_containers` (324) | 755 | 982 | TACO, TrashNet, HH-Garbage | `TRAINING_ELIGIBLE` | `COVERED` |
| **25** | Karung PP | Plastik | TACO: `Polypropylene bag` (3) | 3 | 0 | TACO | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **26** | Karung Pet | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **27** | Botol Infus LDPE | Plastik | *None* (medical) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **28** | Jerigen Hemodialisa HDPE | Plastik | *None* (medical — NOT merged with detergent bottles) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **29** | Spruit PP | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **30** | Botol Kemasan B3 | Plastik | Tier 2: `plastic_detergent_bottles` (239) | 0 | 239 | HH-Garbage | `TRAINING_ELIGIBLE_TIER2` | `TIER2_REQUIRED` |
| **31** | Tutup Galon | Plastik | *Excluded:* TACO `Plastic bottle cap` (209) are small bottle caps, not 19L gallon caps | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **32** | Tabung Gas | Logam & Khusus | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **33** | Tali Plastik | Plastik | TACO: `Rope & strings` (29, mixed fiber & plastic) | 29 | 0 | TACO | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **34** | Sepatu Bekas | Lainnya | TACO: `Shoe` (7) (*mostafaabla* excluded for license) | 7 | 0 | TACO | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **35** | Sepatu Safety Bekas | Lainnya | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **36** | Plastik Mika | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **37** | PVC & Banner Spanduk | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **38** | Sedotan / Pipet Bening | Plastik | TACO: `Plastic straw` (157); Tier 2: `plastic_straws` (242) — family `plastic_straw` | 157 | 242 | TACO, HH-Garbage | `HIERARCHICAL_CONFIRM_REQUIRED` | `HIERARCHICAL_ONLY` |
| **39** | Mainan | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **40** | PCB TV | E-Waste | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **41** | Kabel | E-Waste | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **42** | Koran | Kertas | Tier 2: `newspaper` (266) | 0 | 266 | HH-Garbage | `TRAINING_ELIGIBLE_TIER2` | `TIER2_REQUIRED` |
| **43** | Kornis Roll | Kertas | *Excluded:* TACO `Toilet tube` (5) ≠ industrial cornice core | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **45** | Baju Bekas | Tekstil | *None* (*mostafaabla* excluded for license) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **46** | Ban Bekas | Karet | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **47** | Sedotan pipet Warna | Plastik | TACO: `Plastic straw` (157); Tier 2: `plastic_straws` (242) — family `plastic_straw` | 157 | 242 | TACO, HH-Garbage | `HIERARCHICAL_CONFIRM_REQUIRED` | `HIERARCHICAL_ONLY` |
| **48** | Pet mix kotor | Plastik | *None* (no soil-grade labels on PET) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **49** | Gelas PP Mix Kotor | Plastik | TACO: `Disposable plastic cup` (104, family `plastic_cup_pp`) | 104 | 0 | TACO | `HIERARCHICAL_CONFIRM_REQUIRED` | `HIERARCHICAL_ONLY` |
| **50** | Botol Soya | Plastik | *None* (brand-specific) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **51** | Botol Milku | Plastik | *None* (brand-specific) | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **52** | AKRILIK | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **53** | micca | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **54** | Kerasan / Hitaman | Plastik | *None* | 0 | 0 | — | `INSUFFICIENT_DATA` | `INSUFFICIENT_DATA` |
| **55** | Jasa pengangkutan, pemilahan, pengolahan | Jasa | *None* (service tariff item) | 0 | 0 | — | `NON_VISUAL_SERVICE` | `NON_VISUAL_SERVICE` |
| **56** | Sampah Campur | Campuran | TACO: `Cigarette` (667), `Unlabeled litter` (517), `Styrofoam piece` (112), `Foam food container` (15), `Foam cup` (13), `Food waste` (8); TrashNet: `trash` (137); Tier 2: `food_waste` (271), `eggshells` (263), `tea_bags` (254), `styrofoam_food_containers` (265), `styrofoam_cups` (254) | 1,469 | 1,307 | TACO, TrashNet, HH-Garbage | `TRAINING_ELIGIBLE` | `COVERED` |

*(Note: `HH-Garbage` denotes `TrashBusters/combined` filtered strictly to `source_dataset == 'household_garbage'`.)*

---

## 3. Technical Justifications for Grouping & Exclusions

1. **No Merging Across Incompatible Materials**:
   - **TrashNet `metal` (410)** is **excluded** from `Alma Kaleng` (ID 9) and `Kaleng` (ID 7) unless manually audited, because TrashNet merges aluminum UBC cans, tin cans, and miscellaneous metal items into one coarse folder.
   - **TrashNet `plastic` (482)** is **excluded** from `Pet Bening` (ID 13) because it mixes PET bottles, HDPE jugs, cups, and plastic bags.
   - **TACO `Drink carton` (45)** is **excluded** from `Kardus` (ID 1) and `Duplek` (ID 2) because TetraPak cartons contain aluminum foil and polyethylene layers.
   - **TACO `Plastic bottle cap` (209)** is **excluded** from `Tutup Galon` (ID 31) because small water/soda caps differ visually and by resin/pricing from 19L dispenser gallon caps.
   - **Tier 2 `plastic_detergent_bottles` (239)** maps to `Botol Kemasan B3` (ID 30) and is **never** merged with medical `Jerigen Hemodialisa HDPE` (ID 28).
2. **Hierarchical Confirmation Classes**:
   - `plastic_cup_pp` (`17`, `18`, `49`) and `plastic_straw` (`38`, `47`) represent genuine visual families where public annotations cannot distinguish OLARA's cleanliness grade (`PP A` vs. `PP B` vs. `Kotor`) or straw color (`Bening` vs. `Warna`). The scanner UI will surface the parent detection and prompt the user to confirm the exact OLARA sub-variant before saving.
3. **Residual / Negative Class (`residual_mixed_waste` -> ID 56 / Abstention)**:
   - Including non-recyclable items (cigarettes, styrofoam, organic food scraps, general trash) prevents closed-world forced predictions where a banana peel or styrofoam box would otherwise be misclassified as cardboard or plastic.
