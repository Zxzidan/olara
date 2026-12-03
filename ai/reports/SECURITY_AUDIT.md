# OLARA AI Waste Intelligence — Phase 11C Security Audit Report

**Audit Date:** 2026-12-03  
**Scope:** Scanner endpoints, validation, exception handling, upload handling, DOM rendering, model governance, and Composer dependencies.

---

## 1. Vulnerabilities Identified & Remediated

| Finding | Severity | Root Cause (Before) | Remediation Applied | Verification |
|---|---|---|---|---|
| Client-side price, category & contamination tampering on `POST /scan/save` | **High** | `AiScannerController::saveAnalysis()` trusted client `estimated_price_per_kg`, `category`, and `contamination_rate` directly. | Added [`StoreWasteAnalysisRequest`](file:///c:/Users/Thinkpad/Downloads/olara/app/Http/Requests/StoreWasteAnalysisRequest.php) + authoritative lookup in [`AiScannerController.php`](file:///c:/Users/Thinkpad/Downloads/olara/app/Http/Controllers/AiScannerController.php) overriding tampered price/category/contamination from the official 54-item catalog (`findOfficialMaterial`). | Pest `AiScannerTest`: tampered price `150000` & category `'Logam & Khusus'` for `material_id=1` overridden to `1000` & `'Kertas'`. |
| Production error handler leaking session ID, CSRF token & server paths | **High** | [`bootstrap/app.php`](file:///c:/Users/Thinkpad/Downloads/olara/bootstrap/app.php) rendered `$e->getMessage()`, file/line, session ID, and CSRF tokens in HTTP 500 HTML unconditionally and caught `HttpExceptionInterface`. | Passed `HttpExceptionInterface` through (`403`/`404`/`429`) and gated all stack/session/CSRF diagnostic output behind `config('app.debug')`. | Pest `AiScannerTest`: verified `app.debug=false` suppresses `SECRET_INTERNAL_TRACE` and `Session ID:`, and `abort(403)` returns `403`. |
| Double Eco-Points submission / race condition | **Medium** | Rapid double-clicks or replays on `POST /scan/save` could award `+10` Eco-Points multiple times. | Added `submission_token` 5-minute atomic cache lock (`Cache::add`) + `DB::transaction()` wrapping analysis creation & points + `isSubmitting` JS mutex + `throttle:30,1` route rate limit ([`routes/web.php`](file:///c:/Users/Thinkpad/Downloads/olara/routes/web.php)). | Pest `AiScannerTest`: duplicate `submission_token` inserts only 1 `WasteAnalysis` and awards points once. |
| Unsafe `innerHTML` string interpolation in scanner UI | **Medium** | Legacy scanner JS built candidate chips, status bars, and price rows using template strings with `innerHTML`. | Rewrote [`public/js/olara-scanner.js`](file:///c:/Users/Thinkpad/Downloads/olara/public/js/olara-scanner.js) using `document.createElement()` and `.textContent`; server side strips HTML tags via `strip_tags()`. | Static audit of `olara-scanner.js` + Pest `AiScannerTest` HTML stripping assertion (`<script>alert(1)</script>`). |
| Unvalidated image file uploads in browser | **Medium** | Legacy `<input accept="image/*">` read arbitrary files without checking MIME, extension, magic bytes, or file size. | Restricted input to `image/jpeg,image/png,image/webp` + enforced `validateImageFileHeader()` checking `<= 10 MB`, extension, MIME, and binary signatures (`JPEG`/`PNG`/`WebP`). | Node unit tests (`8/8` pass) + Chromium E2E test confirming `.jpg` containing `<script>` payload is rejected (`File Ditolak`). |
| Unbounded numeric & string inputs | **Low** | Legacy validation lacked bounds on `confidence_rate`, `contamination_rate`, `estimated_price_per_kg`, `weight_kg`, `material_name`, and `action_type`. | Bounded all fields in `StoreWasteAnalysisRequest` (`confidence_rate: 0–100`, `weight_kg: 0.1–10000`, `category` allow-list, `action_type` allow-list). | Pest dataset validation tests (`7` invalid payload cases rejected). |

---

## 2. Controls Verified Intact

- **Authentication & Authorization:** `GET /scan` and `POST /scan/save` remain inside `Route::middleware('auth')`; `StoreWasteAnalysisRequest::authorize()` checks `$this->user() !== null`.
- **CSRF Protection:** `@csrf` active in `#scanForm` on `scanner/index.blade.php`; `scan/*` is NOT excluded from CSRF middleware.
- **Mass Assignment:** `WasteAnalysis::$fillable` explicitly lists allowed fields without `id` or admin flags (`$guarded = []` is not used).
- **Server-Side File Storage:** Images remain client-side in browser memory (`data:` canvas) for inference and are **never** uploaded or persisted to Laravel filesystem (`storage/` or `public/`), eliminating server-side arbitrary file upload / RCE surface.

---

## 3. Upstream Dependency Audit (`composer audit`) — Action Required

Running `composer audit` reported **19 security advisories affecting 8 packages** in existing lockfile dependencies (dependencies were **not** altered automatically per project rule requiring explicit user approval before modifying dependencies):

- `laravel/framework`: 3 advisories (`PKSA-nbbk-znnv-3y2b` medium CVE-2026-142611, `PKSA-273f-gxck-7gpy` high CVE-2026-142612, `PKSA-yxbx-3c9s-cjt9` low CVE-2026-128083)
- `league/commonmark`: 2 advisories (`PKSA-m2dq-1fhr-29b1` medium, `PKSA-m4t9-vsgq-8khn` high)
- `symfony/http-foundation`: 5 advisories (`CVE-2026-121619`, `CVE-2026-133748`, `CVE-2026-135802`, `CVE-2026-135801`, `CVE-2026-118514`)
- `symfony/http-kernel`: 2 advisories (`CVE-2026-133743`, `CVE-2026-123339` low)
- `symfony/mailer`: 2 advisories (`CVE-2026-133751`, `CVE-2026-133755`)
- `symfony/mime`: 1 advisory (`CVE-2026-45070` medium)
- `symfony/routing`: 3 advisories (`PKSA-pbtx-4qgh-mmkh`, `CVE-2026-133754`, `CVE-2026-118516` medium)
- `symfony/yaml`: 1 advisory (`CVE-2026-123792`)

**Recommendation:** Approve running `composer update laravel/framework league/commonmark symfony/*` followed by `php artisan test --compact` before production deployment.
