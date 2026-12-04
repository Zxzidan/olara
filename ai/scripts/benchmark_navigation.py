"""OLARA Route Transition & Navigation Performance Benchmark.

Measures cold-cache initial loads, warm-cache desktop click transitions, and
mobile click transitions against live http://olara.test using headless Chrome.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


PERF_INIT_SCRIPT = """
(() => {
    window.__olaraLcp = null;
    window.__olaraCls = 0;
    try {
        new PerformanceObserver((list) => {
            const entries = list.getEntries();
            if (entries.length > 0) {
                window.__olaraLcp = entries[entries.length - 1].startTime;
            }
        }).observe({ type: 'largest-contentful-paint', buffered: true });
    } catch (e) {}
    try {
        new PerformanceObserver((list) => {
            for (const entry of list.getEntries()) {
                if (!entry.hadRecentInput) {
                    window.__olaraCls += entry.value;
                }
            }
        }).observe({ type: 'layout-shift', buffered: true });
    } catch (e) {}
})();
"""


def collect_page_metrics(page) -> dict:
    # Let paints settle briefly
    page.wait_for_timeout(350)
    return page.evaluate("""() => {
        const nav = performance.getEntriesByType('navigation')[0];
        const fcpEntry = performance.getEntriesByName('first-contentful-paint')[0];
        const resources = performance.getEntriesByType('resource');
        const transferBytes = (nav ? (nav.transferSize || 0) : 0)
            + resources.reduce((sum, r) => sum + (r.transferSize || 0), 0);
        const encodedBytes = (nav ? (nav.encodedBodySize || 0) : 0)
            + resources.reduce((sum, r) => sum + (r.encodedBodySize || 0), 0);
        const scriptCount = resources.filter(r => r.initiatorType === 'script').length;
        const cssCount = resources.filter(r => r.initiatorType === 'link' || r.initiatorType === 'css').length;
        const svgIcons = document.querySelectorAll('svg.lucide, svg[data-lucide]').length;
        return {
            url: window.location.pathname,
            ttfb_ms: nav ? Math.round((nav.responseStart - nav.requestStart) * 100) / 100 : null,
            dom_interactive_ms: nav ? Math.round((nav.domInteractive - nav.startTime) * 100) / 100 : null,
            dom_content_loaded_ms: nav ? Math.round((nav.domContentLoadedEventEnd - nav.startTime) * 100) / 100 : null,
            load_event_ms: nav ? Math.round((nav.loadEventEnd - nav.startTime) * 100) / 100 : null,
            fcp_ms: fcpEntry ? Math.round(fcpEntry.startTime * 100) / 100 : null,
            lcp_ms: window.__olaraLcp !== null ? Math.round(window.__olaraLcp * 100) / 100 : null,
            cls: Math.round((window.__olaraCls || 0) * 10000) / 10000,
            resource_count: resources.length + 1,
            script_requests: scriptCount,
            css_requests: cssCount,
            transfer_kb: Math.round((transferBytes / 1024) * 100) / 100,
            encoded_kb: Math.round((encodedBytes / 1024) * 100) / 100,
            svg_icons: svgIcons,
        };
    }""")


def click_and_measure(page, selector: str, expected_path_prefix: str, open_mobile_menu: bool = False) -> dict:
    if open_mobile_menu:
        btn = page.locator("#sidebar-toggle-btn")
        if btn.count() > 0 and btn.is_visible():
            btn.click()
            page.wait_for_timeout(380)

    loc = page.locator(selector).first
    if not loc.is_visible():
        # Open marketplace submenu if targeting /marketplace/orders
        mkt_btn = page.locator("#marketplace-menu-btn")
        if mkt_btn.count() > 0 and mkt_btn.is_visible():
            mkt_btn.click()
            page.wait_for_timeout(80)

    loc.hover()
    page.wait_for_timeout(80)

    console_errors: list[str] = []
    page_errors: list[str] = []
    on_con = lambda m: console_errors.append(m.text) if m.type == "error" else None
    on_err = lambda e: page_errors.append(str(e))
    page.on("console", on_con)
    page.on("pageerror", on_err)

    t0 = time.perf_counter()
    prev_pjax = page.evaluate("""() => {
        window.__olaraPjaxSeq = window.__olaraPjaxSeq || 0;
        if (!window.__olaraPjaxHooked) {
            window.__olaraPjaxHooked = true;
            window.addEventListener('olara:navigated', () => {
                window.__olaraPjaxSeq += 1;
            });
        }
        return window.__olaraPjaxSeq;
    }""")
    is_pjax = page.evaluate("""(sel) => {
        const el = document.querySelector(sel);
        if (!el || !window.OlaraNav || !window.OlaraNav.isPjaxEligibleUrl) return false;
        return window.OlaraNav.isPjaxEligibleUrl(el.getAttribute('href'), {
            noPjax: el.hasAttribute('data-no-pjax'),
            hasDownload: el.hasAttribute('download'),
            noPrefetch: el.hasAttribute('data-no-prefetch'),
            target: el.getAttribute('target') || '',
            origin: window.location.origin,
            currentHref: window.location.href
        });
    }""", selector)

    if is_pjax:
        loc.click()
        page.wait_for_function(
            "([prefix, prev]) => window.location.pathname.startsWith(prefix) && (window.__olaraPjaxSeq || 0) > prev",
            arg=[expected_path_prefix, prev_pjax],
            timeout=25000,
        )
    else:
        with page.expect_navigation(url=f"**{expected_path_prefix}*", wait_until="load", timeout=25000):
            loc.click()
    wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    metrics = collect_page_metrics(page)
    metrics["wall_click_to_load_ms"] = wall_ms
    metrics["console_error_count"] = len(console_errors)
    metrics["page_error_count"] = len(page_errors)

    page.remove_listener("console", on_con)
    page.remove_listener("pageerror", on_err)
    return metrics


def launch_browser(p):
    for kwargs in (
        {"headless": True},
        {"channel": "chrome", "headless": True},
        {"channel": "msedge", "headless": True},
    ):
        try:
            return p.chromium.launch(**kwargs)
        except Exception:
            continue
    raise RuntimeError("No Chromium/Chrome/Edge browser executable found.")


def run_functional_checks(browser, base_url: str) -> dict:
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    # Demo login
    page.goto(f"{base_url}/demo-login", wait_until="load")

    # 1. Dashboard Flowbite dropdown check
    page.goto(f"{base_url}/dashboard", wait_until="load")
    page.wait_for_timeout(400)
    page.locator('#user-menu-button').click()
    page.wait_for_timeout(150)
    dash_check = page.evaluate("""() => ({
        dropdownVisible: !document.getElementById('dropdown')?.classList.contains('hidden'),
        snapLoadedOnDash: Boolean(document.querySelector('script[src*="snap.js"]')),
        chartLoadedOnDash: Boolean(document.querySelector('script[src*="chart.js"]')),
        leafletLoadedOnDash: Boolean(document.querySelector('script[src*="leaflet"]')),
        lucideRendered: document.querySelectorAll('svg.lucide').length > 5
    })""")

    # 2. Dropoff Leaflet Map check
    page.goto(f"{base_url}/dropoff", wait_until="load")
    page.wait_for_timeout(600)
    dropoff_check = page.evaluate("""() => ({
        hasLeaflet: typeof window.L !== 'undefined',
        mapInitialized: document.querySelectorAll('#depotMap .leaflet-pane').length > 0
    })""")

    # 3. Analytics Chart.js check
    page.goto(f"{base_url}/analytics", wait_until="load")
    page.wait_for_timeout(500)
    analytics_check = page.evaluate("""() => ({
        hasChartJs: typeof window.Chart !== 'undefined',
        weeklyRendered: Boolean(window.Chart && window.Chart.getChart && window.Chart.getChart('weeklyChart')),
        compRendered: Boolean(window.Chart && window.Chart.getChart && window.Chart.getChart('compositionChart'))
    })""")

    # 4. Membership Midtrans Snap lazy loader check
    page.goto(f"{base_url}/membership", wait_until="load")
    page.wait_for_timeout(400)
    membership_check = page.evaluate("""() => ({
        snapTagPresent: Boolean(document.querySelector('script[src*="snap.js"], meta[name="midtrans-snap-js"][content*="snap.js"]')) && typeof window.olaraLoadSnap === 'function'
    })""")

    # 5. AI Scanner custom model load check
    page.goto(f"{base_url}/scan", wait_until="domcontentloaded")
    deadline = time.perf_counter() + 45
    scanner_mode = None
    while time.perf_counter() < deadline:
        st = page.evaluate("() => window.olaraScannerApp ? window.olaraScannerApp.getDebugState() : null")
        if st and st.get("activeEngineMode") == "custom":
            scanner_mode = st
            break
        time.sleep(0.25)

    ctx.close()
    return {
        "dashboard": dash_check,
        "dropoff": dropoff_check,
        "analytics": analytics_check,
        "membership": membership_check,
        "scanner": scanner_mode,
        "page_errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://olara.test")
    parser.add_argument("--output", required=True)
    parser.add_argument("--verify-functional", action="store_true")
    args = parser.parse_args()

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = launch_browser(p)

        # ---- 1. Cold Cache Loads (Fresh isolated context per URL) ----
        cold_results = {}
        for name, url_path, needs_auth in (
            ("landing", "/", False),
            ("marketplace", "/marketplace", False),
            ("dashboard", "/dashboard", True),
            ("scan", "/scan", True),
            ("dropoff", "/dropoff", True),
            ("analytics", "/analytics", True),
        ):
            print(f"[BENCH] Cold {name} ({url_path})...", flush=True)
            ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            ctx.add_init_script(PERF_INIT_SCRIPT)
            page = ctx.new_page()
            if needs_auth:
                page.goto(f"{args.base_url}/login", wait_until="domcontentloaded")
                page.fill('input[name="email"]', "zidan@olara.id")
                page.fill('input[name="password"]', "password123")
                with page.expect_navigation(url=f"**/dashboard*", wait_until="load"):
                    page.click('button[type="submit"]')
                if url_path == "/dashboard":
                    cold_results[name] = collect_page_metrics(page)
                    ctx.close()
                    continue
            t0 = time.perf_counter()
            page.goto(f"{args.base_url}{url_path}", wait_until="load", timeout=45000)
            m = collect_page_metrics(page)
            m["wall_goto_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            cold_results[name] = m
            ctx.close()

        # ---- 2. Warm Cache Desktop Click Transitions (1280x800) ----
        warm_desktop = {"public": [], "auth": []}
        print("[BENCH] Warm Desktop public clicks...", flush=True)
        pub_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        pub_ctx.add_init_script(PERF_INIT_SCRIPT)
        pub_page = pub_ctx.new_page()
        pub_page.goto(f"{args.base_url}/", wait_until="load")
        for sel, path in (
            ('header a[href$="/marketplace"]', "/marketplace"),
            ('header a[href$="/harga"]', "/harga"),
            ('header a[href$="/faq"]', "/faq"),
        ):
            print(f"[BENCH]   -> {path}", flush=True)
            warm_desktop["public"].append(click_and_measure(pub_page, sel, path))
        pub_ctx.close()

        print("[BENCH] Warm Desktop auth clicks...", flush=True)
        auth_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        auth_ctx.add_init_script(PERF_INIT_SCRIPT)
        auth_page = auth_ctx.new_page()
        auth_page.goto(f"{args.base_url}/demo-login", wait_until="load")
        auth_page.wait_for_timeout(300)
        for sel, path in (
            ('#drawer-navigation a[href$="/scan"]', "/scan"),
            ('#drawer-navigation a[href$="/pickup"]', "/pickup"),
            ('#drawer-navigation a[href$="/dropoff"]', "/dropoff"),
            ('#drawer-navigation a[href$="/rewards"]', "/rewards"),
            ('#drawer-navigation a[href$="/analytics"]', "/analytics"),
            ('#drawer-navigation a[href$="/marketplace/orders"]', "/marketplace/orders"),
            ('#drawer-navigation a[href$="/membership"]', "/membership"),
            ('#drawer-navigation a[href$="/profile"]', "/profile"),
            ('#drawer-navigation a[href$="/dashboard"]', "/dashboard"),
        ):
            print(f"[BENCH]   -> {path}", flush=True)
            warm_desktop["auth"].append(click_and_measure(auth_page, sel, path))
        auth_ctx.close()

        # ---- 3. Warm Cache Mobile Click Transitions (390x844) ----
        warm_mobile = []
        print("[BENCH] Warm Mobile auth clicks...", flush=True)
        mob_ctx = browser.new_context(viewport={"width": 390, "height": 844})
        mob_ctx.add_init_script(PERF_INIT_SCRIPT)
        mob_page = mob_ctx.new_page()
        mob_page.goto(f"{args.base_url}/demo-login", wait_until="load")
        mob_page.wait_for_timeout(300)
        for sel, path in (
            ('#drawer-navigation a[href$="/scan"]', "/scan"),
            ('#drawer-navigation a[href$="/dropoff"]', "/dropoff"),
            ('#drawer-navigation a[href$="/rewards"]', "/rewards"),
            ('#drawer-navigation a[href$="/profile"]', "/profile"),
            ('#drawer-navigation a[href$="/dashboard"]', "/dashboard"),
        ):
            print(f"[BENCH]   -> mobile {path}", flush=True)
            m = click_and_measure(mob_page, sel, path, open_mobile_menu=True)
            overflow = mob_page.evaluate("() => document.documentElement.scrollWidth > (window.innerWidth + 2)")
            m["mobile_overflow_x"] = overflow
            warm_mobile.append(m)
        mob_ctx.close()

        if args.verify_functional:
            print("[BENCH] Running functional checks...", flush=True)
        functional = run_functional_checks(browser, args.base_url) if args.verify_functional else None
        browser.close()

    def avg(items, key):
        vals = [x[key] for x in items if x.get(key) is not None]
        return round(sum(vals) / max(1, len(vals)), 2)

    summary = {
        "cold_dashboard_fcp_ms": cold_results["dashboard"]["fcp_ms"],
        "cold_dashboard_dcl_ms": cold_results["dashboard"]["dom_content_loaded_ms"],
        "cold_dashboard_load_ms": cold_results["dashboard"]["load_event_ms"],
        "cold_dashboard_transfer_kb": cold_results["dashboard"]["transfer_kb"],
        "cold_dashboard_requests": cold_results["dashboard"]["resource_count"],
        "warm_desktop_auth_avg_wall_ms": avg(warm_desktop["auth"], "wall_click_to_load_ms"),
        "warm_desktop_auth_avg_ttfb_ms": avg(warm_desktop["auth"], "ttfb_ms"),
        "warm_desktop_auth_avg_fcp_ms": avg(warm_desktop["auth"], "fcp_ms"),
        "warm_desktop_auth_avg_lcp_ms": avg(warm_desktop["auth"], "lcp_ms"),
        "warm_desktop_auth_avg_dcl_ms": avg(warm_desktop["auth"], "dom_content_loaded_ms"),
        "warm_desktop_auth_avg_cls": avg(warm_desktop["auth"], "cls"),
        "warm_mobile_auth_avg_wall_ms": avg(warm_mobile, "wall_click_to_load_ms"),
        "warm_mobile_auth_avg_fcp_ms": avg(warm_mobile, "fcp_ms"),
    }

    report = {
        "base_url": args.base_url,
        "summary": summary,
        "cold": cold_results,
        "warm_desktop": warm_desktop,
        "warm_mobile": warm_mobile,
        "functional": functional,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Benchmark saved -> {out_path}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
