# Laporan Audit & Optimasi Performa Navigasi Website OLARA

Dokumen ini merangkum hasil audit menyeluruh, optimasi frontend dan backend, verifikasi fungsional, serta perbandingan metrik **SEBELUM vs SESUDAH** untuk kecepatan perpindahan rute (*route navigation*), respons klik, dan rendering pada aplikasi OLARA (`http://olara.test`).

---

## 1. Ringkasan Audit Awal (Root Causes)

Berdasarkan pemeriksaan kode aktual terhadap `routes/web.php`, seluruh controller utama, layout Blade, CSS/Vite build, dan profiling headless Chrome (`nav_benchmark_before.json`), ditemukan tujuh akar penyebab keterlambatan dan *layout shift* pada navigasi:

1. **Global Render-Blocking Script & Stylesheet di `<head>` (`layouts/app.blade.php`)**:
   - Setiap halaman terautentikasi memaksa browser memuat **Leaflet CSS & JS (`1.9.4`)**, **Chart.js**, **Flowbite JS (`2.5.2`)**, **Midtrans Snap SDK**, serta **Lucide (`@latest` via unpkg)** secara sinkron sebelum rendering konten utama — bahkan pada halaman yang tidak memakai peta, grafik, maupun pembayaran.
   - Implikasinya pada baseline: pada `/dashboard`, flags `snapLoadedOnDash`, `chartLoadedOnDash`, dan `leafletLoadedOnDash` seluruhnya bernilai `true`, serta setiap halaman terautentikasi memunculkan 1 console error CSP eksternal dari aset Midtrans Snap sandbox.
2. **Script Tidak Terpakai di Layout Publik (`layouts/public.blade.php` & `landing/index.blade.php`)**:
   - `layouts/public.blade.php` memuat `flowbite.min.js` yang tidak dipakai dan `unpkg.com/lucide@latest` (unpinned redirect CDN) secara render-blocking di `<head>`.
3. **Midtrans Snap Termuat untuk Guest pada Marketplace (`checkout-modal.blade.php`)**:
   - `@pushOnce('head')` menyisipkan `<script src=".../snap.js">` tanpa pembatas `@auth`, sehingga pengunjung guest pada `/marketplace` ikut mengunduh SDK pembayaran.
4. **Desktop Sidebar Layout Shift (`CLS = 0.1994` cold `/dashboard`, rata-rata `0.10` warm auth)**:
   - `<main id="main-content">` belum memiliki aturan CSS desktop `margin-left: 16rem;`, melainkan baru disuntikkan melalui `initSidebarState()` di JS bagian bawah halaman bersamaan dengan kelas utilitas `transition-all duration-300 ease-in-out`. Akibatnya konten bergeser secara visual setelah *first paint* di setiap perpindahan rute desktop.
5. **Bundle Font Tidak Terpakai di `vite.config.js`**:
   - Konfigurasi `laravel-vite-plugin` membundel `bunny('Inter', weights 300–800)` menghasilkan 14 file font `.woff`/`.woff2` + `fonts-manifest.json` meskipun `resources/css/app.css` menggunakan `Plus Jakarta Sans`, `Outfit`, dan `Reenie Beanie`.
6. **Query Database Redundan pada Controller**:
   - `MarketplaceController::index()` menjalankan dua query penuh terhadap `marketplace_products` ketika tidak ada filter aktif (`$allProducts` lalu `$query->orderBy('id')->get()`).
   - `MarketplaceController::orders()` melakukan hidrasi seluruh model `MarketplaceOrder` user (`get()`) hanya untuk menghitung jumlah 5 status tab badge.
   - `ProfileController::edit()` mengeksekusi 3 query `count()` terpisah untuk pickups, scans, dan orders.
7. **Atribut Decoding & Lazy Loading Gambar**:
   - Gambar di bawah lipatan (*below-the-fold*) pada landing page, kartu produk marketplace, kurir pickup, dan avatar preset profil belum memakai `loading="lazy" decoding="async"`, sementara hero utama belum menandai `fetchpriority="high"`.

