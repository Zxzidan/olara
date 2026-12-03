# Konteks Proyek: OLARA (*Olah Kembali, Jaga Bumi*)

> Dokumen ini merangkum seluruh konteks teknis, arsitektur, skema data, rute, logika bisnis, antarmuka, pengujian, dan konfigurasi deployment dari proyek **OLARA** berdasarkan kondisi aktual *codebase* saat ini.

---

## 1. Gambaran Umum Proyek

**OLARA** (*Olah Kembali, Jaga Bumi* / *Sirkular Bumi*) adalah aplikasi web ekosistem pengelolaan sampah sirkular berbasis **Laravel 13** yang menghubungkan masyarakat, mitra bank sampah/TPS3R, dan pembeli bahan baku daur ulang industri (B2B).

### Kapabilitas Utama
1. **AI Smart Waste Scanner (`/scan`)**: Deteksi material sampah langsung di browser menggunakan **TensorFlow.js** (`MobileNet v2` + `COCO-SSD`) yang dipetakan ke 54 jenis material resmi beserta estimasi harga/kg, tingkat kontaminasi, dan rekomendasi pemilahan.
2. **Armada Penjemputan On-Demand (`/pickup`)**: Pemesanan penjemputan sampah terjadwal dengan kalkulasi biaya transparan (biaya dasar, *volume surcharge*, jarak, biaya layanan), kuota gratis member Premium, integrasi pembayaran Midtrans Snap, serta pelacakan kurir.
3. **Peta & Direktori Drop-off (`/dropoff`)**: Peta interaktif berbasis **Leaflet** berisi lokasi bank sampah dan TPS3R mitra dengan filter pencarian, status buka, serta label *Mitra Khusus* (+25 Eco-Points ekstra).
4. **Dompet Eco-Points & Rewards (`/rewards`)**: Sistem insentif poin terintegrasi dengan pencatatan mutasi saldo, 5 tingkatan *Recycler Level*, serta penukaran ke saldo e-wallet, voucher, dan donasi bibit mangrove.
5. **Analitik Dampak Karbon (`/analytics`)**: Visualisasi metrik lingkungan (*kg sampah terpilah*, *kg CO₂e avoided*, *trees saved*, *kWh*, *liter air*) dengan **Chart.js** dan rekomendasi berbasis data.
6. **Marketplace B2B Bahan Baku Daur Ulang (`/marketplace`)**: Katalog publik bahan baku olahan (PET Flakes, De-inked Pulp, Ingot Aluminium, Kardus OCC, HDPE Regrind, Kain Perca), halaman detail produk, checkout dengan PPN 10% + ongkir JTR, Midtrans Snap, pelacakan pengiriman, dan konfirmasi penerimaan barang.
7. **Membership Tiers (`/membership` & `/harga`)**: Paket **Lite** (gratis) dan **Premium** (Rp 39.000/bulan atau Rp 390.000/tahun) dengan benefit penjemputan bebas biaya dasar & layanan, scan AI tanpa batas, serta *multiplier* poin `1.2x`.
8. **Akun & Autentikasi (`/login`, `/register`, `/demo-login`, `/profile`)**: Registrasi dengan bonus poin awal, *Quick Demo Login* 1-klik (`zidan@olara.id`), serta manajemen profil, avatar, dan kata sandi.

---

## 2. Tech Stack & Dependensi

### Backend & Runtime (`composer.json`, `compose.yaml`)
- **Bahasa**: PHP `^8.3` (konfigurasi Docker memakai `serversideup/php:8.4-fpm-nginx`)
- **Framework**: Laravel Framework `^13.17`
- **Package Tambahan**: `laravel/tinker` `^3.0`
- **Dev & Quality Tools**:
  - `pestphp/pest` `^5.2` + `pestphp/pest-plugin-laravel` `^5.0`
  - `laravel/pint` `^1.27`
  - `laravel/boost` `^2.2`
  - `laravel/pail` `^1.2.5`, `laravel/pao` `^1.0.6`
  - `fakerphp/faker` `^1.23`, `mockery/mockery` `^1.6`, `nunomaduro/collision` `^8.6`

