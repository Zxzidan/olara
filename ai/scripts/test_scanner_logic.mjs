import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const scannerSource = fs.readFileSync(path.resolve(process.cwd(), 'public/js/olara-scanner.js'), 'utf-8');
const sandbox = { module: { exports: {} }, exports: {} };
vm.runInNewContext(scannerSource, sandbox);
const scanner = sandbox.module.exports;

const metadataPath = path.resolve(process.cwd(), 'public/models/olara-waste-model/metadata.json');
const metadata = JSON.parse(fs.readFileSync(metadataPath, 'utf-8'));

test('temperature scaling sharpens distribution and preserves sum to 1', () => {
    const raw = [0.65, 0.15, 0.05, 0.05, 0.04, 0.03, 0.03];
    const scaled = scanner.applyTemperatureScaling(raw, 0.8623);
    const sum = scaled.reduce((a, b) => a + b, 0);
    assert.ok(Math.abs(sum - 1.0) < 1e-6);
    assert.ok(scaled[0] > raw[0], 'T < 1 should sharpen the top probability');
});

test('confidence tier classification honors 0.70 and 0.45 thresholds', () => {
    assert.equal(scanner.classifyConfidenceTier(0.70), 'high');
    assert.equal(scanner.classifyConfidenceTier(0.85), 'high');
    assert.equal(scanner.classifyConfidenceTier(0.699), 'medium');
    assert.equal(scanner.classifyConfidenceTier(0.45), 'medium');
    assert.equal(scanner.classifyConfidenceTier(0.449), 'low');
});

test('direct class cardboard auto-selects ID 1 at high confidence', () => {
    const probs = [0.82, 0.03, 0.03, 0.03, 0.03, 0.03, 0.03];
    const res = scanner.resolveCanonicalClassMapping(probs, metadata, { high: 0.70, medium: 0.45 });
    assert.equal(res.decision, 'high_direct');
    assert.equal(res.autoSelectedOfficialId, 1);
    assert.equal(res.requiresUserConfirmation, false);
});

test('hierarchical class plastic requires sub-material confirmation without auto-selecting', () => {
    // index 5 = plastic
    const probs = [0.02, 0.02, 0.02, 0.02, 0.02, 0.88, 0.02];
    const res = scanner.resolveCanonicalClassMapping(probs, metadata, { high: 0.70, medium: 0.45 });
    assert.equal(res.decision, 'high_hierarchical_confirm');
    assert.equal(res.autoSelectedOfficialId, null);
    assert.equal(res.requiresUserConfirmation, true);
    assert.deepEqual(res.candidateOfficialIds, [13, 19, 14, 17, 30]);
});

test('low confidence (< 0.45) triggers abstain without candidate fabrication', () => {
    const probs = [0.30, 0.25, 0.15, 0.10, 0.10, 0.05, 0.05];
    const res = scanner.resolveCanonicalClassMapping(probs, metadata, { high: 0.70, medium: 0.45 });
    assert.equal(res.decision, 'abstain');
    assert.equal(res.autoSelectedOfficialId, null);
    assert.equal(res.candidateOfficialIds.length, 0);
});

test('upload magic-byte guard accepts valid JPEG/PNG/WebP and rejects spoofed or oversized files', () => {
    const jpegHeader = new Uint8Array([0xFF, 0xD8, 0xFF, 0xE0, 0, 0, 0, 0, 0, 0, 0, 0]);
    assert.equal(scanner.validateImageFileHeader(jpegHeader, 'image/jpeg', 'foto.jpg', 5000).valid, true);

    const pngHeader = new Uint8Array([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0, 0, 0, 0]);
    assert.equal(scanner.validateImageFileHeader(pngHeader, 'image/png', 'foto.png', 5000).valid, true);

    const webpHeader = new Uint8Array([0x52, 0x49, 0x46, 0x46, 0, 0, 0, 0, 0x57, 0x45, 0x42, 0x50]);
    assert.equal(scanner.validateImageFileHeader(webpHeader, 'image/webp', 'foto.webp', 5000).valid, true);

    const fakeTxtAsJpg = new Uint8Array([0x3C, 0x73, 0x63, 0x72, 0x69, 0x70, 0x74, 0x3E, 0, 0, 0, 0]);
    assert.equal(scanner.validateImageFileHeader(fakeTxtAsJpg, 'image/jpeg', 'payload.jpg', 5000).valid, false);

    assert.equal(scanner.validateImageFileHeader(jpegHeader, 'image/jpeg', 'huge.jpg', 20 * 1024 * 1024).valid, false);
});

test('COCO-SSD box filter drops person, tiny boxes, and full-frame boxes', () => {
    const dets = [
        { class: 'person', score: 0.92, bbox: [10, 10, 300, 300] },
        { class: 'bottle', score: 0.85, bbox: [100, 100, 120, 200] },
        { class: 'cup', score: 0.70, bbox: [10, 10, 10, 10] }, // too tiny
        { class: 'book', score: 0.80, bbox: [0, 0, 640, 480] }, // >95% frame
    ];
    const filtered = scanner.filterCocoBoxes(dets, 640, 480);
    assert.equal(filtered.length, 1);
    assert.equal(filtered[0].class, 'bottle');
});

test('non-waste dominance detector flags large foreground person or laptop', () => {
    const res = scanner.detectNonWasteDominance(
        [{ class: 'person', score: 0.91, bbox: [50, 20, 350, 400] }],
        640,
        480
    );
    assert.equal(res.hasNonWasteWarning, true);
    assert.equal(res.dominantClass, 'person');
});