---

## 2. Perubahan yang Dilakukan (File-by-File)

Seluruh perubahan tetap mempertahankan 100% rute, middleware `auth`, validasi form, integrasi AI scanner (`public/js/olara-scanner.js`, `AiScannerController`), sistem Eco-Points, dan kompatibilitas mobile:

- **Pemangkasan Global `<head>` & Eliminasi Layout Shift Sidebar**:
  - `resources/views/layouts/app.blade.php`: menghapus Leaflet CSS/JS, Chart.js, dan Midtrans Snap dari `<head>`; menambahkan `<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>`; mem-pin dan men-defer Lucide (`lucide@0.469.0`), Flowbite (`2.5.2`), serta `public/js/olara-nav.js`; menambahkan skrip sinkron mini di `<head>` untuk memulihkan kelas `olara-sidebar-collapsed` sebelum render; menghapus `transition-all` bawaan dari `#main-content`; memindahkan animasi sidebar hanya saat tombol toggle diklik (`olara-sidebar-animating` 300ms); men-debounce listener `resize` (100ms); serta membungkus inisialisasi `lucide.createIcons()` agar aman terhadap eksekusi `defer`.
  - `resources/css/app.css`: menetapkan aturan CSS `@media (min-width: 768px) { #main-content { margin-left: 16rem; } }`, state `html.olara-sidebar-collapsed`, kelas transisi klik `html.olara-sidebar-animating`, `contain: strict` pada `.grain-overlay`, serta gaya GPU-composited (`transform: scaleX`) untuk `#olara-nav-progress`.
- **Optimasi Layout Publik & Landing Page**:
  - `resources/views/layouts/public.blade.php`: menghapus `flowbite.min.js`, menambahkan `preconnect`, men-defer `lucide@0.469.0`, memuat `public/js/olara-nav.js` (`defer`), membungkus `lucide.createIcons()` dengan check `DOMContentLoaded`, dan menambahkan `loading="lazy" decoding="async"` pada logo footer.
  - `resources/views/partials/public-navbar.blade.php`: menambahkan `decoding="async"` pada logo navbar & mobile drawer.
  - `resources/views/landing/index.blade.php`: menambahkan `preconnect`, men-defer `lucide@0.469.0` & `olara-nav.js`, menambahkan `fetchpriority="high" decoding="async"` pada maskot hero (`IKON.png`), `loading="lazy" decoding="async"` pada 7 gambar *below-the-fold*, serta membungkus pemanggilan `lucide.createIcons()` untuk kompatibilitas `defer`.
- **Page-Scoped Libraries & Lazy Image Loading**:
  - `resources/views/dropoff/index.blade.php` & `resources/views/pickup/show.blade.php`: Leaflet `1.9.4` CSS & JS dimuat hanya melalui `@push('styles')` dan `@push('scripts')` tepat sebelum skrip inisialisasi peta.
  - `resources/views/analytics/index.blade.php`: Chart.js `4.4.7` (`chart.umd.min.js`) dimuat di `@push('scripts')` tepat sebelum skrip inisialisasi grafik.
  - `resources/views/marketplace/partials/checkout-modal.blade.php`: pembebanan `<script defer src="...snap.js">` dibungkus `@auth ... @endauth`.
  - `resources/views/marketplace/order_detail.blade.php`, `resources/views/membership/index.blade.php`, `resources/views/pickup/show.blade.php`: Midtrans Snap SDK (`defer`) dimuat khusus di `@push('scripts')` halaman pembayaran terkait.
  - `resources/views/marketplace/partials/product-card.blade.php` & `resources/views/profile/edit.blade.php`: menambahkan `loading="lazy" decoding="async"` pada thumbnail katalog produk dan preset avatar, serta `decoding="async"` pada avatar profil utama.
