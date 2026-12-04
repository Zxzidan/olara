(function (root, factory) {
    'use strict';
    const api = factory();
    if (typeof module === 'object' && module.exports) {
        module.exports = api;
    } else {
        root.OlaraNav = api;
    }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
    'use strict';

    const BLOCKED_PREFIXES = ['/logout', '/demo-login'];
    const NON_PJAX_EXACT = ['/', '/login', '/register', '/scan'];
    const NON_PJAX_PREFIXES = ['/scan/'];
    const MAX_PREFETCHES_PER_PAGE = 10;
    const PREFETCH_TTL_MS = 8000;
    const DUPLICATE_CLICK_WINDOW_MS = 350;

    function isNavigableInternalUrl(href, options) {
        const opts = options || {};
        if (!href || typeof href !== 'string') {
            return false;
        }
        const trimmed = href.trim();
        if (
            trimmed === '' ||
            trimmed.startsWith('#') ||
            trimmed.startsWith('javascript:') ||
            trimmed.startsWith('mailto:') ||
            trimmed.startsWith('tel:')
        ) {
            return false;
        }
        if (opts.hasDownload || opts.noPrefetch) {
            return false;
        }
        if (opts.target && opts.target !== '' && opts.target !== '_self') {
            return false;
        }

        const baseOrigin = opts.origin || (typeof window !== 'undefined' ? window.location.origin : 'http://olara.test');
        const currentUrlStr = opts.currentHref || (typeof window !== 'undefined' ? window.location.href : baseOrigin + '/');

        let url;
        let currentUrl;
        try {
            url = new URL(trimmed, currentUrlStr);
            currentUrl = new URL(currentUrlStr);
        } catch (err) {
            return false;
        }

        if (url.protocol !== 'http:' && url.protocol !== 'https:') {
            return false;
        }
        if (url.origin !== baseOrigin) {
            return false;
        }
        if (url.pathname === currentUrl.pathname && url.search === currentUrl.search) {
            return false;
        }

        for (let i = 0; i < BLOCKED_PREFIXES.length; i++) {
            const prefix = BLOCKED_PREFIXES[i];
            if (url.pathname === prefix || url.pathname.startsWith(prefix + '/')) {
                return false;
            }
        }

        return true;
    }

    function isPrefetchableUrl(href, options) {
        const opts = options || {};
        if (opts.allowPrefetch !== true) {
            return false;
        }
        return isNavigableInternalUrl(href, opts);
    }

    function isPjaxEligibleUrl(href, options) {
        const opts = options || {};
        if (opts.noPjax) {
            return false;
        }
        if (!isNavigableInternalUrl(href, opts)) {
            return false;
        }

        const baseOrigin = opts.origin || (typeof window !== 'undefined' ? window.location.origin : 'http://olara.test');
        const currentUrlStr = opts.currentHref || (typeof window !== 'undefined' ? window.location.href : baseOrigin + '/');

        let url;
        let currentUrl;
        try {
            url = new URL(href.trim(), currentUrlStr);
            currentUrl = new URL(currentUrlStr);
        } catch (err) {
            return false;
        }

        if (NON_PJAX_EXACT.indexOf(currentUrl.pathname) !== -1 || NON_PJAX_EXACT.indexOf(url.pathname) !== -1) {
            return false;
        }

        for (let i = 0; i < NON_PJAX_PREFIXES.length; i++) {
            const p = NON_PJAX_PREFIXES[i];
            if (currentUrl.pathname.startsWith(p) || url.pathname.startsWith(p)) {
                return false;
            }
        }

        return true;
    }

    function ensureMidtransSnapLoader() {
        if (typeof window === 'undefined' || typeof document === 'undefined') {
            return;
        }
        let snapLoadPromise = null;

        window.olaraLoadSnap = function (explicitSrc, explicitKey) {
            if (window.snap && typeof window.snap.pay === 'function') {
                return Promise.resolve(window.snap);
            }
            if (snapLoadPromise) {
                return snapLoadPromise;
            }

            const existing = document.querySelector('script[src*="snap.js"]');
            const metaSrc = document.querySelector('meta[name="midtrans-snap-js"]');
            const metaKey = document.querySelector('meta[name="midtrans-client-key"]');
            const src = explicitSrc || (metaSrc && metaSrc.getAttribute('content')) || (existing && existing.getAttribute('src')) || '';
            const clientKey = explicitKey || (metaKey && metaKey.getAttribute('content')) || (existing && existing.getAttribute('data-client-key')) || '';

            if (!src) {
                return Promise.reject(new Error('Midtrans Snap URL missing'));
            }

            snapLoadPromise = new Promise(function (resolve, reject) {
                if (existing) {
                    if (window.snap) {
                        resolve(window.snap);
                        return;
                    }
                    existing.addEventListener('load', function () {
                        resolve(window.snap);
                    });
                    existing.addEventListener('error', function (err) {
                        snapLoadPromise = null;
                        reject(err);
                    });
                    return;
                }

                const script = document.createElement('script');
                script.type = 'text/javascript';
                script.src = src;
                if (clientKey) {
                    script.setAttribute('data-client-key', clientKey);
                }
                script.async = true;
                script.onload = function () {
                    resolve(window.snap);
                };
                script.onerror = function (err) {
                    snapLoadPromise = null;
                    reject(err);
                };
                document.head.appendChild(script);
            });

            return snapLoadPromise;
        };
    }

    function initNavigationEnhancements() {
        if (typeof window === 'undefined' || typeof document === 'undefined') {
            return;
        }
        ensureMidtransSnapLoader();
        if (window.__olaraNavInitialized) {
            return;
        }
        window.__olaraNavInitialized = true;

        const prefetchedLinks = new Set();
        const pjaxCache = new Map();
        const loadedExternalScripts = new Set();
        let hoverTimer = null;
        let activeHoverAnchor = null;
        let lastClickHref = '';
        let lastClickAt = 0;
        let activeController = null;
        let navToken = 0;

        document.querySelectorAll('script[src]').forEach(function (el) {
            if (el.src) {
                loadedExternalScripts.add(el.src);
            }
        });

        function shouldRespectDataSaver() {
            const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
            if (!conn) {
                return false;
            }
            if (conn.saveData) {
                return true;
            }
            return conn.effectiveType === 'slow-2g' || conn.effectiveType === '2g';
        }

        function getAnchorOptions(anchor) {
            return {
                allowPrefetch: anchor.hasAttribute('data-prefetch'),
                noPjax: anchor.hasAttribute('data-no-pjax'),
                hasDownload: anchor.hasAttribute('download'),
                noPrefetch: anchor.hasAttribute('data-no-prefetch'),
                target: anchor.getAttribute('target') || '',
                origin: window.location.origin,
                currentHref: window.location.href,
            };
        }

        function canNavigateAnchor(anchor) {
            if (!anchor || typeof anchor.getAttribute !== 'function') {
                return false;
            }
            return isNavigableInternalUrl(anchor.getAttribute('href'), getAnchorOptions(anchor));
        }

        function canPjaxAnchor(anchor) {
            if (!anchor || typeof anchor.getAttribute !== 'function') {
                return false;
            }
            return isPjaxEligibleUrl(anchor.getAttribute('href'), getAnchorOptions(anchor));
        }

        function canPrefetchAnchor(anchor) {
            if (!anchor || typeof anchor.getAttribute !== 'function') {
                return false;
            }
            return isPrefetchableUrl(anchor.getAttribute('href'), getAnchorOptions(anchor));
        }

        function getOrCreateProgressBar() {
            let bar = document.getElementById('olara-nav-progress');
            if (!bar && document.body) {
                bar = document.createElement('div');
                bar.id = 'olara-nav-progress';
                bar.setAttribute('aria-hidden', 'true');
                document.body.appendChild(bar);
            }
            return bar;
        }

        function showProgressBar() {
            const bar = getOrCreateProgressBar();
            if (!bar) {
                return;
            }
            bar.classList.remove('is-active');
            void bar.offsetWidth;
            bar.classList.add('is-active');
        }

        function resetProgressBar() {
            lastClickHref = '';
            lastClickAt = 0;
            const bar = document.getElementById('olara-nav-progress');
            if (bar) {
                bar.classList.remove('is-active');
            }
        }

        function getCurrentLayout() {
            const meta = document.querySelector('meta[name="olara-layout"]');
            return meta ? meta.getAttribute('content') : '';
        }

        function fetchPjaxDocument(url) {
            const now = Date.now();
            const existing = pjaxCache.get(url);
            if (existing && now - existing.ts < PREFETCH_TTL_MS) {
                return existing.promise;
            }

            if (pjaxCache.size >= MAX_PREFETCHES_PER_PAGE) {
                const oldestKey = pjaxCache.keys().next().value;
                pjaxCache.delete(oldestKey);
            }

            const promise = fetch(url, {
                method: 'GET',
                credentials: 'same-origin',
                headers: {
                    'X-Olara-Pjax': '1',
                    'Accept': 'text/html',
                },
            })
                .then(function (res) {
                    if (!res.ok || res.redirected) {
                        return { fallbackUrl: res.url || url };
                    }
                    const ct = res.headers.get('content-type') || '';
                    if (ct.indexOf('text/html') === -1) {
                        return { fallbackUrl: url };
                    }
                    return res.text().then(function (html) {
                        return { html: html, finalUrl: res.url || url };
                    });
                })
                .catch(function (err) {
                    pjaxCache.delete(url);
                    throw err;
                });

            pjaxCache.set(url, { promise: promise, ts: now });
            return promise;
        }

        function prefetchAnchor(anchor) {
            if (shouldRespectDataSaver()) {
                return;
            }
            const layout = getCurrentLayout();
            if (layout && canPjaxAnchor(anchor) && typeof window.fetch === 'function' && typeof DOMParser === 'function') {
                const resolved = new URL(anchor.getAttribute('href'), window.location.href).href;
                fetchPjaxDocument(resolved).catch(function () {});
                return;
            }
            if (!canPrefetchAnchor(anchor) || prefetchedLinks.size >= MAX_PREFETCHES_PER_PAGE) {
                return;
            }
            const resolved = new URL(anchor.getAttribute('href'), window.location.href).href;
            if (prefetchedLinks.has(resolved)) {
                return;
            }
            prefetchedLinks.add(resolved);

            const link = document.createElement('link');
            link.rel = 'prefetch';
            link.as = 'document';
            link.href = resolved;
            document.head.appendChild(link);
        }

        function loadExternalScript(src, attrs) {
            if (loadedExternalScripts.has(src)) {
                return Promise.resolve();
            }
            return new Promise(function (resolve, reject) {
                const s = document.createElement('script');
                s.src = src;
                if (attrs) {
                    for (let i = 0; i < attrs.length; i++) {
                        const a = attrs[i];
                        if (a.name !== 'src' && a.name !== 'defer') {
                            s.setAttribute(a.name, a.value);
                        }
                    }
                }
                s.onload = function () {
                    loadedExternalScripts.add(src);
                    resolve();
                };
                s.onerror = reject;
                document.head.appendChild(s);
            });
        }

        function executeScriptNodes(nodes) {
            let chain = Promise.resolve();
            for (let i = 0; i < nodes.length; i++) {
                (function (oldScript) {
                    chain = chain.then(function () {
                        if (oldScript.src) {
                            return loadExternalScript(oldScript.src, oldScript.attributes);
                        }
                        const code = oldScript.textContent || '';
                        if (code.trim() !== '') {
                            const newScript = document.createElement('script');
                            newScript.textContent = code;
                            document.body.appendChild(newScript);
                            document.body.removeChild(newScript);
                        }
                    });
                })(nodes[i]);
            }
            return chain;
        }

        function syncStylesheets(doc) {
            const links = doc.querySelectorAll('head link[rel="stylesheet"]');
            links.forEach(function (link) {
                const href = link.getAttribute('href');
                if (!href) {
                    return;
                }
                const absHref = new URL(href, window.location.origin).href;
                let exists = false;
                document.head.querySelectorAll('link[rel="stylesheet"]').forEach(function (cur) {
                    if (cur.href === absHref) {
                        exists = true;
                    }
                });
                if (!exists) {
                    const clone = link.cloneNode(true);
                    document.head.appendChild(clone);
                }
            });
        }

        function syncShellFromDoc(doc) {
            const nextPts = doc.getElementById('navbar-eco-points');
            const curPts = document.getElementById('navbar-eco-points');
            if (nextPts && curPts) {
                curPts.innerHTML = nextPts.innerHTML;
            }

            const nextSidebar = doc.getElementById('drawer-navigation');
            const curSidebar = document.getElementById('drawer-navigation');
            if (nextSidebar && curSidebar) {
                const nextLinks = nextSidebar.querySelectorAll('a[href]');
                const curLinks = curSidebar.querySelectorAll('a[href]');
                if (nextLinks.length === curLinks.length) {
                    for (let i = 0; i < curLinks.length; i++) {
                        curLinks[i].className = nextLinks[i].className;
                        const curIcon = curLinks[i].querySelector('svg[data-lucide], i[data-lucide]');
                        const nextIcon = nextLinks[i].querySelector('i[data-lucide]');
                        if (curIcon && nextIcon) {
                            curIcon.setAttribute('class', nextIcon.getAttribute('class') || '');
                        }
                    }
                }
            }

            const nextPublicNav = doc.querySelector('header nav');
            const curPublicNav = document.querySelector('header nav');
            if (nextPublicNav && curPublicNav) {
                const nextLinks = nextPublicNav.querySelectorAll('a[href]');
                const curLinks = curPublicNav.querySelectorAll('a[href]');
                if (nextLinks.length === curLinks.length) {
                    for (let i = 0; i < curLinks.length; i++) {
                        curLinks[i].className = nextLinks[i].className;
                    }
                }
            }

            const nextSnapMeta = doc.querySelector('meta[name="midtrans-snap-js"]');
            const curSnapMeta = document.querySelector('meta[name="midtrans-snap-js"]');
            if (nextSnapMeta && !curSnapMeta) {
                document.head.appendChild(nextSnapMeta.cloneNode(true));
            }
            const nextKeyMeta = doc.querySelector('meta[name="midtrans-client-key"]');
            const curKeyMeta = document.querySelector('meta[name="midtrans-client-key"]');
            if (nextKeyMeta && !curKeyMeta) {
                document.head.appendChild(nextKeyMeta.cloneNode(true));
            }
        }

        function navigateViaPjax(targetUrl, pushState) {
            const currentLayout = getCurrentLayout();
            const mainId = currentLayout === 'app' ? 'main-content' : 'public-main-content';
            const curMain = document.getElementById(mainId);
            if (!currentLayout || !curMain || typeof DOMParser === 'undefined') {
                window.location.href = targetUrl;
                return;
            }

            const myToken = ++navToken;
            showProgressBar();

            if (activeController && typeof activeController.abort === 'function') {
                activeController.abort();
            }
            activeController = null;

            fetchPjaxDocument(targetUrl)
                .then(function (result) {
                    if (myToken !== navToken) {
                        return;
                    }
                    if (!result || result.fallbackUrl || !result.html) {
                        window.location.href = (result && result.fallbackUrl) || targetUrl;
                        return;
                    }

                    const parser = new DOMParser();
                    const doc = parser.parseFromString(result.html, 'text/html');
                    const nextLayoutMeta = doc.querySelector('meta[name="olara-layout"]');
                    const nextLayout = nextLayoutMeta ? nextLayoutMeta.getAttribute('content') : '';
                    const nextMain = doc.getElementById(mainId);

                    if (nextLayout !== currentLayout || !nextMain) {
                        window.location.href = targetUrl;
                        return;
                    }

                    syncStylesheets(doc);
                    document.title = doc.title || document.title;

                    const inlineScripts = Array.from(nextMain.querySelectorAll('script'));
                    inlineScripts.forEach(function (s) {
                        s.parentNode.removeChild(s);
                    });

                    curMain.innerHTML = nextMain.innerHTML;
                    syncShellFromDoc(doc);

                    const nextPageScriptsWrap = doc.getElementById('olara-page-scripts');
                    const curPageScriptsWrap = document.getElementById('olara-page-scripts');
                    const pushedScripts = nextPageScriptsWrap ? Array.from(nextPageScriptsWrap.querySelectorAll('script')) : [];
                    if (curPageScriptsWrap) {
                        curPageScriptsWrap.innerHTML = '';
                    }

                    if (typeof window.closeMobileSidebar === 'function') {
                        window.closeMobileSidebar();
                    }
                    if (typeof window.closeLandingMobileMenu === 'function') {
                        window.closeLandingMobileMenu();
                    }

                    if (pushState) {
                        history.pushState({ olaraPjax: true, url: targetUrl }, '', targetUrl);
                    }

                    if (window.lucide && typeof window.lucide.createIcons === 'function') {
                        window.lucide.createIcons({ root: curMain });
                    }
                    if (typeof window.initFlowbite === 'function') {
                        window.initFlowbite();
                    }

                    const targetObj = new URL(targetUrl, window.location.origin);
                    if (targetObj.hash) {
                        const hashTarget = document.getElementById(targetObj.hash.slice(1));
                        if (hashTarget) {
                            hashTarget.scrollIntoView();
                        } else {
                            window.scrollTo(0, 0);
                        }
                    } else {
                        window.scrollTo(0, 0);
                    }

                    return executeScriptNodes(inlineScripts.concat(pushedScripts)).then(function () {
                        if (myToken !== navToken) {
                            return;
                        }
                        resetProgressBar();
                        window.dispatchEvent(new CustomEvent('olara:navigated', { detail: { url: targetUrl } }));
                    });
                })
                .catch(function () {
                    if (myToken === navToken) {
                        window.location.href = targetUrl;
                    }
                });
        }

        document.addEventListener(
            'pointerenter',
            function (event) {
                const target = event.target;
                if (!target || typeof target.closest !== 'function') {
                    return;
                }
                const anchor = target.closest('a[href]');
                if (!anchor || anchor === activeHoverAnchor) {
                    return;
                }
                if (!canPjaxAnchor(anchor) && !canPrefetchAnchor(anchor)) {
                    return;
                }
                activeHoverAnchor = anchor;
                if (hoverTimer) {
                    clearTimeout(hoverTimer);
                }
                hoverTimer = setTimeout(function () {
                    hoverTimer = null;
                    prefetchAnchor(anchor);
                }, 40);
            },
            true
        );

        document.addEventListener(
            'pointerleave',
            function (event) {
                if (activeHoverAnchor && event.target === activeHoverAnchor) {
                    if (hoverTimer) {
                        clearTimeout(hoverTimer);
                        hoverTimer = null;
                    }
                    activeHoverAnchor = null;
                }
            },
            true
        );

        document.addEventListener(
            'pointerdown',
            function (event) {
                const target = event.target;
                if (!target || typeof target.closest !== 'function') {
                    return;
                }
                const anchor = target.closest('a[href]');
                if (anchor && (canPjaxAnchor(anchor) || canPrefetchAnchor(anchor))) {
                    prefetchAnchor(anchor);
                }
            },
            { passive: true }
        );

        document.addEventListener(
            'touchstart',
            function (event) {
                const target = event.target;
                if (!target || typeof target.closest !== 'function') {
                    return;
                }
                const anchor = target.closest('a[href]');
                if (anchor && (canPjaxAnchor(anchor) || canPrefetchAnchor(anchor))) {
                    prefetchAnchor(anchor);
                }
            },
            { passive: true }
        );

        document.addEventListener('submit', function () {
            pjaxCache.clear();
        });

        document.addEventListener('click', function (event) {
            if (event.defaultPrevented || event.button !== 0) {
                return;
            }
            if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
                return;
            }
            const target = event.target;
            if (!target || typeof target.closest !== 'function') {
                return;
            }
            const anchor = target.closest('a[href]');
            if (!anchor || !canNavigateAnchor(anchor)) {
                return;
            }

            const resolved = new URL(anchor.getAttribute('href'), window.location.href).href;
            const now = Date.now();
            if (resolved === lastClickHref && now - lastClickAt < DUPLICATE_CLICK_WINDOW_MS) {
                event.preventDefault();
                return;
            }
            lastClickHref = resolved;
            lastClickAt = now;

            if (canPjaxAnchor(anchor) && getCurrentLayout() !== '' && typeof window.fetch === 'function') {
                event.preventDefault();
                navigateViaPjax(resolved, true);
                return;
            }

            showProgressBar();
        });

        window.addEventListener('popstate', function () {
            const layout = getCurrentLayout();
            if (!layout) {
                window.location.reload();
                return;
            }
            if (isPjaxEligibleUrl(window.location.href, { origin: window.location.origin, currentHref: window.location.origin + '/__popstate__' })) {
                navigateViaPjax(window.location.href, false);
            } else {
                window.location.reload();
            }
        });

        window.addEventListener('pageshow', resetProgressBar);
    }

    if (typeof document !== 'undefined') {
        ensureMidtransSnapLoader();
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', initNavigationEnhancements);
        } else {
            initNavigationEnhancements();
        }
    }

    return {
        isNavigableInternalUrl: isNavigableInternalUrl,
        isPrefetchableUrl: isPrefetchableUrl,
        isPjaxEligibleUrl: isPjaxEligibleUrl,
        initNavigationEnhancements: initNavigationEnhancements,
    };
});
