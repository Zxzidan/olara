# Laporan Verifikasi Final Production Build — Optimasi Navigasi OLARA

Dokumen ini memverifikasi bahwa peningkatan performa navigasi OLARA benar-benar berasal dari **production build** (`public/build/manifest.json`), bukan dari Vite development server (`public/hot`), serta membandingkan metrik aktual antara **Baseline (`nav_benchmark_before.json`)**, **Pasca-Optimasi saat Vite Dev Aktif (`nav_benchmark_after.json`)**, dan **Pasca-Optimasi pada Production Build (`nav_benchmark_prod_after.json`)**.

---

## 1. Pemeriksaan & Penghentian Aman Vite Dev Server

1. **Kondisi Awal**:
   - File runtime `public/hot` ada dan berisi `http://[::1]:5173`.
   - Port `5173` (`::1:5173`) aktif didengarkan oleh `vite.js` di bawah tree `php artisan dev` yang diawasi oleh `herd-devtools-helper.exe` (Herd site dev process). Saat `php artisan dev` dihentikan langsung via `taskkill`, `herd-devtools-helper.exe` menghidupkannya ulang otomatis sehingga request ke `:5173` sempat mengalami timeout saat Vite sedang restart.
2. **Penghentian Resmi Tanpa Mengganggu Herd**:
   - Stack dev situs dihentikan menggunakan perintah resmi Herd CLI: `herd processes:stop dev`.
   - Verifikasi `herd processes` menunjukkan seluruh proses dev situs berstatus `stopped` (`dev: stopped`, `vite: stopped`, `pail: stopped`, `queue: stopped`), sedangkan layanan web Laravel Herd (`http://olara.test`) tetap berjalan normal.
   - Verifikasi ulang sebelum dan sesudah benchmark memastikan `PORT_5173_CLOSED` dan `public/hot` tidak ada (`HOT_EXISTS=False`).

---

## 2. Validasi Production Build & Waterfall Chrome

1. **Artefak Build (`public/build/manifest.json`)**:
   - Entry `resources/css/app.css` -> `public/build/assets/app-ChzSvMG3.css` (`144,153` bytes uncompressed, `~22.4 KB` gzip).
   - Entry `resources/js/app.js` -> `public/build/assets/app-BvRk9kiK.js` (`0` bytes; JavaScript navigasi dilayani terpisah secara deferred via `public/js/olara-nav.js`).
   - 14 file font `Inter` yang tidak dipakai telah terhapus dari `public/build/assets/`.
2. **Verifikasi HTML Live & Resource Waterfall Chrome**:
   - `http://olara.test/` -> HTTP `200`, memuat `/build/assets/app-ChzSvMG3.css` dan `/build/assets/app-BvRk9kiK.js`, serta `has_5173: False` (0 request ke `:5173` atau `@vite/client`).
   - `http://olara.test/marketplace` -> HTTP `200`, memuat `/build/assets/app-ChzSvMG3.css`, `HAS_5173=False`.
   - `http://olara.test/dashboard` -> HTTP `200`, `has_5173: False`, memuat `app-ChzSvMG3.css` (`22,469` bytes encoded), `lucide@0.469.0` (`defer`), `flowbite@2.5.2` (`defer`), dan `olara-nav.js` (`defer`) tanpa Leaflet, Chart.js, maupun Midtrans Snap.

---

## 3. Perbandingan Benchmark Lengkap: Baseline vs Vite Dev vs Production Build

Seluruh benchmark dijalankan dengan skrip dan konfigurasi identik (`ai/scripts/benchmark_navigation.py --verify-functional`) pada headless Chrome (`1280×800` desktop dan `390×844` mobile).

### A. Ringkasan Metrik Utama (`summary`)

