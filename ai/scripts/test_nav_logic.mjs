import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const navSource = fs.readFileSync(path.resolve(process.cwd(), 'public/js/olara-nav.js'), 'utf-8');
const sandbox = { module: { exports: {} }, exports: {}, URL };
vm.runInNewContext(navSource, sandbox);
const OlaraNav = sandbox.module.exports;

const baseOpts = {
    origin: 'http://olara.test',
    currentHref: 'http://olara.test/dashboard',
};

test('isNavigableInternalUrl allows safe internal same-origin links', () => {
    assert.equal(OlaraNav.isNavigableInternalUrl('/scan', baseOpts), true);
    assert.equal(OlaraNav.isNavigableInternalUrl('http://olara.test/marketplace?category=Plastik', baseOpts), true);
    assert.equal(OlaraNav.isNavigableInternalUrl('/scan', { ...baseOpts, target: '_self' }), true);
});

test('isNavigableInternalUrl rejects logout, demo-login, external, hash, download, and _blank URLs', () => {
    assert.equal(OlaraNav.isNavigableInternalUrl('/logout', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('http://olara.test/logout/confirm', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('/demo-login', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('https://google.com', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('#fitur', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('javascript:void(0)', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('mailto:halo@olara.id', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('/dashboard', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('', baseOpts), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('/scan', { ...baseOpts, hasDownload: true }), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('/scan', { ...baseOpts, noPrefetch: true }), false);
    assert.equal(OlaraNav.isNavigableInternalUrl('/scan', { ...baseOpts, target: '_blank' }), false);
});

test('isPrefetchableUrl disables speculative SSR prefetch by default and permits explicit data-prefetch opt-in', () => {
    assert.equal(OlaraNav.isPrefetchableUrl('/scan', baseOpts), false);
    assert.equal(OlaraNav.isPrefetchableUrl('/scan', { ...baseOpts, allowPrefetch: false }), false);
    assert.equal(OlaraNav.isPrefetchableUrl('/scan', { ...baseOpts, allowPrefetch: true }), true);
    assert.equal(OlaraNav.isPrefetchableUrl('/logout', { ...baseOpts, allowPrefetch: true }), false);
    assert.equal(OlaraNav.isPrefetchableUrl('https://google.com', { ...baseOpts, allowPrefetch: true }), false);
});
