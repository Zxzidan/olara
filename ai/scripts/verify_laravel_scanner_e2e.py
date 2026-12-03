"""Phase 10 & 12: Real-World End-to-End Browser Verification.

Tests the rendered Laravel + TensorFlow.js scanner UI across:
  - Live Herd (http://olara.test) when reachable, OR automatic fallback to a
    rendered Blade HTML static harness (via PHP CLI view rendering + Python http.server
    rooted at public/) when Herd Desktop is not running.
  - Desktop (1280x800) and Mobile (390x844) viewports
  - Real image uploads across all 9 required scenarios + 4 stress conditions
  - Direct auto-selection vs Hierarchical sub-material confirmation vs Residual vs Abstain
  - Upload magic-byte rejection for spoofed files
  - TensorFlow.js tensor memory leak check across repeated inferences
  - Explicit Fallback behavior when custom model.json returns HTTP 500

Does NOT submit /scan/save and does NOT start a PHP web server (`php artisan serve`).
"""

from __future__ import annotations

import functools
import http.server
import json
import random
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def build_synthetic_images(tmp_dir: Path, repo_root: Path) -> dict[str, str]:
    from PIL import Image, ImageFilter

    test_dir = repo_root / "ai" / "datasets" / "processed" / "test"
    out: dict[str, str] = {}

    def first_img(cls: str) -> Path:
        return sorted((test_dir / cls).glob("*.jpg"))[0]

    # 1. Low lighting cardboard
    with Image.open(first_img("cardboard")) as im:
        low = im.convert("RGB").point(lambda p: int(p * 0.35))
        p = tmp_dir / "low_light_cardboard.jpg"
        low.save(p, "JPEG", quality=90)
        out["low_light_cardboard"] = str(p)

    # 2. Blurred plastic
    with Image.open(first_img("plastic")) as im:
        blur = im.convert("RGB").filter(ImageFilter.GaussianBlur(radius=3.0))
        p = tmp_dir / "blurred_plastic.jpg"
        blur.save(p, "JPEG", quality=90)
        out["blurred_plastic"] = str(p)

    # 3. Dark shifted background metal
    with Image.open(first_img("metal")) as im:
        fg = im.convert("RGB").resize((200, 200))
        bg = Image.new("RGB", (384, 384), (16, 18, 20))
        bg.paste(fg, (92, 92))
        p = tmp_dir / "dark_bg_metal.jpg"
        bg.save(p, "JPEG", quality=90)
        out["dark_bg_metal"] = str(p)

    # 4. 2x2 Multi-object collage (cardboard, glass, metal, plastic)
    collage = Image.new("RGB", (448, 448), (230, 232, 235))
    for cls, pos in zip(("cardboard", "glass", "metal", "plastic"), ((8, 8), (228, 8), (8, 228), (228, 228))):
        with Image.open(first_img(cls)) as cim:
            collage.paste(cim.convert("RGB").resize((212, 212)), pos)
    p_col = tmp_dir / "multi_object_collage.jpg"
    collage.save(p_col, "JPEG", quality=90)
    out["multi_object_collage"] = str(p_col)

    # 5. Synthetic non-waste image (solid blue-gray gradient / geometric frame)
    rng = random.Random(42)
    synth = Image.new("RGB", (224, 224))
    px = synth.load()
    for y in range(224):
        for x in range(224):
            px[x, y] = (30 + (x // 4), 70 + (y // 4), 140 + rng.randint(-5, 5))
    p_non = tmp_dir / "synthetic_non_waste.png"
    synth.save(p_non, "PNG")
    out["synthetic_non_waste"] = str(p_non)

    # 6. Spoofed payload disguised as .jpg
    p_spoof = tmp_dir / "spoofed_script.jpg"
    p_spoof.write_bytes(b"<script>alert(1)</script>not-a-jpeg-image")
    out["spoofed_file"] = str(p_spoof)

    return out


def is_url_reachable(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2.5) as resp:
            return resp.status < 500
    except Exception:
        return False


def render_scanner_blade_html(repo_root: Path) -> str:
    php_script = r"""<?php
require 'vendor/autoload.php';
$app = require 'bootstrap/app.php';
$kernel = $app->make(Illuminate\Contracts\Console\Kernel::class);
$kernel->bootstrap();
$user = new App\Models\User([
    'name' => 'Zidan E2E',
    'email' => 'zidan@olara.id',
    'eco_points' => 120,
    'membership_tier' => 'lite',
    'recycler_level' => 'Level 1 — Starter',
]);
Illuminate\Support\Facades\Auth::setUser($user);
$recentAnalyses = collect();
$presetMaterials = App\Http\Controllers\AiScannerController::getWasteMaterialsList();
$wasteMaterials = $presetMaterials;
$aiConfig = App\Http\Controllers\AiScannerController::getScannerAiConfig();
echo view('scanner.index', compact('user', 'recentAnalyses', 'presetMaterials', 'wasteMaterials', 'aiConfig'))->render();
"""
    php_bin = shutil.which("php") or "php"
    res = subprocess.run([php_bin], input=php_script, cwd=str(repo_root), text=True, encoding="utf-8", capture_output=True, check=True)
    html = res.stdout
    if len(html) < 1000 or "modelStatusBadge" not in html:
        raise RuntimeError(f"Rendered HTML unexpected (len={len(html)}, stderr={res.stderr[:300]})")
    return html.replace("http://olara.test/", "/").replace("https://olara.test/", "/")


def wait_for_scanner_ready(page, expected_modes=("custom", "legacy", "manual"), timeout_ms: int = 90000) -> dict:
    deadline = time.perf_counter() + (timeout_ms / 1000.0)
    expected = set(expected_modes)
    while time.perf_counter() < deadline:
        st = page.evaluate("() => window.olaraScannerApp ? window.olaraScannerApp.getDebugState() : null")
        if st and st.get("activeEngineMode") in expected:
            return st
        time.sleep(0.2)

    diag = page.evaluate("""() => ({
        url: window.location.href,
        title: document.title,
        bodySnippet: (document.body?.innerText || '').slice(0, 300),
        hasApp: Boolean(window.olaraScannerApp),
        debugState: window.olaraScannerApp ? window.olaraScannerApp.getDebugState() : null,
        statusBadge: document.getElementById('modelStatusBadge')?.textContent?.trim() || null,
        loadingTitle: document.getElementById('loadingTitle')?.textContent?.trim() || null,
        advisory: document.getElementById('aiAdvisoryBanner')?.textContent?.trim() || null,
    })""")
    raise RuntimeError(f"wait_for_scanner_ready timed out expecting {expected_modes}; page diag={diag}")


def upload_and_wait_result(page, file_path: str, timeout_ms: int = 30000) -> dict:
    prev_src = page.evaluate("() => document.getElementById('scannerPreviewImg')?.getAttribute('src') || ''")
    t0 = time.perf_counter()
    page.locator("#cameraFileInput").set_input_files(file_path)

    deadline = time.perf_counter() + (timeout_ms / 1000.0)
    ready = False
    while time.perf_counter() < deadline:
        done = page.evaluate(
            """(prevSrc) => {
                if (!window.olaraScannerApp) return false;
                const st = window.olaraScannerApp.getDebugState();
                const hud = document.getElementById('hudStatusText')?.textContent || '';
                const curSrc = document.getElementById('scannerPreviewImg')?.getAttribute('src') || '';
                return curSrc.startsWith('data:') && curSrc !== prevSrc && !st.isInferring && hud !== 'MENGANALISIS...' && hud !== 'KAMERA AKTIF';
            }""",
            prev_src,
        )
        if done:
            ready = True
            break
        time.sleep(0.2)

    if not ready:
        raise RuntimeError(f"upload_and_wait_result timed out for {file_path}")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    state = page.evaluate("""() => ({
        debug: window.olaraScannerApp.getDebugState(),
        title: document.getElementById('resultMaterialTitle')?.textContent?.trim() || '',
        category: document.getElementById('resultCategoryText')?.textContent?.trim() || '',
        badge: document.getElementById('resultConfidenceBadge')?.textContent?.trim() || '',
        hudTag: document.getElementById('hudMaterialTag')?.textContent?.trim() || '',
        hudConf: document.getElementById('hudConfidence')?.textContent?.trim() || '',
        advisoryVisible: !document.getElementById('aiAdvisoryBanner')?.classList.contains('hidden'),
        advisoryText: document.getElementById('aiAdvisoryBanner')?.textContent?.trim() || '',
        confirmPanelVisible: !document.getElementById('subMaterialConfirmPanel')?.classList.contains('hidden'),
        confirmOptionsCount: document.querySelectorAll('#subMaterialConfirmGrid button').length,
        formMaterialId: document.getElementById('formMaterialId')?.value || '',
        formMaterialName: document.getElementById('formMaterialName')?.value || '',
        actionDisabled: document.getElementById('actionButtons')?.classList.contains('pointer-events-none') || false,
        priceText: document.getElementById('resultPricePerKg')?.textContent?.trim() || '',
        totalText: document.getElementById('resultTotalValue')?.textContent?.trim() || ''
    })""")
    state["ui_elapsed_ms"] = round(elapsed_ms, 2)
    return state


def run_e2e(base_url: str = "http://olara.test") -> None:
    from playwright.sync_api import sync_playwright

    repo_root = Path(__file__).resolve().parents[2]
    test_dir = repo_root / "ai" / "datasets" / "processed" / "test"
    ood_dir = repo_root / "ai" / "datasets" / "processed" / "ood_textile_trash"

    live_herd_available = is_url_reachable(f"{base_url}/login")
    target_mode = "live_herd" if live_herd_available else "rendered_blade_static_harness"

    httpd = None
    preview_file: Path | None = None
    login_url: str | None = f"{base_url}/demo-login" if live_herd_available else None
    scan_url: str = f"{base_url}/scan"

    if not live_herd_available:
        rendered_html = render_scanner_blade_html(repo_root)
        preview_file = repo_root / "public" / "_e2e_scanner_preview.html"
        preview_file.write_text(rendered_html, encoding="utf-8")
        handler = functools.partial(QuietHandler, directory=str(repo_root / "public"))
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        scan_url = f"http://127.0.0.1:{port}/_e2e_scanner_preview.html"

    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            synth_paths = build_synthetic_images(tmp_dir, repo_root)

            real_scenarios = {
                "cardboard": str(sorted((test_dir / "cardboard").glob("*.jpg"))[0]),
                "paper": str(sorted((test_dir / "paper").glob("*.jpg"))[0]),
                "plastic": str(sorted((test_dir / "plastic").glob("*.jpg"))[0]),
                "glass": str(sorted((test_dir / "glass").glob("*.jpg"))[0]),
                "metal": str(sorted((test_dir / "metal").glob("*.jpg"))[0]),
                "organic": str(sorted((test_dir / "organic").glob("*.jpg"))[0]),
                "residual_trash": str(sorted((test_dir / "residual_trash").glob("*.jpg"))[0]),
                "ood_textile": str(sorted(ood_dir.glob("*.jpg"))[0]),
                "non_waste_synthetic": synth_paths["synthetic_non_waste"],
                "low_light_cardboard": synth_paths["low_light_cardboard"],
                "blurred_plastic": synth_paths["blurred_plastic"],
                "dark_bg_metal": synth_paths["dark_bg_metal"],
                "multi_object_collage": synth_paths["multi_object_collage"],
            }

            with sync_playwright() as p:
                browser = None
                for kwargs in (
                    {"headless": True},
                    {"channel": "chrome", "headless": True},
                    {"channel": "msedge", "headless": True},
                ):
                    try:
                        browser = p.chromium.launch(**kwargs)
                        break
                    except Exception:
                        continue
                if browser is None:
                    raise RuntimeError("No Chromium/Chrome/Edge browser executable found.")

                def open_scanner_page(ctx):
                    pg = ctx.new_page()
                    if login_url:
                        pg.goto(login_url, wait_until="domcontentloaded")
                    pg.goto(scan_url, wait_until="domcontentloaded")
                    return pg

                # 1. Desktop E2E Context
                context = browser.new_context(viewport={"width": 1280, "height": 800})
                console_errors: list[str] = []
                page_errors: list[str] = []
                page = context.new_page()
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                print("[E2E] Navigating desktop scanner...", flush=True)
                t_nav = time.perf_counter()
                if login_url:
                    page.goto(login_url, wait_until="domcontentloaded")
                page.goto(scan_url, wait_until="domcontentloaded")
                init_state = wait_for_scanner_ready(page, ("custom",))
                load_elapsed_ms = round((time.perf_counter() - t_nav) * 1000.0, 2)
                print(f"[E2E] Desktop ready in {load_elapsed_ms} ms: {init_state}", flush=True)

                option_count = page.locator("#materialSelectInput option[value]:not([value=''])").count()
                version_pill = page.locator("#modelVersionPill").inner_text().strip()
                tensors_before = init_state.get("tensorCount")

                scenario_results = {}
                for name, path in real_scenarios.items():
                    print(f"[E2E] Testing scenario: {name}", flush=True)
                    scenario_results[name] = upload_and_wait_result(page, path)
                    if scenario_results[name]["confirmPanelVisible"] and scenario_results[name]["confirmOptionsCount"] > 0:
                        page.locator("#subMaterialConfirmGrid button").first.click()
                        after_confirm = page.evaluate("""() => ({
                            formMaterialId: document.getElementById('formMaterialId')?.value || '',
                            formMaterialName: document.getElementById('formMaterialName')?.value || '',
                            actionDisabledAfterClick: document.getElementById('actionButtons')?.classList.contains('pointer-events-none') || false,
                            totalAfterClick: document.getElementById('resultTotalValue')?.textContent?.trim() || ''
                        })""")
                        scenario_results[name]["after_confirm"] = after_confirm

                # Spoofed non-image upload rejection test
                page.locator("#cameraFileInput").set_input_files(synth_paths["spoofed_file"])
                page.wait_for_timeout(300)
                spoof_result = page.evaluate("""() => ({
                    advisoryVisible: !document.getElementById('aiAdvisoryBanner')?.classList.contains('hidden'),
                    advisoryText: document.getElementById('aiAdvisoryBanner')?.textContent?.trim() || ''
                })""")

                tensors_after = page.evaluate("() => window.olaraScannerApp.getDebugState().tensorCount")

                # 2. Mobile Responsiveness Context (390x844)
                print("[E2E] Testing mobile viewport...", flush=True)
                mobile_ctx = browser.new_context(viewport={"width": 390, "height": 844})
                mobile_page = open_scanner_page(mobile_ctx)
                mobile_init = wait_for_scanner_ready(mobile_page, ("custom",))
                mobile_layout = mobile_page.evaluate("""() => ({
                    scrollWidth: document.documentElement.scrollWidth,
                    innerWidth: window.innerWidth,
                    overflowX: document.documentElement.scrollWidth > (window.innerWidth + 2)
                })""")
                mobile_cardboard = upload_and_wait_result(mobile_page, real_scenarios["cardboard"])
                mobile_ctx.close()

                # 3. Fallback Mode Test (intercept custom model.json -> 500)
                print("[E2E] Testing HTTP 500 fallback simulation...", flush=True)
                fb_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
                fb_page = fb_ctx.new_page()
                fb_page.route("**/models/olara-waste-model/model.json", lambda route: route.fulfill(status=500, body="Simulated 500"))
                if login_url:
                    fb_page.goto(login_url, wait_until="domcontentloaded")
                fb_page.goto(scan_url, wait_until="domcontentloaded")
                fb_init = wait_for_scanner_ready(fb_page, ("legacy", "manual"))
                fb_ui = fb_page.evaluate("""() => ({
                    statusBadge: document.getElementById('modelStatusBadge')?.textContent?.trim() || '',
                    advisoryText: document.getElementById('aiAdvisoryBanner')?.textContent?.trim() || ''
                })""")
                fb_upload = upload_and_wait_result(fb_page, real_scenarios["cardboard"])
                fb_ctx.close()

                context.close()
                browser.close()
    finally:
        if httpd is not None:
            httpd.shutdown()
        if preview_file is not None and preview_file.exists():
            preview_file.unlink()

    report = {
        "target_mode": target_mode,
        "live_herd_available": live_herd_available,
        "scan_url": base_url + "/scan" if live_herd_available else "rendered_blade_static_harness",
        "desktop": {
            "viewport": "1280x800",
            "nav_plus_model_ready_ms": load_elapsed_ms,
            "init_debug_state": init_state,
            "version_pill": version_pill,
            "dropdown_material_count": option_count,
            "tensors_before": tensors_before,
            "tensors_after_13_inferences": tensors_after,
            "tensor_delta": (tensors_after - tensors_before) if (tensors_before is not None and tensors_after is not None) else None,
            "console_errors": console_errors,
            "page_errors": page_errors,
            "scenarios": scenario_results,
            "spoofed_upload_rejection": spoof_result,
        },
        "mobile": {
            "viewport": "390x844",
            "init_debug_state": mobile_init,
            "layout": mobile_layout,
            "cardboard_upload": mobile_cardboard,
        },
        "fallback_simulation": {
            "init_debug_state": fb_init,
            "ui": fb_ui,
            "cardboard_upload": fb_upload,
        },
    }

    out_path = repo_root / "ai" / "evaluation" / "real_world_e2e.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"E2E complete ({target_mode}) -> {out_path}")
    print(
        f"Mode={init_state.get('activeEngineMode')} | Dropdown={option_count} | "
        f"TensorDelta={report['desktop']['tensor_delta']} | MobileOverflow={mobile_layout['overflowX']} | "
        f"FallbackMode={fb_init.get('activeEngineMode')} | SpoofRejected={'File Ditolak' in spoof_result['advisoryText']}"
    )


if __name__ == "__main__":
    run_e2e()