### Frontend & Asset Pipeline (`package.json`, `vite.config.js`, `resources/`)
- **Templating**: Laravel Blade (`resources/views/`)
- **CSS**: Tailwind CSS `^4.0.0` via `@tailwindcss/vite`
- **Bundler**: Vite `^8.0.0` + `laravel-vite-plugin` `^3.1`
- **Font**:
  - `Inter` (weights 300–800) melalui Bunny Fonts di `vite.config.js`
  - `Plus Jakarta Sans`, `Outfit`, dan `Reenie Beanie` melalui Google Fonts di layout Blade
- **Library CDN di Blade**:
  - **AI Client-Side**: `@tensorflow/tfjs@4.22.0`, `@tensorflow-models/mobilenet@2.1.1`, `@tensorflow-models/coco-ssd@2.2.3` (`resources/views/scanner/index.blade.php`)
  - **Peta**: Leaflet `1.9.4` (`layouts/app.blade.php`, `dropoff/index.blade.php`)
  - **Grafik**: Chart.js (`layouts/app.blade.php`, `analytics/index.blade.php`)
  - **UI & Ikon**: Lucide Icons, Flowbite `2.5.2`
  - **Pembayaran**: Midtrans Snap JS (`config('midtrans.snap_js')`)

### Database & Infrastruktur (`config/database.php`, `vercel.json`, `compose.yaml`)
- **Database**: Default `sqlite` (`database/database.sqlite`); mendukung `pgsql` (PostgreSQL 17 pada `compose.yaml`), `mysql`, `mariadb`, `sqlsrv`. Pengujian otomatis memakai `sqlite` `:memory:` (`phpunit.xml`).
- **Deployment Target**:
  - **Vercel Serverless PHP**: `vercel.json` + `api/index.php` (`vercel-php@0.8.0`).
  - **Docker Compose**: `compose.yaml` (`olara-app` di port `8080`, `olara-db` PostgreSQL 17 di port `5433`).
  - **Laravel Herd**: Didukung untuk pengembangan lokal (`http://olara.test`).

---

## 3. Struktur Direktori Utama

