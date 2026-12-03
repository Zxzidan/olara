"""Step I2: Real Headless Chromium TensorFlow.js vs Python TensorFlow Parity Test.

Verifies:
  - Browser loads public/models/olara-waste-model/model.json via @tensorflow/tfjs@4.22.0
  - Runs inference on 14 held-out test images (2 per class) + 4 OOD Textile Trash images
  - Compares browser TFJS raw probabilities & temperature-scaled predictions against Python TF
  - Records browser model load time and per-image inference latency
  - Outputs ai/evaluation/browser_parity.json
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path


def select_sample_images(repo_root: Path, class_names: list[str]) -> list[dict]:
    test_dir = repo_root / "ai" / "datasets" / "processed" / "test"
    ood_dir = repo_root / "ai" / "datasets" / "processed" / "ood_textile_trash"
    samples = []
    for cls in class_names:
        paths = sorted((test_dir / cls).glob("*.jpg"))[:2]
        for p in paths:
            samples.append({
                "expected_class": cls,
                "is_ood": False,
                "rel_path": "/" + str(p.relative_to(repo_root)).replace("\\", "/"),
                "abs_path": str(p),
            })
    for p in sorted(ood_dir.glob("*.jpg"))[:4]:
        samples.append({
            "expected_class": "OOD_textile_trash",
            "is_ood": True,
            "rel_path": "/" + str(p.relative_to(repo_root)).replace("\\", "/"),
            "abs_path": str(p),
        })
    return samples


def generate_python_reference(repo_root: Path) -> None:
    import numpy as np
    import tf_keras
    from PIL import Image

    meta = json.loads((repo_root / "public" / "models" / "olara-waste-model" / "metadata.json").read_text(encoding="utf-8"))
    class_names = [c["canonical_class"] for c in meta["classes"]]
    samples = select_sample_images(repo_root, class_names)
    saved_model_dir = repo_root / "ai" / "models" / "tensorflow" / meta["model_name"]
    model = tf_keras.models.load_model(str(saved_model_dir))

    img_h, img_w = meta["input_shape"][1], meta["input_shape"][2]
    batch = []
    for s in samples:
        with Image.open(s["abs_path"]) as im:
            arr = np.asarray(im.convert("RGB").resize((img_w, img_h), Image.Resampling.BILINEAR), dtype=np.float32)
            batch.append((arr / 127.5) - 1.0)
    probs = model.predict(np.stack(batch), verbose=0)

    out = []
    for s, p in zip(samples, probs):
        out.append({
            "rel_path": s["rel_path"],
            "expected_class": s["expected_class"],
            "is_ood": s["is_ood"],
            "python_probs": [float(v) for v in p],
            "python_top1_idx": int(np.argmax(p)),
            "python_top1_class": class_names[int(np.argmax(p))],
        })
    ref_path = repo_root / "ai" / "evaluation" / "python_tf_ref.json"
    ref_path.parent.mkdir(parents=True, exist_ok=True)
    ref_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Generated Python TF reference predictions ({len(out)} images) -> {ref_path}")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def run_browser_parity(repo_root: Path) -> None:
    from playwright.sync_api import sync_playwright

    ref_path = repo_root / "ai" / "evaluation" / "python_tf_ref.json"
    if not ref_path.exists():
        venv_py = repo_root / "ai" / ".venv" / "Scripts" / "python.exe"
        subprocess.check_call([str(venv_py), __file__, "--only-tf-ref"])

    refs = json.loads(ref_path.read_text(encoding="utf-8"))
    meta = json.loads((repo_root / "public" / "models" / "olara-waste-model" / "metadata.json").read_text(encoding="utf-8"))

    # Write temporary test harness HTML inside ai/evaluation/ (repo root served so both /public/models and /ai/datasets work)
    harness_path = repo_root / "ai" / "evaluation" / "_tfjs_parity_harness.html"
    harness_html = """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>OLARA TFJS Browser Parity Harness</title>
  <script src="https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js"></script>
