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
    const MAX_PREFETCHES_PER_PAGE = 8;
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

    function initNavigationEnhancements() {
        if (typeof window === 'undefined' || typeof document === 'undefined') {
            return;
        }
        if (window.__olaraNavInitialized) {
            return;
        }
        window.__olaraNavInitialized = true;

        const prefetchedUrls = new Set();
        let hoverTimer = null;
        let activeHoverAnchor = null;
        let lastClickHref = '';
        let lastClickAt = 0;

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

        function canPrefetchAnchor(anchor) {
            if (!anchor || typeof anchor.getAttribute !== 'function') {
                return false;
            }
            return isPrefetchableUrl(anchor.getAttribute('href'), getAnchorOptions(anchor));
        }

        function prefetchAnchor(anchor) {
            if (shouldRespectDataSaver() || prefetchedUrls.size >= MAX_PREFETCHES_PER_PAGE) {
                return;
            }
            if (!canPrefetchAnchor(anchor)) {
                return;
            }
            const resolved = new URL(anchor.getAttribute('href'), window.location.href).href;
            if (prefetchedUrls.has(resolved)) {
                return;
            }
            prefetchedUrls.add(resolved);

            const link = document.createElement('link');
            link.rel = 'prefetch';
            link.as = 'document';
            link.href = resolved;
            document.head.appendChild(link);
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

        document.addEventListener(
            'pointerenter',
            function (event) {
                const target = event.target;
                if (!target || typeof target.closest !== 'function') {
                    return;
                }
                const anchor = target.closest('a[href][data-prefetch]');
                if (!anchor || anchor === activeHoverAnchor) {
                    return;
                }
                if (!canPrefetchAnchor(anchor)) {
                    return;
                }
                activeHoverAnchor = anchor;
                if (hoverTimer) {
                    clearTimeout(hoverTimer);
                }
                hoverTimer = setTimeout(function () {
                    hoverTimer = null;
                    prefetchAnchor(anchor);
                }, 65);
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
                const anchor = target.closest('a[href][data-prefetch]');
                if (anchor) {
                    prefetchAnchor(anchor);
                }
            },
            { passive: true }
        );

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
            showProgressBar();
        });

        window.addEventListener('pageshow', resetProgressBar);
    }

    if (typeof document !== 'undefined') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', initNavigationEnhancements);
        } else {
            initNavigationEnhancements();
        }
    }

    return {
        isNavigableInternalUrl: isNavigableInternalUrl,
        isPrefetchableUrl: isPrefetchableUrl,
        initNavigationEnhancements: initNavigationEnhancements,
    };
});