```text
olara/
├── api/
│   └── index.php                         # Entrypoint serverless Vercel (setup /tmp/storage)
├── app/
│   ├── Http/
│   │   ├── Controllers/
│   │   │   ├── AiScannerController.php   # Daftar 54 material sampah & simpan hasil scan
│   │   │   ├── AnalyticsController.php   # Agregasi dampak CO₂, energi, air, pohon
│   │   │   ├── AuthController.php        # Login, register, logout, demoLogin
│   │   │   ├── Controller.php            # Base controller
│   │   │   ├── DropoffController.php     # Pencarian & filter mitra drop-off
│   │   │   ├── HomeController.php        # Dashboard utama, kalkulasi tier & aktivitas
│   │   │   ├── LandingController.php     # Landing page, halaman /harga, dan /faq
│   │   │   ├── MarketplaceController.php # Katalog, detail, checkout, Snap, & tracking order
│   │   │   ├── MembershipController.php  # Upgrade Lite/Premium & konfirmasi pembayaran
│   │   │   ├── MidtransWebhookController.php # Listener webhook SHA-512 (ORD-, MEM-, PKP-)
│   │   │   ├── PickupController.php      # Pemesanan pickup, kalkulasi tarif/poin, Snap
│   │   │   ├── ProfileController.php     # Edit profil, upload/preset avatar, ubah sandi
│   │   │   └── RewardController.php      # Katalog reward & penukaran Eco-Points
│   │   └── Middleware/
│   │       └── AutoLoginMiddleware.php   # Middleware pass-through (tidak auto-login aktif)
│   ├── Models/
│   │   ├── DropoffPartner.php
│   │   ├── EcoPointTransaction.php
│   │   ├── MarketplaceOrder.php
│   │   ├── MarketplaceProduct.php
│   │   ├── MembershipOrder.php
│   │   ├── PickupRequest.php
│   │   ├── Reward.php
│   │   ├── RewardRedemption.php
│   │   ├── User.php                      # Mengandung addPoints(), deductPoints(), updateRecyclerLevel()
│   │   └── WasteAnalysis.php
│   ├── Providers/
│   │   └── AppServiceProvider.php        # Auto-migrate di env production (flag migrated_20260920)
│   └── Services/
│       └── MidtransService.php           # createSnapToken(), getTransactionStatus(), verifySignature()
├── bootstrap/
│   └── app.php                           # TrustProxies(*), CSRF exception Midtrans, custom error view
├── config/
│   ├── database.php
│   └── midtrans.php                      # Kredensial & endpoint Sandbox/Production Midtrans
├── database/
│   ├── factories/UserFactory.php
│   ├── migrations/                       # 13 file migrasi skema OLARA
│   └── seeders/
│       ├── DatabaseSeeder.php
│       └── OlaraDatabaseSeeder.php       # Akun demo zidan@olara.id & data awal lengkap
├── public/assets/img/                    # Logo emblem, ikon, dan foto produk marketplace
├── resources/
│   ├── css/app.css                       # Tailwind v4 @theme palette, token komponen, animasi, drawer CSS
│   ├── js/app.js
│   └── views/
│       ├── layouts/{app,public}.blade.php
│       ├── partials/public-navbar.blade.php
│       ├── auth/{login,register}.blade.php
│       ├── landing/{index,pricing,faq}.blade.php
│       ├── home/index.blade.php
│       ├── scanner/index.blade.php
│       ├── pickup/{index,show}.blade.php
│       ├── dropoff/index.blade.php
│       ├── rewards/index.blade.php
│       ├── analytics/index.blade.php
│       ├── marketplace/{index,show,orders,order_detail}.blade.php
│       ├── marketplace/partials/{checkout-modal,product-card}.blade.php
│       ├── membership/index.blade.php
│       └── profile/edit.blade.php
├── routes/web.php                        # Seluruh definisi rute web & webhook
├── tests/
│   ├── Pest.php                          # RefreshDatabase aktif untuk Feature tests
│   └── Feature/{OlaraCoreTest,MidtransPaymentTest,ProfileTest,ExampleTest}.php
├── compose.yaml
├── OLARA_PRD.md                          # Product Requirements Document & Design System
├── phpunit.xml
├── README.md
├── tailwind.config.js
├── vercel.json
└── vite.config.js
```

---

## 4. Skema Database & Relasi Model

### Daftar Tabel & Kolom Inti (13 Migrasi)