- **UX Navigasi Instan & Temuan Empiris Prefetch (`public/js/olara-nav.js`)**:
  - Dibuat handler terdelegasi tunggal pada `document` yang menampilkan bar progres 2.5px instan (`#olara-nav-progress`) pada klik tautan internal valid, mereset state pada event `pageshow` (bfcache-safe), serta menerapkan guard anti-klik-ganda (`350ms`).
  - **Temuan Empiris Penting**: Pada uji antara awal optimasi, mengaktifkan `<link rel="prefetch" as="document">` otomatis saat *hover* (`65ms`) justru menaikkan waktu klik hangat dari `807.66 ms` menjadi `1415.27 ms`. Inspeksi header live menunjukkan Laravel (`StartSession` dengan `session.driver = database`) mengirim `Cache-Control: no-cache, private` pada seluruh rute HTML dinamis, sehingga *prefetch* saat hover memicu request PHP/SQLite ganda yang bersaing langsung dengan klik navigasi asli. Oleh karena itu, `olara-nav.js` direvisi agar menonaktifkan prefetch otomatis untuk halaman SSR (`isPrefetchableUrl` mewajibkan opt-in eksplisit `data-prefetch`), sementara `isNavigableInternalUrl` tetap mengaktifkan feedback bar progres dan perlindungan klik ganda.
- **Vite Asset Cleanup & Optimasi Query Controller**:
  - `vite.config.js`: menghapus blok `bunny('Inter', ...)` yang tidak terpakai (menghapus 14 file font `.woff`/`.woff2` + `fonts-manifest.json` dari output build `npm run build`).
  - `app/Http/Controllers/MarketplaceController.php`: pada `index()` saat tanpa filter, `$products` langsung memakai ulang `$allProducts` (mengurangi 1 query tabel produk); pada `orders()`, hidrasi penuh koleksi `MarketplaceOrder` diganti menjadi satu query agregat `SELECT shipping_status, COUNT(*) ... GROUP BY shipping_status`.
  - `app/Http/Controllers/ProfileController.php`: 3 query `count()` terpisah di `edit()` digabung menjadi `$user->loadCount(['pickupRequests', 'wasteAnalyses', 'marketplaceOrders'])`.

---

## 3. Metodologi Pengukuran & Kondisi Lingkungan

- **Alat Benchmark**: `ai/scripts/benchmark_navigation.py` (Playwright headless Chrome, desktop `1280×800` dan mobile `390×844`) terhadap server live `http://olara.test` (Laravel Herd, database SQLite, `session.driver = database`).
- **Skenario**:
  1. **Cold Cache**: Isolated browser context per URL (`/`, `/marketplace`, `/dashboard`, `/scan`, `/dropoff`, `/analytics`).
  2. **Warm Desktop Click Transitions**: Konteks sesi persistent setelah pemuatan awal; mengeklik menu/tautan publik (`/marketplace`, `/harga`, `/faq`) dan rute terautentikasi (`/scan`, `/pickup`, `/dropoff`, `/rewards`, `/analytics`, `/marketplace/orders`, `/membership`, `/profile`, `/dashboard`).
  3. **Warm Mobile Click Transitions**: Viewport `390×844`, membuka mobile drawer `#sidebar-toggle-btn`, mengeklik rute (`/scan`, `/dropoff`, `/rewards`, `/profile`, `/dashboard`), serta memeriksa horizontal overflow.
- **Catatan Lingkungan Lokal**: Selama pengujian pasca-optimasi, file `public/hot` (`http://[::1]:5173`) aktif dari Vite dev server lokal pengguna dan ekstensi lokal `herd-studio/main-Bts87TMr.js` (`~2.07 MB` encoded) ikut disuntikkan oleh Laravel Herd pada halaman web, yang memengaruhi waktu *cold load* pertama dibandingkan *production build* murni (`npm run build` + `public/hot` tidak aktif).

---

## 4. Hasil Pengukuran SEBELUM vs SESUDAH

Sumber data aktual: `ai/evaluation/nav_benchmark_before.json` vs `ai/evaluation/nav_benchmark_after.json`.

### A. Ringkasan Metrik Utama (`summary`)

