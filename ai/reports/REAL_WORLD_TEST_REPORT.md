# OLARA AI Waste Intelligence — Phase 10 Real-World & Browser Test Report

**Test Date:** 2026-12-03  
**Automated E2E Output:** [`ai/evaluation/real_world_e2e.json`](file:///c:/Users/Thinkpad/Downloads/olara/ai/evaluation/real_world_e2e.json)  
**Test Harness Script:** [`ai/scripts/verify_laravel_scanner_e2e.py`](file:///c:/Users/Thinkpad/Downloads/olara/ai/scripts/verify_laravel_scanner_e2e.py)  
**Execution Environment:** Headless System Chrome (WebGL) against PHP-CLI-rendered `scanner.index` Blade HTML + Vite build (`public/build/assets/app-BLZ9AEso.css`, `143.40 kB`), because Laravel Herd Desktop was offline during automation (`live_herd_available: false`).

---

## 1. Automated Desktop & Mobile Chromium Verification Results

| Check | Result | Measured Detail |
|---|---|---|
| Desktop (`1280×800`) Init & Model Load | **PASSED** | `activeEngineMode: "custom"`, `version: "olara-waste-v1.0.0-option-a"`, `nav_plus_model_ready_ms: 51960.71` (includes initial CDN fetch for TFJS/COCO-SSD/layouts + `3.7 MB` custom model) |
| Official Material Selector Count | **PASSED** | `54` official OLARA materials rendered in `#materialSelectInput` |
| TensorFlow.js Tensor Lifecycle (Memory Leak Check) | **PASSED** | `tensors_before = 376` → after 13 consecutive image inferences `tensors_after = 376` (**`tensor_delta = 0`**) |
| Uncaught Page Errors (`pageerror`) | **PASSED** | `0` (`[]`) |
| Spoofed Non-Image Upload (`.jpg` with `<script>` bytes) | **PASSED** | Rejected immediately (`File Ditolak: Signature biner file tidak cocok dengan JPEG, PNG, atau WebP yang sah.`) |
| Mobile (`390×844`) Layout & Upload | **PASSED** | `scrollWidth = 390`, `innerWidth = 390` (`overflowX: false`); cardboard inferred at `93%` (`Kardus`, `427.41 ms`) |
| Custom Model HTTP 500 Fallback Simulation | **PASSED** | Switched cleanly to `activeEngineMode: "legacy"`, badge `Mode Alternatif (Legacy)`, explicit error banner displayed, cardboard mapped at `30%` (`1067.81 ms`) |

*Console Warning Note:* 1 browser console CSP message originated from third-party `https://snap-assets.sandbox.midtrans.com` loaded by shared layout (`layouts/app.blade.php`), unrelated to scanner JS; zero TensorFlow.js or `olara-scanner.js` errors occurred.

---

## 2. Scenario Matrix Results (Desktop Chromium WebGL)

| Scenario | UI Prediction / Title | Confidence & Tier | Form Behavior Before Confirm | After Confirmation Click | UI Elapsed (ms) |
|---|---|---|---|---|---:|
| Cardboard (clean) | `Kardus` (Direct ID `1`) | `93%` (High Direct) | Auto-selected (`Rp 1.000 / kg`, submit enabled) | N/A | `1673.55` |
| Glass (clean) | `Beling / Kaca` (Direct ID `24`) | `100%` (High Direct) | Auto-selected (`Rp 150 / kg`, submit enabled) | N/A | `421.23` |
| Paper (clean) | `Kandidat Famili: Kertas` | `75%` (High Hierarchical) | Submit **disabled** (`4` sub-options) | Selected `Arsip (HVS) Putih` (`ID 3`, `Rp 5.000`) | `893.94` |
| Plastic (clean) | `Kandidat Famili: Plastik` | `97%` (High Hierarchical) | Submit **disabled** (`5` sub-options) | Selected `Pet Bening` (`ID 13`, `Rp 15.000`) | `456.75` |
| Metal (clean) | `Kandidat Famili: Logam` | `98%` (High Hierarchical) | Submit **disabled** (`4` sub-options) | Selected `Alma Kaleng` (`ID 9`, `Rp 35.000`) | `338.69` |
| Organic | `Sampah Organik` | `98%` (High Residual) | Non-buyback advisory; submit **disabled** | Confirmed `Sampah Campur` (`ID 56`, `Rp 12.500`) | `406.21` |
| Residual Trash | `Dugaan Awal: Sampah Campur / Residu` | `50%` (Medium) | Submit **disabled** (`10` options) | Confirmed `Sampah Campur` (`ID 56`) | `352.94` |
| OOD Textile (`Textile Trash`) | `Sampah Organik` | `84%` (Residual Confirm) | Non-buyback notice; did **not** auto-fill recyclable material | Required manual confirm | `449.44` |
| Non-Waste Synthetic | `Belum Teridentifikasi Otomatis` | `43%` (Low Abstain) | Abstained cleanly; submit **disabled** | Requires manual choice | `364.97` |
| Low Lighting Cardboard (`0.35x`) | `Dugaan Awal: Sampah Campur / Residu` | `48%` (Medium) | Image quality advisory; submit **disabled** | Confirmed manual choice | `313.30` |
| Blurred Plastic (`r=3.0`) | `Kandidat Famili: Plastik` | `79%` (High + Quality Warning) | Quality warning shown; submit **disabled** (`5` options) | Selected `Pet Bening` (`ID 13`) | `386.19` |
| Dark Background Metal | `Dugaan Awal: Sampah Campur / Residu` | `50%` (Medium + Non-Waste Warning) | COCO-SSD flagged `tv (61%)`; submit **disabled** | Confirmed choice | `1165.89` |
| Multi-Object 2×2 Collage | `Belum Teridentifikasi Otomatis` | `34%` (Low Abstain) | Abstained rather than guessing one item blindly | Requires manual/retake | `1674.88` |

---

## 3. Physical Smartphone Camera & Live Herd Manual Test Checklist — PENDING MANUAL VERIFICATION

> **Honest Disclosure:** Automated testing cannot access physical phone cameras or Herd Desktop (which was stopped during automation). These items are **NOT claimed as passed** and await manual verification by the user:

- [ ] **Herd Live Domain Smoke Test:** Start Herd Desktop, login via `http://olara.test/demo-login`, open `http://olara.test/scan`, confirm model status reads `AI Kustom Aktif`.
- [ ] **HTTPS / Phone Live Camera (`getUserMedia`):** Open OLARA over HTTPS (e.g., Herd TLS or tunnel) on Android Chrome & iOS Safari; tap **Aktifkan Kamera**, verify rear camera (`facingMode: environment`), tap **Ambil Foto & Deteksi**.
- [ ] **HTTP Non-Secure Helper Modal:** Open `http://olara.test/scan` on desktop/mobile HTTP and verify `#cameraHelpModal` + direct **Ambil Foto** fallback (`<input capture="environment">`) opens native camera cleanly.
- [ ] **Real-World Physical Objects (9 Materials × Lighting/Distance/Angle):**
  - [ ] Cardboard box (bright indoor, dim room, angled)
  - [ ] HVS/Newspaper (near & cluttered table)
  - [ ] Clear PET bottle vs colored plastic cup (transparent background vs dark table)
  - [ ] Glass bottle (natural daylight & indoor warm light)
  - [ ] Aluminum can & tin can (metal hierarchy confirmation UI)
  - [ ] Organic peels/leaves (verify non-buyback advisory before saving)
  - [ ] Mixed residual trash (medium/residual confirmation)
  - [ ] Fabric/clothing (`Baju Bekas` OOD — verify UI does not auto-confirm as paper/plastic without confirmation)
  - [ ] Non-waste frame (face/desk/laptop — verify non-waste warning or abstain)
- [ ] **End-to-End Persistence on Real DB:** Confirm `Simpan Hasil (+10 Pts)` writes to `waste_analyses`, adds `+10` (`+12` for premium) points, and displays in `/dashboard`.