| Tabel | Kolom Utama | Relasi / Keterangan |
| :--- | :--- | :--- |
| `users` | `name`, `first_name`, `last_name`, `email` (unique), `password`, `eco_points` (default `10`), `recycler_level` (default `'Starter'`), `membership_tier` (default `'lite'`), `phone`, `address`, `origin`, `avatar_url` | `hasMany` ke `EcoPointTransaction`, `WasteAnalysis`, `PickupRequest`, `RewardRedemption`, `MarketplaceOrder`, `MembershipOrder` |
| `eco_point_transactions` | `user_id`, `amount`, `type`, `description`, `balance_after` | Mencatat seluruh mutasi poin (+/-) |
| `waste_analyses` | `user_id` (nullable), `material_name`, `category`, `confidence_rate`, `contamination_rate`, `estimated_price_per_kg`, `weight_kg`, `has_scale_photo`, `total_estimated_value`, `recommendation`, `status` (`analyzed`, `scheduled_pickup`, `dropped_off`) | Sumber agregasi metrik berat di Home & Analytics |
| `pickup_requests` | `pickup_code` (unique, `PKP-...`), `user_id`, `categories` (JSON), `scheduled_date`, `scheduled_slot` (`pagi`/`siang`), `address`, `notes`, `estimated_weight`, `points_earned`, `points_awarded` (bool), `base_fee`, `volume_surcharge`, `distance_km`, `distance_fee`, `service_fee`, `total_fee`, `payment_status`, `payment_method`, `snap_token`, `transaction_id`, `status`, `courier_name`, `courier_plate`, `courier_phone` | `calculatePoints($weight)` = `max(10, round($weight * 10))` |
| `dropoff_partners` | `name`, `address`, `city`, `latitude`, `longitude`, `phone`, `operating_hours`, `is_open`, `is_premium_partner`, `bonus_points`, `accepted_materials` (JSON) | Data lokasi bank sampah & TPS3R untuk peta Leaflet |
| `rewards` | `title`, `category` (`e_wallet`, `voucher`, `donasi`), `provider`, `points_required`, `value_idr`, `stock`, `description`, `badge_text`, `image_url` | Katalog hadiah yang dapat ditukar |
| `reward_redemptions` | `user_id`, `reward_id`, `points_spent`, `redemption_code`, `status` (`active`, `redeemed`) | `belongsTo` `User` & `Reward` |
| `marketplace_products` | `name`, `grade`, `category` (`Plastik`, `Kertas`, `Logam`, `Tekstil`), `price_per_kg`, `min_order_kg`, `stock_kg`, `description`, `image_url`, `co2_savings_per_kg` | Katalog bahan baku daur ulang B2B |
| `marketplace_orders` | `order_number` (unique, `ORD-...`), `user_id`, `items` (JSON), `shipping_address`, `subtotal`, `ppn_amount`, `shipping_fee`, `grand_total`, `payment_method`, `payment_status`, `snap_token`, `payment_type`, `transaction_id`, `payment_response` (JSON), `co2_saved_kg`, `points_earned`, `shipping_status` (`diproses`, `dikirim`, `sampai`, `selesai`), `courier_name`, `tracking_number`, `estimated_delivery_date`, `delivered_at`, `completed_at`, `recipient_name` | Helper `isPaid()`, `isPending()` |
| `membership_orders` | `order_number` (unique, `MEM-...`), `user_id`, `tier`, `plan_type` (`monthly`/`yearly`), `amount`, `payment_status`, `payment_method`, `payment_type`, `snap_token`, `transaction_id`, `paid_at` | Helper `isPaid()`, `isPending()` |

*Catatan: Tabel standar Laravel (`password_reset_tokens`, `sessions`, `cache`, `cache_locks`, `jobs`, `job_batches`, `failed_jobs`) juga tersedia dari migrasi awal.*

---

## 5. Peta Rute (`routes/web.php`)

### A. Rute Publik (Tanpa Login)
| Method | URI | Name | Controller Action |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | `landing` | `LandingController@index` |
| `GET` | `/marketplace` | `marketplace.index` | `MarketplaceController@index` |
| `GET` | `/marketplace/product/{product}` | `marketplace.show` | `MarketplaceController@show` |
| `GET` | `/harga` | `pricing.index` | `LandingController@pricing` |
| `GET` | `/faq` | `faq.index` | `LandingController@faq` |
| `GET` | `/up` | — | Laravel health check (`bootstrap/app.php`) |

### B. Autentikasi & Webhook
| Method | URI | Name | Controller Action |
| :--- | :--- | :--- | :--- |
| `GET` | `/login` | `login` | `AuthController@showLogin` |
| `GET` | `/register` | `register` | `AuthController@showRegister` |
| `POST` | `/login` | `login.submit` | `AuthController@login` |
| `POST` | `/register` | `register.submit` | `AuthController@register` |
| `POST` | `/logout` | `logout` | `AuthController@logout` |
| `GET` | `/demo-login` | `demo.login` | `AuthController@demoLogin` |
| `POST` | `/api/midtrans/notification` | `midtrans.notification` | `MidtransWebhookController@handleNotification` (bebas CSRF) |