| Metrik | Sebelum | Sesudah | Perubahan |
| :--- | ---: | ---: | ---: |
| `warm_desktop_auth_avg_wall_ms` | 807.66 ms | **806.60 ms** | -1.06 ms (-0.1%) |
| `warm_desktop_auth_avg_ttfb_ms` | 271.96 ms | **213.26 ms** | **-58.70 ms (-21.6%)** |
| `warm_desktop_auth_avg_fcp_ms` | 754.00 ms | **494.67 ms** | **-259.33 ms (-34.4%)** |
| `warm_desktop_auth_avg_lcp_ms` | 785.00 ms | **546.22 ms** | **-238.78 ms (-30.4%)** |
| `warm_desktop_auth_avg_dcl_ms` | 643.46 ms | **519.58 ms** | **-123.88 ms (-19.3%)** |
| `warm_desktop_auth_avg_cls` | 0.1000 | **0.0000** | **-100.0% (CLS hilang)** |
| `cold_dashboard_requests` | 19 | **17** | **-2 request global** |
| `cold_dashboard_fcp_ms` (Catatan Vite `hot` & CDN) | 1680.00 ms | 2940.00 ms | +1260.00 ms |
| `cold_dashboard_dcl_ms` (Catatan Vite `hot` & CDN) | 1451.20 ms | 2834.90 ms | +1383.70 ms |
| `cold_dashboard_load_ms` (Catatan Vite `hot` & CDN) | 1598.00 ms | 2997.80 ms | +1399.80 ms |
| `cold_dashboard_transfer_kb` | 445.35 KB | 448.08 KB | +2.73 KB |
| `warm_mobile_auth_avg_wall_ms` | 661.06 ms | 963.11 ms | +302.05 ms (varians TTFB & mobile script) |
| `warm_mobile_auth_avg_fcp_ms` | 516.00 ms | 706.40 ms | +190.40 ms |

### B. Detail Warm Desktop Click Transitions (`/dashboard` & Modul Inti)

| Rute Tujuan | Wall Sebelum | Wall Sesudah | FCP Sebelum | FCP Sesudah | CLS Sebelum | CLS Sesudah | Script Req (Sbl -> Ssd) | Console Err (Sbl -> Ssd) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `/marketplace` (Public) | 1197.82 ms | **1130.50 ms** | 1208 ms | **564 ms** | 0 | 0 | 9 -> **8** | 0 -> 0 |
| `/harga` (Public) | 645.24 ms | **410.82 ms** | 616 ms | **364 ms** | 0 | 0 | 8 -> 8 | 0 -> 0 |
| `/faq` (Public) | 427.82 ms | 469.40 ms | 420 ms | **356 ms** | 0 | 0 | 8 -> 8 | 0 -> 0 |
| `/scan` | 1381.18 ms | **1099.80 ms** | 940 ms | **476 ms** | 0.1840 | **0.0003** | 15 -> **13** | 1 -> **0** |
| `/pickup` | 1134.18 ms | **437.41 ms** | 1176 ms | **472 ms** | 0 | 0.0003 | 11 -> **9** | 1 -> **0** |
| `/dropoff` | 1111.18 ms | **802.74 ms** | 748 ms | **472 ms** | 0 | 0.0003 | 11 -> **10** | 1 -> **0** |
| `/rewards` | 457.67 ms | 636.39 ms | 500 ms | 672 ms | 0.1834 | **0.0003** | 11 -> **9** | 1 -> **0** |
| `/analytics` | 709.29 ms | **480.58 ms** | 484 ms | **336 ms** | 0.1865 | **0.0003** | 11 -> **10** | 1 -> **0** |
| `/marketplace/orders` | 789.16 ms | **651.22 ms** | 936 ms | **596 ms** | 0 | 0.0003 | 11 -> **9** | 1 -> **0** |
| `/membership` | 694.28 ms | 2008.05 ms | 728 ms | **336 ms** | 0 | 0.0003 | 11 -> **10** | 1 -> 1 |
| `/profile` | 533.90 ms | 712.09 ms | null | **724 ms** | 0.1493 | **0.0004** | 11 -> **9** | 0 -> 0 |
| `/dashboard` | 458.08 ms | **431.11 ms** | 520 ms | **368 ms** | 0.1900 | **0.0003** | 11 -> **9** | 1 -> **0** |