</head>
<body>
<script>
window.runOlaraParity = async function(samples) {
  const metaRes = await fetch('/public/models/olara-waste-model/metadata.json');
  const meta = await metaRes.json();

  const tLoad0 = performance.now();
  const model = await tf.loadGraphModel('/public/models/olara-waste-model/model.json');
  const loadTimeMs = performance.now() - tLoad0;

  // Warmup
  const dummy = tf.zeros(meta.input_shape);
  const wOut = model.predict(dummy);
  await wOut.data();
  tf.dispose([dummy, wOut]);

  const results = [];
  for (const sample of samples) {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = reject;
      img.src = sample.rel_path;
    });

    const t0 = performance.now();
    const probs = tf.tidy(() => {
      const raw = tf.browser.fromPixels(img);
      const resized = tf.image.resizeBilinear(raw, [meta.input_shape[1], meta.input_shape[2]]);
      const normalized = resized.toFloat().div(127.5).sub(1.0).expandDims(0);
      const out = model.predict(normalized);
      return Array.from(out.dataSync());
    });
    const inferMs = performance.now() - t0;

    // Temperature scaling check in JS
    const T = meta.calibration.temperature;
    const logits = probs.map(p => Math.log(Math.max(p, 1e-12)) / T);
    const maxL = Math.max(...logits);
    const exps = logits.map(l => Math.exp(l - maxL));
    const sumE = exps.reduce((a, b) => a + b, 0);
    const calProbs = exps.map(e => e / sumE);
    const maxCal = Math.max(...calProbs);
    const topIdx = calProbs.indexOf(maxCal);
    const tier = maxCal >= meta.calibration.high_confidence_threshold
      ? 'high'
      : (maxCal >= meta.calibration.medium_confidence_threshold ? 'medium' : 'low');

    results.push({
      rel_path: sample.rel_path,
      browser_probs: probs,
      browser_cal_probs: calProbs,
      browser_top1_idx: topIdx,
      browser_top1_conf_cal: maxCal,
      browser_tier: tier,
      infer_ms: inferMs
    });
  }
  return { backend: tf.getBackend(), load_time_ms: loadTimeMs, results };
};
</script>
</body>
</html>
"""
    harness_path.write_text(harness_html, encoding="utf-8")

    handler = functools.partial(QuietHandler, directory=str(repo_root))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                browser = None
                for launch_kwargs in (
                    {"headless": True},
                    {"channel": "chrome", "headless": True},
                    {"channel": "msedge", "headless": True},
                ):
                    try:
                        browser = p.chromium.launch(**launch_kwargs)
                        break
                    except Exception:
                        continue
                if browser is None:
                    raise RuntimeError("No Chromium/Chrome/Edge browser executable available for Playwright.")
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{port}/ai/evaluation/_tfjs_parity_harness.html", wait_until="networkidle")
                payload = page.evaluate("samples => window.runOlaraParity(samples)", refs)
                browser.close()
        finally:
            httpd.shutdown()

    if harness_path.exists():
        harness_path.unlink()

    class_names = [c["canonical_class"] for c in meta["classes"]]
    comparisons = []
    max_abs_diffs = []
    top1_matches = 0
    infer_times = []

    for ref, br in zip(refs, payload["results"]):
        diffs = [abs(a - b) for a, b in zip(ref["python_probs"], br["browser_probs"])]
        max_diff = max(diffs)
        max_abs_diffs.append(max_diff)
        match = ref["python_top1_idx"] == br["browser_top1_idx"]
        if match:
            top1_matches += 1
        infer_times.append(br["infer_ms"])
        comparisons.append({
            "rel_path": ref["rel_path"],
            "expected_class": ref["expected_class"],
            "is_ood": ref["is_ood"],
            "python_top1_class": ref["python_top1_class"],
            "browser_top1_class": class_names[br["browser_top1_idx"]],
            "top1_match": match,
            "max_abs_prob_diff": round(max_diff, 6),
            "browser_cal_conf": round(br["browser_top1_conf_cal"], 4),
            "browser_tier": br["browser_tier"],
            "browser_infer_ms": round(br["infer_ms"], 2),
        })

    sorted_times = sorted(infer_times)
    p50_ms = sorted_times[len(sorted_times) // 2] if sorted_times else 0.0
    parity_report = {
        "schema_version": "1.0.0",
        "model_version": meta["model_version"],
        "tfjs_backend": payload["backend"],
        "browser_model_load_ms": round(payload["load_time_ms"], 2),
        "num_samples": len(comparisons),
        "top1_agreement_count": top1_matches,
        "top1_agreement_pct": round(100.0 * top1_matches / max(1, len(comparisons)), 2),
        "global_max_abs_prob_diff": round(max(max_abs_diffs), 6) if max_abs_diffs else None,
        "browser_infer_mean_ms": round(sum(infer_times) / max(1, len(infer_times)), 2),
        "browser_infer_p50_ms": round(p50_ms, 2),
        "samples": comparisons,
    }

    out_path = repo_root / "ai" / "evaluation" / "browser_parity.json"
    out_path.write_text(json.dumps(parity_report, indent=2), encoding="utf-8")
    print(
        f"Browser parity complete! Backend={parity_report['tfjs_backend']} | "
        f"Load={parity_report['browser_model_load_ms']}ms | Infer p50={parity_report['browser_infer_p50_ms']}ms | "
        f"Top-1 agreement={parity_report['top1_agreement_pct']}% | Max diff={parity_report['global_max_abs_prob_diff']}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only-tf-ref", action="store_true")
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[2]
    if args.only_tf_ref:
        generate_python_reference(repo_root)
    else:
        run_browser_parity(repo_root)


if __name__ == "__main__":
    main()