### C. Rute Terproteksi (`middleware('auth')`)
| Modul | Rute |
| :--- | :--- |
| **Dashboard** | `GET /dashboard` (`home`) |
| **AI Scanner** | `GET /scan` (`scanner.index`), `POST /scan/save` (`scanner.save`) |
| **Pickup** | `GET /pickup` (`pickup.index`), `POST /pickup` (`pickup.store`), `GET /pickup/{code}` (`pickup.show`), `GET /pickup/{code}/snap-token` (`pickup.snapToken`), `POST /pickup/{code}/mark-paid` (`pickup.markPaid`) |
| **Drop-off** | `GET /dropoff` (`dropoff.index`) |
| **Rewards** | `GET /rewards` (`rewards.index`), `POST /rewards/{id}/redeem` (`rewards.redeem`) |
| **Analytics** | `GET /analytics` (`analytics.index`) |
| **Marketplace (Order)** | `GET /marketplace/orders` (`marketplace.orders`), `POST /marketplace/checkout` (`marketplace.checkout`), `GET /marketplace/order/{orderNumber}` (`marketplace.orderDetail`), `GET /marketplace/order/{orderNumber}/snap-token` (`marketplace.snapToken`), `POST /marketplace/order/{orderNumber}/mark-paid` (`marketplace.markPaid`), `POST /marketplace/order/{orderNumber}/confirm` (`marketplace.confirmDelivery`), `POST /marketplace/order/{orderNumber}/status` (`marketplace.updateStatus`) |
| **Membership** | `GET /membership` (`membership.index`), `POST /membership/upgrade` (`membership.upgrade`), `POST /membership/confirm/{orderNumber}` (`membership.confirm`) |
| **Profile** | `GET /profile` (`profile.edit`), `PUT /profile` (`profile.update`), `PUT /profile/password` (`profile.password`) |

---

## 6. Logika Bisnis & Aturan Domain

### 1. Sistem Eco-Points & Recycler Level (`App\Models\User`)
- **Multiplier Membership**: `User::addPoints()` menerapkan pengali `1.2x` jika `membership_tier === 'premium'`, dan `1.0x` untuk `lite`.
- **Ambang Batas Recycler Level** (`updateRecyclerLevel()` & `HomeController@index`):
  - `< 300` poin: `Level 1 — Starter`
  - `300 – 799` poin: `Level 2 — Recycler`
  - `800 – 1.499` poin: `Level 3 — Eco Builder`
  - `1.500 – 2.499` poin: `Level 4 — Eco Champion`
  - `>= 2.500` poin: `Level 5 — Eco Guardian` (target berikutnya di dashboard: `5.000` / `Earth Legend`)
- **Bonus Registrasi (`AuthController@register`)**: Akun baru langsung dibuat dengan `eco_points = 10` dan `recycler_level = 'Level 1 — Starter'`. *(Catatan: di `OLARA_PRD.md` sempat ditulis 50 poin, sedangkan implementasi aktual + test `OlaraCoreTest` memverifikasi `10` poin).*

### 2. AI Waste Scanner (`AiScannerController`, `scanner/index.blade.php`)
- **Deteksi Dual-Vision di Client**: Memuat **MobileNet v2** dan **COCO-SSD** lewat TensorFlow.js di browser, lalu mencocokkan label prediksi lewat kamus `KEYWORD_TO_OFFICIAL_ID` ke 54 material resmi dari `AiScannerController::getWasteMaterialsList()` (ID `1–56`, tanpa ID `21` dan `44`; kategori mencakup `Kertas`, `Logam`, `Logam & Khusus`, `Plastik`, `Minyak & Khusus`, `Kaca`, `Lainnya`, `E-Waste`, `Tekstil`, `Karet`, `Jasa`, `Campuran`).
- **Reward Scan**: `POST /scan/save` menyimpan `WasteAnalysis` dan menambahkan `+10` Eco-Points (`scan_bonus`), lalu mengarahkan ke `/pickup` (dengan query `category` & `weight`), `/dropoff` (dengan query `category`), atau kembali ke `/scan`.