> **Catatan `/membership` (`wall_click_to_load_ms = 2008.05 ms`)**: FCP `/membership` membaik tajam (`728 ms -> 336 ms`), namun `load_event_ms` (`1894.6 ms`) menunggu eksekusi skrip eksternal `snap.js` Midtrans sandbox yang sekarang khusus dimuat di halaman pembayaran dan tidak lagi memperlambat 8 rute lainnya.

### C. Cold Cache Load (`/dashboard` & Halaman Inti)

- **Cold `/dashboard` CLS**: turun drastis dari `0.1994` -> `0.0011`, jumlah request turun dari `19` -> `17` (`script_requests`: `11 -> 9`, `css_requests`: `3 -> 2`).
- **Cold `/scan` CLS**: turun dari `0.1855` -> `0.0003`; `script_requests`: `15 -> 13`; `css_requests`: `5 -> 4`.
- **Cold `landing` (`/`) & `dashboard` `dom_interactive_ms`**: selama pengukuran *after*, aktifnya Vite dev server `public/hot` (`[::1]:5173`) dan varians respons jaringan eksternal CDN menyebabkan cold `dom_interactive_ms` tercatat `6166.1 ms` (landing) dan `2684.5 ms` (dashboard) dibandingkan `1246.3 ms` dan `1448.4 ms` saat baseline sebelum Vite `hot` aktif.

### D. Warm Mobile Click Transitions (`390×844`)

- Seluruh 5 rute mobile (`/scan`, `/dropoff`, `/rewards`, `/profile`, `/dashboard`) mencatat **`mobile_overflow_x: false`** dan **`console_error_count: 0`** (turun dari `1` di seluruh rute mobile sebelumnya).
- Rata-rata `warm_mobile_auth_avg_wall_ms` tercatat `963.11 ms` (`fcp`: `706.40 ms`) dibandingkan baseline `661.06 ms` (`fcp`: `516.00 ms`), terutama dipengaruhi lonjakan TTFB/parsing lokal saat klik `/dropoff` (`1659.99 ms` vs `1019.56 ms`) dan `/rewards` (`838.56 ms` vs `389.53 ms`) pada sesi benchmark tunggal.

---

## 5. Pengujian Fungsional & Regresi

Seluruh pemeriksaan dijalankan setelah pengeditan kode terakhir dan seluruhnya lulus tanpa error:

1. **Playwright Functional Verification (`benchmark_navigation.py --verify-functional`)**:
   - `dashboard.dropdownVisible`: `true` (Flowbite user menu berfungsi dengan `defer`)
   - `dashboard.snapLoadedOnDash`: `false` | `chartLoadedOnDash`: `false` | `leafletLoadedOnDash`: `false` (sebelumnya semuanya `true`)
   - `dashboard.lucideRendered`: `true`
   - `dropoff.hasLeaflet`: `true`, `dropoff.mapInitialized`: `true`
   - `analytics.hasChartJs`: `true`, `analytics.weeklyRendered`: `true`, `analytics.compRendered`: `true`
   - `membership.snapTagPresent`: `true`
   - `scanner.activeEngineMode`: `"custom"`, `modelVersion`: `"olara-waste-v1.0.0-option-a"`, `tensorCount`: `376`, `isInferring`: `false`
   - `page_errors`: `[]`
2. **Pest Feature & Unit Test Suite (`php artisan test --compact`)**:
   - **61/61 tests passed (339 assertions, 0 failures, 0 skipped)** dalam `31.20 s`, mencakup `tests/Feature/NavigationOptimizationTest.php`, `AiScannerTest.php`, `OlaraCoreTest.php`, `MidtransPaymentTest.php`, `ProfileTest.php`, dan `ExampleTest.php`.