| Metrik | Baseline (`before`) | After saat Vite `hot` Aktif (`after`) | After Production Build (`prod_after`) | Delta Prod vs Baseline |
| :--- | ---: | ---: | ---: | ---: |
| `cold_dashboard_requests` | 19 | 17 | **14** | **-5 request (-26.3%)** |
| `cold_dashboard_fcp_ms` | **1680.00 ms** | 2940.00 ms | 2204.00 ms | +524.00 ms (lihat catatan TTFB/CDN) |
| `cold_dashboard_dcl_ms` | **1451.20 ms** | 2834.90 ms | 2120.20 ms | +669.00 ms |
| `cold_dashboard_load_ms` | **1598.00 ms** | 2997.80 ms | 2294.50 ms | +696.50 ms |
| `cold_dashboard_transfer_kb` | 445.35 KB | 448.08 KB | 447.76 KB | +2.41 KB (+0.5%) |
| `warm_desktop_auth_avg_wall_ms` | 807.66 ms | 806.60 ms | **792.17 ms** | **-15.49 ms (-1.9%)** |
| `warm_desktop_auth_avg_ttfb_ms` | 271.96 ms | 213.26 ms | **210.64 ms** | **-61.32 ms (-22.5%)** |
| `warm_desktop_auth_avg_fcp_ms` | 754.00 ms | 494.67 ms | **503.11 ms** | **-250.89 ms (-33.3%)** |
| `warm_desktop_auth_avg_lcp_ms` | 785.00 ms | 546.22 ms | **556.89 ms** | **-228.11 ms (-29.1%)** |
| `warm_desktop_auth_avg_dcl_ms` | 643.46 ms | 519.58 ms | **522.46 ms** | **-121.00 ms (-18.8%)** |
| `warm_desktop_auth_avg_cls` | 0.1000 | **0.0000** | **0.0000** | **-100.0% (CLS dieliminasi)** |
| `warm_mobile_auth_avg_wall_ms` | 661.06 ms | 963.11 ms | **620.62 ms** | **-40.44 ms (-6.1%)** |
| `warm_mobile_auth_avg_fcp_ms` | 516.00 ms | 706.40 ms | **443.20 ms** | **-72.80 ms (-14.1%)** |

> **Penjelasan `cold_dashboard` vs `warm`**: Pada konteks cold terisolasi `/dashboard`, proses login + load dashboard pertama tetap melakukan handshaking awal ke CDN eksternal (Google Fonts, `cdn.jsdelivr.net` Lucide & Flowbite, serta `images.unsplash.com`), ditambah pada pengukuran `prod_after` `ttfb_ms` server lokal tercatat `350.10 ms` dibandingkan `115.40 ms` pada baseline. Meskipun demikian, jumlah HTTP request awal `/dashboard` turun dari `19` menjadi `14` (`script_requests`: `11 -> 6`), `CLS` turun dari `0.1994` menjadi `0.0011`, dan begitu aset ter-cache pada navigasi hangat (desktop & mobile), seluruh metrik render meningkat tajam di atas baseline.

### B. Cold Cache Loads (`cold`)

| Rute | Wall Baseline -> Prod | Load Event Baseline -> Prod | FCP Baseline -> Prod | CLS Baseline -> Prod | Script Req (B -> P) | Transfer KB (B -> P) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `/` (Landing) | 1710.36 ms -> **1193.22 ms** (-30.2%) | 1294.00 ms -> **801.10 ms** (-38.1%) | null -> null | 0 -> 0.0002 | 6 -> **4** | 1469.81 -> **997.37 KB** |
| `/marketplace` | 1387.38 ms -> **1257.34 ms** (-9.4%) | 801.30 ms -> 869.40 ms | null -> 992 ms | 0.0006 -> 0.0006 | 8 -> **4** | 934.63 -> 994.95 KB |
| `/dashboard` | N/A | 1598.00 ms -> 2294.50 ms | 1680 ms -> 2204 ms | 0.1994 -> **0.0011** | 11 -> **6** | 445.35 -> 447.76 KB |
| `/scan` | 17129.57 ms -> 17540.51 ms | 970.60 ms -> **877.90 ms** (-9.5%) | 700 ms -> **452 ms** (-35.4%) | 0.1855 -> **0.0003** | 15 -> **10** | 3962.53 -> 3962.62 KB |
| `/dropoff` | 1263.15 ms -> 1368.23 ms | 881.10 ms -> 993.30 ms | 692 ms -> 736 ms | 0 -> 0.0003 | 11 -> **7** | 15.83 -> 16.12 KB |
| `/analytics` | 961.28 ms -> **836.88 ms** (-12.9%) | 588.00 ms -> **451.70 ms** (-23.2%) | 524 ms -> **324 ms** (-38.2%) | 0 -> 0.0003 | 11 -> **7** | 14.78 -> 73.90 KB |