### 3. On-Demand Pickup (`PickupController`)
- **Formula Biaya**:
  - `base_fee`: `Rp 10.000`
  - `volume_surcharge`: `ceil((weight - 10) / 10) * 5.000` jika `weight > 10 kg`, selain itu `0`
  - `distance_fee`: `round(distance_km * 2.000)` (default `distance_km = 3.5`)
  - `service_fee`: `Rp 2.000`
  - **Khusus Member Premium**: `base_fee = 0` dan `service_fee = 0` (`total_fee = volume_surcharge + distance_fee`).
- **Kurir & Pembayaran**: Memilih kurir acak dari pool (`Dedi Kurniawan`, `Budi Santoso`, `Ahmad Faisal`). Jika `total_fee == 0`, status bayar langsung `paid` dan poin langsung diberikan. Jika `total_fee > 0`, dibuat Snap Token Midtrans (`PKP-...`) dan poin diberikan secara idempoten (dijaga flag `points_awarded`) saat `markPaid` atau webhook sukses.

### 4. Marketplace B2B (`MarketplaceController`)
- **Filter Katalog**: Mendukung multi-kategori (`categories[]`), parameter lama (`category`), rentang harga (`under_5k`, `5k_to_15k`, `above_15k`), dan pencarian teks case-insensitive pada `name`, `description`, `grade`, `category`.
- **Kalkulasi Checkout**:
  - `subtotal = quantity_kg * price_per_kg` (wajib memenuhi `min_order_kg`)
  - `ppn_amount = subtotal * 0.10` (PPN 10%)
  - `shipping_fee = 45.000` (kurir default `JNE Trucking (JTR)`)
  - `grand_total = subtotal + ppn_amount + shipping_fee`
  - `points_earned = floor(subtotal / 10.000)` (diberikan saat pembayaran lunas)
  - `co2_saved_kg = quantity_kg * co2_savings_per_kg`
- **Siklus Status Pengiriman**: `diproses` → `dikirim` → `sampai` → `selesai` (memperbarui `delivered_at` & `completed_at`).

### 5. Membership (`MembershipController`)
- **Harga Paket Premium**: `Rp 39.000` (`monthly`) atau `Rp 390.000` (`yearly`) dengan kode order `MEM-...`.
- Saat pembayaran dikonfirmasi (`confirmPayment` atau webhook), `membership_tier` diubah menjadi `'premium'` dan user menerima `addPoints(100, 'membership_reward', ...)` (yang menjadi `+120` poin karena multiplier `1.2x` langsung aktif).

### 6. Integrasi Midtrans (`MidtransService`, `MidtransWebhookController`)
- **Routing Order ID di Webhook**:
  - `ORD-*` → `MarketplaceOrder`
  - `MEM-*` → `MembershipOrder`
  - `PKP-*` → `PickupRequest`
- **Keamanan Webhook**: Route `/api/midtrans/notification` dikecualikan dari CSRF (`bootstrap/app.php`), memvalidasi tanda tangan `SHA-512` (`hash('sha512', $orderId . $statusCode . $grossAmount . $serverKey)`).
- **Catatan Teknis**: `config/midtrans.php` menyediakan fallback kredensial sandbox jika `.env` belum diisi, dan `MidtransService` menggunakan `Http::withoutVerifying()` untuk HTTP client.

### 7. Analitik Dampak Lingkungan (`AnalyticsController`)
- Total berat diambil secara dinamis dari `user->wasteAnalyses()->sum('weight_kg')`:
  - `CO2 avoided (kg)` = `weight * 1.43`
  - `Trees saved` = `weight * 0.021`
  - `Energy saved (kWh)` = `weight * 2.58`
  - `Water saved (L)` = `weight * 9.56`
- *Catatan implementasi aktual*: `weeklyTrend` dan persentase `composition` (52% Plastik, 28% Kertas, 12% Logam, 8% Kaca & E-Waste) serta `avgContamination` (`5.2%`) masih menggunakan nilai template berbasis kondisi `totalWeightKg > 0`.

---

## 7. Desain Sistem & Antarmuka

