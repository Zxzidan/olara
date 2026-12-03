"""Phase 9C: Empirical Benchmark — Direct Full-Frame vs COCO-SSD Crop Strategies.

Evaluates on real browser WebGL (@tensorflow/tfjs@4.22.0 + @tensorflow-models/coco-ssd@2.2.3
+ /public/models/olara-waste-model/model.json):
  - Clean single-object test split: 5 per class x 7 classes = 35 images
  - Synthetic dark-background single-object scenes (object scaled 55% on dark background): 14 images
  - Synthetic 2x2 multi-object collages (4 distinct waste classes per image): 10 collages
  - Unsupported OOD holdout (ood_textile_trash): 10 images

Compares:
  A. full_frame: Direct classification on full image.
  B. coco_primary_crop: Crop top valid COCO-SSD box (excluding living/large furniture classes,
     area < 5% or > 95% of frame); fallback to full frame if 0 valid boxes.
  C. hybrid_multi_crop: Full-frame primary on single/clean views, plus per-object COCO-SSD
     crop classification when >= 2 valid boxes exist (multi-object detection).

Outputs:
  ai/evaluation/coco_crop_benchmark.json
"""

from __future__ import annotations

import functools
import http.server
import json
import socketserver
import threading
from pathlib import Path


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def build_benchmark_cases(repo_root: Path, class_names: list[str]) -> dict:
    test_dir = repo_root / "ai" / "datasets" / "processed" / "test"
    ood_dir = repo_root / "ai" / "datasets" / "processed" / "ood_textile_trash"

    per_class = {}
    clean_cases = []
    for cls in class_names:
        paths = sorted((test_dir / cls).glob("*.jpg"))[:5]
        per_class[cls] = ["/" + str(p.relative_to(repo_root)).replace("\\", "/") for p in paths]
        for rel in per_class[cls]:
            clean_cases.append({"bucket": "clean_test", "expected_classes": [cls], "srcs": [rel]})

    dark_cases = []
    for cls in class_names:
        for rel in per_class[cls][:2]:
            dark_cases.append({"bucket": "dark_background", "expected_classes": [cls], "srcs": [rel]})

    collage_cases = []
    # Deterministic 10 collages of 4 distinct classes each
    n_cls = len(class_names)
    for i in range(10):
        chosen_classes = [class_names[(i + k) % n_cls] for k in range(4)]
        srcs = [per_class[c][i % len(per_class[c])] for c in chosen_classes]
        collage_cases.append({
            "bucket": "multi_object_collage",
            "expected_classes": chosen_classes,
            "srcs": srcs,
        })

    ood_cases = []
    for p in sorted(ood_dir.glob("*.jpg"))[:10]:
        ood_cases.append({
            "bucket": "ood_textile",
            "expected_classes": ["OOD_textile_trash"],
            "srcs": ["/" + str(p.relative_to(repo_root)).replace("\\", "/")],
        })

    return {
        "clean_test": clean_cases,
        "dark_background": dark_cases,
        "multi_object_collage": collage_cases,
        "ood_textile": ood_cases,
    }