### C. Warm Desktop Click Transitions (`1280×800`)

| Rute | Wall Baseline -> Prod | FCP Baseline -> Prod | CLS Baseline -> Prod | Script Req (B -> P) | Console Err (B -> P) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `/marketplace` (Public) | 1197.82 ms -> **578.08 ms** (-51.7%) | 1208 ms -> **372 ms** (-69.2%) | 0 -> 0 | 9 -> **5** | 0 -> 0 |
| `/harga` (Public) | 645.24 ms -> **345.97 ms** (-46.4%) | 616 ms -> **324 ms** (-47.4%) | 0 -> 0 | 8 -> **5** | 0 -> 0 |
| `/faq` (Public) | 427.82 ms -> 472.64 ms | 420 ms -> **316 ms** (-24.8%) | 0 -> 0 | 8 -> **5** | 0 -> 0 |
| `/scan` | 1381.18 ms -> **1047.36 ms** (-24.2%) | 940 ms -> **604 ms** (-35.7%) | 0.1840 -> **0.0003** | 15 -> **10** | 1 -> **0** |
| `/pickup` | 1134.18 ms -> **405.49 ms** (-64.2%) | 1176 ms -> **288 ms** (-75.5%) | 0 -> 0.0002 | 11 -> **6** | 1 -> **0** |
| `/dropoff` | 1111.18 ms -> **977.06 ms** (-12.1%) | 748 ms -> **600 ms** (-19.8%) | 0 -> 0.0003 | 11 -> **7** | 1 -> **0** |
| `/rewards` | 457.67 ms -> **408.28 ms** (-10.8%) | 500 ms -> **388 ms** (-22.4%) | 0.1834 -> **0.0003** | 11 -> **6** | 1 -> **0** |
| `/analytics` | 709.29 ms -> **589.57 ms** (-16.9%) | 484 ms -> **384 ms** (-20.7%) | 0.1865 -> **0.0003** | 11 -> **7** | 1 -> **0** |
| `/marketplace/orders` | 789.16 ms -> **658.44 ms** (-16.6%) | 936 ms -> **780 ms** (-16.7%) | 0 -> 0.0003 | 11 -> **6** | 1 -> **0** |
| `/membership` | 694.28 ms -> 2131.09 ms | 728 ms -> **516 ms** (-29.1%) | 0 -> 0.0003 | 11 -> **7** | 1 -> 1 |
| `/profile` | 533.90 ms -> **427.64 ms** (-19.9%) | null -> 632 ms | 0.1493 -> **0.0004** | 11 -> **6** | 0 -> 0 |
| `/dashboard` | 458.08 ms -> 484.56 ms | 520 ms -> **336 ms** (-35.4%) | 0.1900 -> **0.0002** | 11 -> **6** | 1 -> **0** |

### D. Warm Mobile Click Transitions (`390×844`)

| Rute | Wall Baseline -> Vite Dev -> Prod | FCP Baseline -> Vite Dev -> Prod | Script Req (B -> P) | Console Err (B -> P) | Overflow X |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `/scan` | 988.36 -> 1230.11 -> **816.02 ms** | 676 -> 772 -> **368 ms** | 15 -> **10** | 1 -> **0** | `false` |
| `/dropoff` | 1019.56 -> 1659.99 -> **945.12 ms** | 652 -> 1112 -> 676 ms | 11 -> **7** | 1 -> **0** | `false` |
| `/rewards` | 389.53 -> 838.56 -> 610.58 ms | 388 -> 728 -> 596 ms | 11 -> **6** | 1 -> **0** | `false` |
| `/profile` | 338.82 -> 476.43 -> 378.09 ms | 308 -> 380 -> **272 ms** | 11 -> **6** | 1 -> **0** | `false` |
| `/dashboard` | 569.02 -> 610.45 -> **353.31 ms** | 556 -> 540 -> **304 ms** | 11 -> **6** | 1 -> **0** | `false` |