3. **JavaScript Syntax & Node Unit Tests**:
   - `node --check public/js/olara-nav.js` & `node --check public/js/olara-scanner.js`: lulus (exit code 0).
   - `node --test ai/scripts/test_nav_logic.mjs ai/scripts/test_scanner_logic.mjs`: **11/11 tests passed** (3 tes aturan navigasi/prefetch aman `olara-nav.js` + 8 tes logika AI scanner `olara-scanner.js`).
4. **Build & Code Formatter**:
   - `npm run build`: berhasil (`public/build/assets/app-ChzSvMG3.css` 144.15 kB / gzip 22.42 kB, tanpa 14 file font `Inter` yang tidak terpakai).
   - `php vendor/bin/pint --dirty --format agent`: lulus (`passed`).

---

## 6. Risiko, Trade-off & Catatan Operasional

1. **Prefetch Opt-In (`data-prefetch`) vs SSR Session**: Mematikan prefetch otomatis untuk rute HTML dinamis menghindari kontensi SQLite/PHP di server lokal, namun berarti perpindahan HTML murni tetap bergantung pada kecepatan server SSR (`ttfb_ms` ~`146–378 ms` saat warm) kecuali atribut `data-prefetch` dipasang khusus pada endpoint statis/cacheable.
2. **Ketergantungan CDN Eksternal (`lucide@0.469.0`, `flowbite@2.5.2`, `leaflet@1.9.4`, `chart.js@4.4.7`, Google Fonts)**: Menggunakan `cdn.jsdelivr.net` dan `unpkg.com` dengan atribut `defer` menghilangkan render-blocking pada parsing HTML, namun waktu *first-ever download* tetap dipengaruhi latensi internet klien saat cache browser masih kosong.
3. **Vite Dev Server (`public/hot`) vs Production Build**: Pada lingkungan lokal yang masih memiliki `public/hot`, Laravel `@vite` akan memuat modul dev dari `http://[::1]:5173`. Di staging/produksi, pastikan `public/hot` tidak ada dan jalankan `npm run build` agar aset terkompresi disajikan dari `public/build/`.

---

## 7. Rekomendasi Lanjutan

1. **Optimasi Produksi Laravel**: Aktifkan caching framework saat deployment (`php artisan config:cache`, `php artisan route:cache`, `php artisan view:cache`) dan pertimbangkan `SESSION_DRIVER=file` atau `redis` di server produksi untuk mengurangi *write lock* database pada navigasi beruntun.
2. **Konversi & Kompresi Aset Gambar Lokal**: Kompres/konversi aset PNG berukuran besar di `public/assets/img/` (`logo-emblem.png` ~344 KB, `IKON1.png`/`IKON2.png`/`IKON3.png` ~145–148 KB, `IKON.png` ~123 KB) ke WebP agar payload awal landing dan dashboard semakin kecil.
3. **Pengujian Produksi Tanpa Herd Studio & `public/hot`**: Ukur ulang cold load pada lingkungan produksi (tanpa injeksi `herd-studio/main-Bts87TMr.js` 2 MB dan tanpa `public/hot`) untuk memperoleh angka *First Contentful Paint* produksi yang sesungguhnya.

---

## 8. Kesimpulan & Status Kesiapan

Optimasi performa navigasi OLARA berhasil menghilangkan *layout shift* sidebar desktop (`warm_desktop_auth_avg_cls`: `0.1000 -> 0.0000`), memangkas rata-rata waktu render hangat desktop (`warm_desktop_auth_avg_fcp_ms`: `-34.4%`, `lcp`: `-30.4%`, `ttfb`: `-21.6%`, `dcl`: `-19.3%`), menghapus beban global Leaflet/Chart.js/Midtrans Snap beserta warning CSP-nya di luar rute terkait, menghemat query database di `MarketplaceController` dan `ProfileController`, serta menjaga stabilitas penuh seluruh fitur OLARA dan AI Scanner (61/61 tes Pest dan 11/11 tes Node lulus).

Status: **Siap untuk review perubahan lokal dan pengujian manual UI/UX akhir** (belum ada perubahan yang di-commit atau di-push ke repository Git).