def main() -> None:
    from playwright.sync_api import sync_playwright

    repo_root = Path(__file__).resolve().parents[2]
    meta = json.loads((repo_root / "public" / "models" / "olara-waste-model" / "metadata.json").read_text(encoding="utf-8"))
    class_names = [c["canonical_class"] for c in meta["classes"]]
    cases = build_benchmark_cases(repo_root, class_names)

    harness_path = repo_root / "ai" / "evaluation" / "_coco_benchmark_harness.html"
    harness_html = """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>OLARA COCO-SSD Crop Benchmark</title>
  <script src="https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@tensorflow-models/coco-ssd@2.2.3/dist/coco-ssd.min.js"></script>
</head>
<body>
<script>
const EXCLUDED_COCO_CLASSES = new Set([
  'person', 'cat', 'dog', 'bird', 'horse', 'sheep', 'cow', 'elephant',
  'bear', 'zebra', 'giraffe', 'couch', 'bed', 'dining table', 'toilet'
]);
const RECYCLABLE_CANONICAL = new Set(['cardboard', 'glass', 'metal', 'paper', 'plastic']);
const HIGH_TH = 0.70;
const MED_TH = 0.45;

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = src;
  });
}

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

function calibrateProbs(rawProbs, T) {
  const logits = rawProbs.map(p => Math.log(Math.max(p, 1e-12)) / T);
  const maxL = Math.max(...logits);
  const exps = logits.map(l => Math.exp(l - maxL));
  const sumE = exps.reduce((a, b) => a + b, 0);
  return exps.map(e => e / sumE);
}

function classifyCanvas(model, canvas, inputH, inputW, T, classNames) {
  const t0 = performance.now();
  const rawProbs = tf.tidy(() => {
    const raw = tf.browser.fromPixels(canvas);
    const resized = tf.image.resizeBilinear(raw, [inputH, inputW]);
    const norm = resized.toFloat().div(127.5).sub(1.0).expandDims(0);
    const out = model.predict(norm);
    return Array.from(out.dataSync());
  });
  const inferMs = performance.now() - t0;
  const calProbs = calibrateProbs(rawProbs, T);
  const maxP = Math.max(...calProbs);
  const topIdx = calProbs.indexOf(maxP);
  const tier = maxP >= HIGH_TH ? 'high' : (maxP >= MED_TH ? 'medium' : 'low');
  return {
    topClass: classNames[topIdx],
    confidence: maxP,
    tier,
    inferMs,
  };
}

function filterValidBoxes(dets, imgW, imgH) {
  const frameArea = imgW * imgH;
  return (dets || [])
    .filter(d => {
      if (!d || !d.bbox || d.score < 0.35) return false;
      if (EXCLUDED_COCO_CLASSES.has(String(d.class || '').toLowerCase())) return false;
      const [, , bw, bh] = d.bbox;
      const areaRatio = (bw * bh) / frameArea;
      return bw >= 24 && bh >= 24 && areaRatio >= 0.05 && areaRatio <= 0.95;
    })
    .sort((a, b) => b.score - a.score);
}

function cropBoxCanvas(srcCanvas, bbox, padRatio = 0.08) {
  const [bx, by, bw, bh] = bbox;
  const padX = bw * padRatio;
  const padY = bh * padRatio;
  const x = Math.max(0, Math.floor(bx - padX));
  const y = Math.max(0, Math.floor(by - padY));
  const x2 = Math.min(srcCanvas.width, Math.ceil(bx + bw + padX));
  const y2 = Math.min(srcCanvas.height, Math.ceil(by + bh + padY));
  const cw = Math.max(1, x2 - x);
  const ch = Math.max(1, y2 - y);
  const out = makeCanvas(cw, ch);
  out.getContext('2d').drawImage(srcCanvas, x, y, cw, ch, 0, 0, cw, ch);
  return out;
}

window.runCocoCropBenchmark = async function(cases) {
  const metaRes = await fetch('/public/models/olara-waste-model/metadata.json');
  const meta = await metaRes.json();
  const classNames = meta.classes.map(c => c.canonical_class);
  const [ , inputH, inputW ] = meta.input_shape;
  const T = meta.calibration.temperature;

  const wasteModel = await tf.loadGraphModel('/public/models/olara-waste-model/model.json');
  const cocoModel = await cocoSsd.load({ base: 'mobilenet_v2' });

  // Warmup
  const dummy = tf.zeros(meta.input_shape);
  const wOut = wasteModel.predict(dummy);
  await wOut.data();
  tf.dispose([dummy, wOut]);

  const summary = {};
  for (const [bucket, items] of Object.entries(cases)) {
    const bucketRecords = [];
    for (const item of items) {
      let canvas;
      if (bucket === 'dark_background') {
        const img = await loadImage(item.srcs[0]);
        canvas = makeCanvas(384, 384);
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#121518';
        ctx.fillRect(0, 0, 384, 384);
        const size = 210;
        const off = (384 - size) / 2;
        ctx.drawImage(img, off, off, size, size);
      } else if (bucket === 'multi_object_collage') {
        canvas = makeCanvas(448, 448);
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#E5E7EB';
        ctx.fillRect(0, 0, 448, 448);
        const coords = [[8, 8], [228, 8], [8, 228], [228, 228]];
        for (let k = 0; k < 4; k++) {
          const im = await loadImage(item.srcs[k]);
          ctx.drawImage(im, coords[k][0], coords[k][1], 212, 212);
        }
      } else {
        const img = await loadImage(item.srcs[0]);
        canvas = makeCanvas(img.naturalWidth || 224, img.naturalHeight || 224);
        canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
      }

      // Strategy A: Full frame
      const stratA = classifyCanvas(wasteModel, canvas, inputH, inputW, T, classNames);

      // Run COCO-SSD once
      const tCoco0 = performance.now();
      const rawDets = await cocoModel.detect(canvas);
      const cocoMs = performance.now() - tCoco0;
      const validBoxes = filterValidBoxes(rawDets, canvas.width, canvas.height);

      // Strategy B: Primary COCO bbox crop (fallback to full frame)
      let stratB = stratA;
      let usedCropB = false;
      if (validBoxes.length > 0) {
        const cropCanvas = cropBoxCanvas(canvas, validBoxes[0].bbox);
        stratB = classifyCanvas(wasteModel, cropCanvas, inputH, inputW, T, classNames);
        usedCropB = true;
      }

      // Strategy C: Full-frame primary on single/unboxed frames; per-box crops when >= 2 boxes
      let stratCClasses = [stratA.topClass];
      let stratCPrimary = stratA;
      if (validBoxes.length >= 2) {
        const cropPreds = validBoxes.slice(0, 4).map(b => {
          const c = cropBoxCanvas(canvas, b.bbox);
          return classifyCanvas(wasteModel, c, inputH, inputW, T, classNames);
        });
        cropPreds.sort((a, b) => b.confidence - a.confidence);
        stratCClasses = Array.from(new Set(cropPreds.map(p => p.topClass)));
        stratCPrimary = cropPreds[0];
      }

      const expSet = new Set(item.expected_classes);
      bucketRecords.push({
        expected_classes: item.expected_classes,
        raw_coco_boxes: rawDets.length,
        valid_coco_boxes: validBoxes.length,
        coco_classes: validBoxes.map(b => b.class),
        coco_ms: cocoMs,
        a_correct: expSet.has(stratA.topClass),
        a_high: stratA.tier === 'high',
        a_ood_false_recyclable: RECYCLABLE_CANONICAL.has(stratA.topClass) && stratA.tier === 'high',
        a_ms: stratA.inferMs,
        b_used_crop: usedCropB,
        b_correct: expSet.has(stratB.topClass),
        b_high: stratB.tier === 'high',
        b_ood_false_recyclable: RECYCLABLE_CANONICAL.has(stratB.topClass) && stratB.tier === 'high',
        b_ms: cocoMs + stratB.inferMs,
        c_any_match: stratCClasses.some(c => expSet.has(c)),
        c_top1_correct: expSet.has(stratCPrimary.topClass),
        c_recall_fraction: item.expected_classes.filter(c => stratCClasses.includes(c)).length / item.expected_classes.length,
        c_ood_false_recyclable: RECYCLABLE_CANONICAL.has(stratCPrimary.topClass) && stratCPrimary.tier === 'high',
        c_ms: cocoMs + (validBoxes.length >= 2 ? validBoxes.slice(0, 4).length * stratCPrimary.inferMs : stratA.inferMs),
      });
    }

    const n = bucketRecords.length || 1;
    const mean = arr => Math.round(10000 * arr.reduce((a, b) => a + b, 0) / n) / 100;
    const avgMs = key => Math.round(100 * bucketRecords.reduce((a, r) => a + r[key], 0) / n) / 100;
    summary[bucket] = {
      count: bucketRecords.length,
      valid_bbox_hit_rate_pct: Math.round(10000 * bucketRecords.filter(r => r.valid_coco_boxes > 0).length / n) / 100,
      multi_bbox_hit_rate_pct: Math.round(10000 * bucketRecords.filter(r => r.valid_coco_boxes >= 2).length / n) / 100,
      avg_coco_ms: avgMs('coco_ms'),
      strategy_a_full_frame: {
        accuracy_or_any_match_pct: mean(bucketRecords.map(r => r.a_correct ? 1 : 0)),
        high_conf_rate_pct: mean(bucketRecords.map(r => r.a_high ? 1 : 0)),
        ood_false_recyclable_pct: bucket === 'ood_textile' ? mean(bucketRecords.map(r => r.a_ood_false_recyclable ? 1 : 0)) : null,
        avg_total_ms: avgMs('a_ms'),
      },
      strategy_b_coco_primary_crop: {
        used_crop_pct: mean(bucketRecords.map(r => r.b_used_crop ? 1 : 0)),
        accuracy_or_any_match_pct: mean(bucketRecords.map(r => r.b_correct ? 1 : 0)),
        high_conf_rate_pct: mean(bucketRecords.map(r => r.b_high ? 1 : 0)),
        ood_false_recyclable_pct: bucket === 'ood_textile' ? mean(bucketRecords.map(r => r.b_ood_false_recyclable ? 1 : 0)) : null,
        avg_total_ms: avgMs('b_ms'),
      },
      strategy_c_hybrid_multi_crop: {
        any_match_pct: mean(bucketRecords.map(r => r.c_any_match ? 1 : 0)),
        top1_accuracy_pct: mean(bucketRecords.map(r => r.c_top1_correct ? 1 : 0)),
        multi_object_recall_pct: mean(bucketRecords.map(r => r.c_recall_fraction)),
        ood_false_recyclable_pct: bucket === 'ood_textile' ? mean(bucketRecords.map(r => r.c_ood_false_recyclable ? 1 : 0)) : null,
        avg_total_ms: avgMs('c_ms'),
      },
    };
  }
  return { backend: tf.getBackend(), summary };
};
</script>
</body>
</html>
"""
    harness_path.write_text(harness_html, encoding="utf-8")

    handler = functools.partial(QuietHandler, directory=str(repo_root))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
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
                    raise RuntimeError("No Chromium/Chrome/Edge browser executable available.")
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{port}/ai/evaluation/_coco_benchmark_harness.html", wait_until="networkidle")
                result = page.evaluate("cases => window.runCocoCropBenchmark(cases)", cases)
                browser.close()
        finally:
            httpd.shutdown()

    if harness_path.exists():
        harness_path.unlink()

    out_path = repo_root / "ai" / "evaluation" / "coco_crop_benchmark.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