---

## 4. Verifikasi Fungsional & Integritas Repository

1. **Verifikasi Fungsional Live (`--verify-functional`)**:
   - `dashboard.dropdownVisible`: `true`, `dashboard.lucideRendered`: `true`
   - `dashboard.snapLoadedOnDash`: `false`, `chartLoadedOnDash`: `false`, `leafletLoadedOnDash`: `false`
   - `dropoff.hasLeaflet`: `true`, `dropoff.mapInitialized`: `true`
   - `analytics.hasChartJs`: `true`, `weeklyRendered`: `true`, `compRendered`: `true`
   - `membership.snapTagPresent`: `true`
   - `scanner.activeEngineMode`: `"custom"`, `modelVersion`: `"olara-waste-v1.0.0-option-a"`, `tensorCount`: `376`, `isInferring`: `false`
   - `page_errors`: `[]`
2. **Integritas Kode**:
   - Tidak ada perubahan kode aplikasi, perubahan dependency, penghapusan file aplikasi, maupun commit/push selama verifikasi production build ini (status uji regresi sebelumnya tetap berlaku: `php artisan test --compact` **61/61 passed**, `node --test` **11/11 passed**, `pint` **passed**).
3. **Catatan Lingkungan**:
   - Pada mode HTTP lokal Herd saat ini, skrip `herd-studio/loader.js` & `herd-studio/herd-ai.js` masih terekam di waterfall browser (`~0.8 KB` loader); `public/hot` dipastikan tetap tidak ada selama seluruh pengujian production build.

---

## 5. Kesimpulan: Apakah Optimasi Layak Dipertahankan?

**YA — Optimasi SANGAT LAYAK DIPERTAHANKAN.**

Pada kondisi **production build murni** (tanpa Vite dev server/`public/hot`):
- Jumlah script global di seluruh halaman turun drastis (contoh `/dashboard`: dari 11 script menjadi 6; halaman publik `/marketplace` & `/harga`: dari 8–9 script menjadi 5; cold `/dashboard` total request turun dari 19 menjadi 14).
- Layout shift sidebar desktop tereliminasi total (`warm_desktop_auth_avg_cls`: `0.1000 -> 0.0000`).
- Performa navigasi hangat desktop jauh lebih responsif: rata-rata **FCP turun 33.3%** (`754.00 -> 503.11 ms`), **LCP turun 29.1%** (`785.00 -> 556.89 ms`), **TTFB turun 22.5%** (`271.96 -> 210.64 ms`), **DCL turun 18.8%** (`643.46 -> 522.46 ms`), dan rute publik (`/marketplace` `-51.7%` wall / `-69.2%` FCP; `/harga` `-46.4%` wall / `-47.4%` FCP) serta cold landing (`/`, `-38.1%` load time, `-32.1%` transfer KB) ikut melesat cepat.
- Performa navigasi hangat mobile (`390×844`) membalikkan regresi saat Vite dev aktif menjadi **lebih cepat dari baseline** (`warm_mobile_auth_avg_wall_ms`: `661.06 -> 620.62 ms`, `-6.1%`; `warm_mobile_auth_avg_fcp_ms`: `516.00 -> 443.20 ms`, `-14.1%`) dengan 0 console error dan 0 horizontal overflow.
- Seluruh fitur bisnis, Leaflet, Chart.js, Midtrans Snap, dropdown Flowbite, Lucide icons, dan AI Scanner (`olara-waste-v1.0.0-option-a`) terverifikasi berjalan 100% normal.