Terdapat perpaduan dua lapisan visual di proyek ini:
1. **Palet "Softly / Digital Wellness"** (`resources/css/app.css`, `layouts/public.blade.php`, `layouts/app.blade.php`, halaman landing & marketplace):
   - Latar utama `#FDFCF8` (`soft-bg`), permukaan `#FFFFFF`, sage `#E8EFE8`, lavender `#EFEDF4`, aksen coral `#FFB7B2` / `#FF9E98`, teks gelap `#292524`, efek *grain overlay*, serta komponen utilitas `.olara-card`, `.olara-btn-primary`, `.olara-btn-accent`, `.olara-btn-secondary`, `.olara-input-pill`.
2. **Palet Eco-Green dari PRD** (banyak digunakan pada modul aplikasi inti seperti `scanner`, `pickup`, `dropoff`, `analytics`):
   - Hijau utama `#168A5B` / `#0F6B47`, permukaan `#EEF9F2` / `#DDF4E8`, border `#DDE3DF` / `#BFE7D0`, teks `#1B211E` & `#66716B`.

---

## 8. Data Seeder & Kredensial Demo (`OlaraDatabaseSeeder`)

Menjalankan `php artisan migrate:fresh --seed` mengisi:
- **Akun Demo**:
  - Email: `zidan@olara.id`
  - Password: `password123`
  - Nama: `Zidan Ramadhan` | Saldo: `1.450` Eco-Points | Level: `Level 4 — Eco Champion` | Tier: `lite`
- **Data Sampel**: 12 transaksi poin, 3 analisis sampah, 2 pickup request (`PKP-202609-089` status `on_the_way`, `PKP-202608-012` status `completed`), 6 mitra drop-off Jabodetabek, 9 item reward (e-wallet GoPay/OVO, voucher Tokopedia/Solaria/XXI/Timezone/Optik Seis/Kimia Farma, donasi mangrove), 6 produk marketplace, dan 2 order marketplace (`ORD-202609-001`, `ORD-202608-088`).

---

## 9. Pengujian Otomatis (`tests/Feature/`)

Framework pengujian menggunakan **Pest v5** dengan trait `RefreshDatabase` untuk seluruh `tests/Feature` (`tests/Pest.php`) dan SQLite `:memory:` (`phpunit.xml`):
- `OlaraCoreTest.php`: Menguji halaman publik (`landing`, `pricing`, `faq`, `marketplace`), auth (`login`, `register`, `demo-login`, `logout`), bonus registrasi (`10` poin & dashboard kosong bersih), `scanner.save`, `pickup.store`, `dropoff.index`, `rewards.redeem`, `analytics.index`, filter marketplace (multi-kategori, legacy kategori, harga, pencarian), checkout PPN 10%, membership upgrade, dan konfirmasi pengiriman order.
- `MidtransPaymentTest.php`: Menguji pembuatan Snap Token (`Http::fake()`), `markPaid` marketplace & pickup, konfirmasi membership + multiplier `1.2x` (`+120` poin), verifikasi signature SHA-512 webhook (termasuk penolakan 403), tampilan tracking pickup `unpaid` vs `paid`, kalkulasi poin proporsional berat, serta idempotensi agar poin pickup tidak bertambah dua kali saat `markPaid` dan webhook sama-sama terpanggil.
- `ProfileTest.php`: Menguji proteksi guest pada `/profile`, tampilan edit profil, pembaruan data profil, validasi keunikan email, serta pembaruan kata sandi.
- `ExampleTest.php` & `tests/Unit/ExampleTest.php`: Test dasar bawaan kerangka.

---

## 10. Perintah Penting Pengembangan

```bash
# Setup awal
composer run setup

# Menjalankan server development (Laravel + Vite)
composer run dev

# Migrasi & seed ulang database
php artisan migrate:fresh --seed

# Menjalankan seluruh automated tests (Pest)
php artisan test --compact

# Memformat kode PHP sesuai standar Laravel Pint
vendor/bin/pint --format agent
```
