"""Step H: Untouched Test Evaluation, Temperature Calibration & Stress Testing.

Evaluates trained MobileNetV2 and MobileNetV3-Small SavedModels on:
  - Validation set (for Temperature Scaling T and threshold tuning ONLY)
  - Untouched Test set (final metrics, confusion matrix, per-class CSV, ECE)
  - Stress scenarios: low light, blur, shifted background, multi-object collage,
    unsupported OOD Textile Trash (55 images), and synthetic non-waste frames.

Outputs:
  - ai/evaluation/metrics.json
  - ai/evaluation/confusion_matrix.png
  - ai/evaluation/per_class_report.csv
  - ai/reports/MODEL_EVALUATION.md
"""

from __future__ import annotations

import csv
import json
import os
import random
import time
from pathlib import Path

os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "1")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import tensorflow as tf
import tf_keras
import yaml
from PIL import Image, ImageFilter
from scipy.optimize import minimize_scalar
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def softmax_np(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=1, keepdims=True)


def apply_temperature(probs: np.ndarray, temperature: float) -> np.ndarray:
    pseudo_logits = np.log(np.clip(probs, 1e-12, 1.0))
    return softmax_np(pseudo_logits / float(temperature))


def compute_ece(probs: np.ndarray, y_true: np.ndarray, n_bins: int = 10) -> float:
    conf = np.max(probs, axis=1)
    preds = np.argmax(probs, axis=1)
    acc = (preds == y_true).astype(np.float64)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == 0:
            mask = (conf >= lo) & (conf <= hi)
        else:
            mask = (conf > lo) & (conf <= hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(acc[mask])) - float(np.mean(conf[mask])))
    return round(float(ece), 5)


def fit_temperature(val_probs: np.ndarray, val_true: np.ndarray) -> float:
    pseudo_logits = np.log(np.clip(val_probs, 1e-12, 1.0))

    def nll(temp: float) -> float:
        scaled = softmax_np(pseudo_logits / temp)
        p_true = np.clip(scaled[np.arange(len(val_true)), val_true], 1e-12, 1.0)
        return float(-np.mean(np.log(p_true)))

    res = minimize_scalar(nll, bounds=(0.3, 5.0), method="bounded")
    return round(float(res.x), 4)


def tune_thresholds(cal_val_probs: np.ndarray, val_true: np.ndarray) -> dict[str, float]:
    max_conf = np.max(cal_val_probs, axis=1)
    preds = np.argmax(cal_val_probs, axis=1)
    correct = (preds == val_true)

    # Choose T_high as lowest threshold in [0.60, 0.90] giving >= 90% conditional accuracy (or highest accuracy)
    chosen_high = 0.70
    best_acc = -1.0
    for thr in np.arange(0.60, 0.91, 0.05):
        mask = max_conf >= thr
        if np.sum(mask) >= max(20, int(0.35 * len(val_true))):
            acc = float(np.mean(correct[mask]))
            if acc >= 0.90:
                chosen_high = round(float(thr), 2)
                break
            if acc > best_acc:
                best_acc = acc
                chosen_high = round(float(thr), 2)

    chosen_med = round(min(0.45, chosen_high - 0.15), 2)
    return {"high": chosen_high, "medium": max(0.35, chosen_med)}


def load_eval_dataset(directory: Path, class_names: list[str], img_size: int, batch_size: int):
    ds = tf_keras.utils.image_dataset_from_directory(
        directory,
        labels="inferred",
        label_mode="int",
        class_names=class_names,
        image_size=(img_size, img_size),
        batch_size=batch_size,
        shuffle=False,
    )
    ds_norm = ds.map(lambda x, y: ((tf.cast(x, tf.float32) / 127.5) - 1.0, y), num_parallel_calls=tf.data.AUTOTUNE)
    return ds_norm


def predict_dataset(model: tf_keras.Model, ds) -> tuple[np.ndarray, np.ndarray]:
    probs_list, y_list = [], []
    for xb, yb in ds:
        probs_list.append(model.predict(xb, verbose=0))
        y_list.append(yb.numpy())
    return np.concatenate(probs_list, axis=0), np.concatenate(y_list, axis=0)


def measure_latency(model: tf_keras.Model, img_size: int, runs: int = 40) -> dict[str, float]:
    dummy = np.random.uniform(-1.0, 1.0, size=(1, img_size, img_size, 3)).astype(np.float32)
    for _ in range(5):
        _ = model.predict(dummy, verbose=0)
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        _ = model.predict(dummy, verbose=0)
        times.append((time.perf_counter() - t0) * 1000.0)
    return {
        "mean_ms": round(float(np.mean(times)), 2),
        "p50_ms": round(float(np.median(times)), 2),
        "p95_ms": round(float(np.percentile(times, 95)), 2),
    }


def evaluate_abstention(cal_probs: np.ndarray, y_true: np.ndarray | None, thresholds: dict[str, float]) -> dict:
    conf = np.max(cal_probs, axis=1)
    preds = np.argmax(cal_probs, axis=1)
    high_mask = conf >= thresholds["high"]
    med_mask = (conf >= thresholds["medium"]) & (conf < thresholds["high"])
    low_mask = conf < thresholds["medium"]
    n = len(conf)

    out = {
        "total": int(n),
        "high_count": int(np.sum(high_mask)),
        "high_pct": round(100.0 * float(np.mean(high_mask)), 2),
        "medium_count": int(np.sum(med_mask)),
        "medium_pct": round(100.0 * float(np.mean(med_mask)), 2),
        "low_abstain_count": int(np.sum(low_mask)),
        "low_abstain_pct": round(100.0 * float(np.mean(low_mask)), 2),
    }
    if y_true is not None:
        out["high_conditional_accuracy"] = round(float(np.mean(preds[high_mask] == y_true[high_mask])), 4) if np.any(high_mask) else None
        out["medium_conditional_accuracy"] = round(float(np.mean(preds[med_mask] == y_true[med_mask])), 4) if np.any(med_mask) else None
    return out


def load_test_image_paths(test_dir: Path, class_names: list[str]) -> list[tuple[Path, int]]:
    items = []
    for idx, cls in enumerate(class_names):
        for p in sorted((test_dir / cls).glob("*.jpg")):
            items.append((p, idx))
    return items


def run_stress_tests(
    model: tf_keras.Model,
    test_dir: Path,
    ood_dir: Path,
    class_names: list[str],
    img_size: int,
    temperature: float,
    thresholds: dict[str, float],
) -> dict:
    items = load_test_image_paths(test_dir, class_names)
    y_true = np.array([lbl for _, lbl in items])

    def eval_transformed(transform_fn, batch_size: int = 16) -> dict:
        imgs = []
        probs_all = []
        for p, _ in items:
            with Image.open(p) as im:
                arr = transform_fn(im.convert("RGB"))
            imgs.append((arr.astype(np.float32) / 127.5) - 1.0)
            if len(imgs) == batch_size:
                probs_all.append(model.predict(np.stack(imgs), verbose=0))
                imgs.clear()
        if imgs:
            probs_all.append(model.predict(np.stack(imgs), verbose=0))
        probs = np.concatenate(probs_all, axis=0)
        cal = apply_temperature(probs, temperature)
        preds = np.argmax(cal, axis=1)
        return {
            "accuracy": round(float(accuracy_score(y_true, preds)), 4),
            "macro_f1": round(float(f1_score(y_true, preds, average="macro", zero_division=0)), 4),
            "abstention": evaluate_abstention(cal, y_true, thresholds),
        }

    # 1. Low lighting (0.45x brightness)
    low_light = eval_transformed(lambda im: np.clip(np.asarray(im, dtype=np.float32) * 0.45, 0, 255))

    # 2. Blurry (Gaussian blur radius 2.5)
    blurry = eval_transformed(lambda im: np.asarray(im.filter(ImageFilter.GaussianBlur(radius=2.5)), dtype=np.float32))

    # 3. Shifted dark background (70% center scale on dark noisy slate canvas)
    rng = np.random.default_rng(42)
    def bg_shift(im: Image.Image) -> np.ndarray:
        canvas = np.clip(rng.normal(45, 18, size=(img_size, img_size, 3)), 0, 255).astype(np.uint8)
        small_sz = int(img_size * 0.70)
        small = np.asarray(im.resize((small_sz, small_sz), Image.Resampling.BILINEAR))
        off = (img_size - small_sz) // 2
        canvas[off:off + small_sz, off:off + small_sz] = small
        return canvas.astype(np.float32)

    shifted_bg = eval_transformed(bg_shift)

    # 4. Synthetic multi-object 2x2 collages (50 collages of 4 distinct classes)
    py_rng = random.Random(42)
    by_class: dict[int, list[Path]] = {i: [] for i in range(len(class_names))}
    for p, lbl in items:
        by_class[lbl].append(p)

    half = img_size // 2
    collage_X = []
    collage_sets = []
    for _ in range(50):
        chosen_cls = py_rng.sample(range(len(class_names)), 4)
        canvas = Image.new("RGB", (img_size, img_size))
        coords = [(0, 0), (half, 0), (0, half), (half, half)]
        for c_idx, (cx, cy) in zip(chosen_cls, coords):
            p = py_rng.choice(by_class[c_idx])
            with Image.open(p) as im:
                canvas.paste(im.convert("RGB").resize((half, half)), (cx, cy))
        collage_X.append((np.asarray(canvas, dtype=np.float32) / 127.5) - 1.0)
        collage_sets.append(set(chosen_cls))

    collage_probs = apply_temperature(model.predict(np.stack(collage_X), verbose=0), temperature)
    collage_preds = np.argmax(collage_probs, axis=1)
    any_of_4_hit = float(np.mean([int(pred) in s for pred, s in zip(collage_preds, collage_sets)]))
    multi_object_collage = {
        "num_collages": 50,
        "top1_matches_any_of_4_objects_rate": round(any_of_4_hit, 4),
        "abstention_breakdown": evaluate_abstention(collage_probs, None, thresholds),
        "note": "Illustrates single-image classifier limitation on multi-object scenes; addressed via region-crop detection in STEP J.",
    }

    # 5. Unsupported OOD Material: RealWaste Textile Trash (55 held-out images)
    ood_paths = sorted(ood_dir.glob("*.jpg"))
    ood_imgs = []
    for p in ood_paths:
        with Image.open(p) as im:
            ood_imgs.append((np.asarray(im.convert("RGB"), dtype=np.float32) / 127.5) - 1.0)
    ood_probs = apply_temperature(model.predict(np.stack(ood_imgs), verbose=0), temperature)
    ood_preds = np.argmax(ood_probs, axis=1)
    ood_conf = np.max(ood_probs, axis=1)
    residual_ids = {class_names.index("organic"), class_names.index("residual_trash")}
    high_false_recyclable = int(np.sum((ood_conf >= thresholds["high"]) & (~np.isin(ood_preds, list(residual_ids)))))
    ood_textile = {
        "num_images": len(ood_paths),
        "high_conf_false_recyclable_count": high_false_recyclable,
        "high_conf_false_recyclable_pct": round(100.0 * high_false_recyclable / max(1, len(ood_paths)), 2),
        "abstention_breakdown": evaluate_abstention(ood_probs, None, thresholds),
        "predicted_class_counts": {class_names[i]: int(np.sum(ood_preds == i)) for i in range(len(class_names))},
    }

    # 6. Synthetic Non-Waste Frames (20 solid / gradient / noise frames)
    non_waste_imgs = []
    for k in range(20):
        if k < 8:
            val = rng.integers(20, 235, size=(1, 1, 3))
            arr = np.broadcast_to(val, (img_size, img_size, 3)).astype(np.float32)
        elif k < 14:
            grad = np.linspace(0, 255, img_size, dtype=np.float32)[:, None, None]
            arr = np.broadcast_to(grad, (img_size, img_size, 3))
        else:
            arr = np.clip(rng.normal(128, 45, size=(img_size, img_size, 3)), 0, 255).astype(np.float32)
        non_waste_imgs.append((arr / 127.5) - 1.0)

    nw_probs = apply_temperature(model.predict(np.stack(non_waste_imgs), verbose=0), temperature)
    nw_preds = np.argmax(nw_probs, axis=1)
    nw_conf = np.max(nw_probs, axis=1)
    nw_high_recyclable = int(np.sum((nw_conf >= thresholds["high"]) & (~np.isin(nw_preds, list(residual_ids)))))
    non_waste = {
        "num_frames": 20,
        "high_conf_false_recyclable_count": nw_high_recyclable,
        "abstention_breakdown": evaluate_abstention(nw_probs, None, thresholds),
    }

    return {
        "low_lighting_0.45x": low_light,
        "gaussian_blur_r2.5": blurry,
        "dark_shifted_background": shifted_bg,
        "multi_object_2x2_collage": multi_object_collage,
        "unsupported_ood_textile_trash": ood_textile,
        "synthetic_non_waste_frames": non_waste,
    }


def save_confusion_matrix_png(cm: np.ndarray, class_names: list[str], out_path: Path, model_name: str) -> None:
    cm_norm = cm.astype(np.float64) / np.maximum(cm.sum(axis=1, keepdims=True), 1)
    annot = np.empty_like(cm, dtype=object)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            annot[i, j] = f"{cm[i, j]}\n({cm_norm[i, j]*100:.1f}%)"

    plt.figure(figsize=(10, 8))
    sns.heatmap(
        cm_norm,
        annot=annot,
        fmt="",
        cmap="Greens",
        xticklabels=class_names,
        yticklabels=class_names,
        cbar_kws={"label": "Row-Normalized Recall"},
    )
    plt.title(f"OLARA AI Test Confusion Matrix — {model_name}", fontsize=13, fontweight="bold", pad=12)
    plt.ylabel("True Class", fontsize=11)
    plt.xlabel("Predicted Class", fontsize=11)
    plt.xticks(rotation=30, ha="right")
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close()


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    cfg = yaml.safe_load((repo_root / "ai" / "config" / "training_config.yaml").read_text(encoding="utf-8"))
    summary = json.loads((repo_root / "ai" / "models" / "tensorflow" / "training_summary.json").read_text(encoding="utf-8"))

    img_size = int(cfg["image_size"])
    batch_size = int(cfg["batch_size"])
    class_names = summary["class_names"]

    val_ds = load_eval_dataset(repo_root / cfg["data"]["val_dir"], class_names, img_size, batch_size)
    test_ds = load_eval_dataset(repo_root / cfg["data"]["test_dir"], class_names, img_size, batch_size)

    eval_dir = repo_root / "ai" / "evaluation"
    eval_dir.mkdir(parents=True, exist_ok=True)
    reports_dir = repo_root / "ai" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    model_evaluations = {}
    winner_name = summary["selected_model"]
    winner_model = None

    for m_info in summary["models"]:
        m_name = m_info["model_name"]
        m_dir = repo_root / m_info["saved_model_dir"]
        print(f"Evaluating {m_name} from {m_dir}...")
        model = tf_keras.models.load_model(str(m_dir))

        val_probs, val_true = predict_dataset(model, val_ds)
        test_probs, test_true = predict_dataset(model, test_ds)

        temperature = fit_temperature(val_probs, val_true)
        cal_val_probs = apply_temperature(val_probs, temperature)
        cal_test_probs = apply_temperature(test_probs, temperature)
        thresholds = tune_thresholds(cal_val_probs, val_true)

        test_pred = np.argmax(cal_test_probs, axis=1)
        acc = float(accuracy_score(test_true, test_pred))
        macro_p = float(precision_score(test_true, test_pred, average="macro", zero_division=0))
        macro_r = float(recall_score(test_true, test_pred, average="macro", zero_division=0))
        macro_f1 = float(f1_score(test_true, test_pred, average="macro", zero_division=0))
        weighted_f1 = float(f1_score(test_true, test_pred, average="weighted", zero_division=0))
        ece_raw = compute_ece(test_probs, test_true)
        ece_cal = compute_ece(cal_test_probs, test_true)
        latency = measure_latency(model, img_size)
        cls_rep = classification_report(test_true, test_pred, target_names=class_names, output_dict=True, zero_division=0)
        cm = confusion_matrix(test_true, test_pred)

        model_evaluations[m_name] = {
            "saved_model_size_mb": m_info["saved_model_size_mb"],
            "total_params": m_info["total_params"],
            "calibration": {
                "temperature": temperature,
                "thresholds": thresholds,
                "test_ece_uncalibrated": ece_raw,
                "test_ece_calibrated": ece_cal,
            },
            "test_metrics": {
                "accuracy": round(acc, 4),
                "macro_precision": round(macro_p, 4),
                "macro_recall": round(macro_r, 4),
                "macro_f1": round(macro_f1, 4),
                "weighted_f1": round(weighted_f1, 4),
            },
            "per_class": {
                c: {
                    "precision": round(float(cls_rep[c]["precision"]), 4),
                    "recall": round(float(cls_rep[c]["recall"]), 4),
                    "f1_score": round(float(cls_rep[c]["f1-score"]), 4),
                    "support": int(cls_rep[c]["support"]),
                }
                for c in class_names
            },
            "confusion_matrix": cm.tolist(),
            "cpu_latency_ms": latency,
            "abstention_on_test": evaluate_abstention(cal_test_probs, test_true, thresholds),
        }

        if m_name == winner_name:
            winner_model = model

    assert winner_model is not None
    w_eval = model_evaluations[winner_name]

    # Save per_class_report.csv and confusion_matrix.png for winning model
    csv_path = eval_dir / "per_class_report.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["class_name", "precision", "recall", "f1_score", "support"])
        for c in class_names:
            row = w_eval["per_class"][c]
            writer.writerow([c, row["precision"], row["recall"], row["f1_score"], row["support"]])

    cm_path = eval_dir / "confusion_matrix.png"
    save_confusion_matrix_png(np.array(w_eval["confusion_matrix"]), class_names, cm_path, winner_name)

    # Run stress tests on winning model
    print(f"Running difficult scenario stress tests on {winner_name}...")
    stress = run_stress_tests(
        winner_model,
        repo_root / cfg["data"]["test_dir"],
        repo_root / cfg["data"]["ood_dir"],
        class_names,
        img_size,
        w_eval["calibration"]["temperature"],
        w_eval["calibration"]["thresholds"],
    )

    full_metrics = {
        "schema_version": "1.0.0",
        "selected_model": winner_name,
        "class_names": class_names,
        "test_total_samples": int(sum(r["support"] for r in w_eval["per_class"].values())),
        "models": model_evaluations,
        "stress_tests_selected_model": stress,
    }

    metrics_path = eval_dir / "metrics.json"
    metrics_path.write_text(json.dumps(full_metrics, indent=2), encoding="utf-8")

    # Write MODEL_EVALUATION.md
    tm = w_eval["test_metrics"]
    cal = w_eval["calibration"]
    ab = w_eval["abstention_on_test"]
    lines = [
        "# OLARA AI — Model Evaluation & Stress Test Report (Phase 7)",
        "",
        f"**Selected Model:** `{winner_name}` (`{w_eval['total_params']:,}` params, `{w_eval['saved_model_size_mb']} MB` SavedModel)  ",
        f"**Untouched Test Set Size:** `{full_metrics['test_total_samples']}` images across `7` canonical classes  ",
        f"**Temperature Scaling (fit on val):** `T = {cal['temperature']}` | **ECE (raw → calibrated):** `{cal['test_ece_uncalibrated']}` → `{cal['test_ece_calibrated']}`  ",
        f"**Calibrated Abstention Thresholds:** High `>= {cal['thresholds']['high']}` | Medium `{cal['thresholds']['medium']} – {cal['thresholds']['high']}` | Low/Unknown `< {cal['thresholds']['medium']}`",
        "",
        "## 1. Held-Out Test Comparison (Both Trained Models)",
        "",
        "| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | ECE (Cal) | Size | CPU p50 Latency |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for mn, me in model_evaluations.items():
        m_tm = me["test_metrics"]
        tag = " **(Selected)**" if mn == winner_name else ""
        lines.append(
            f"| `{mn}`{tag} | {m_tm['accuracy']:.4f} | {m_tm['macro_precision']:.4f} | {m_tm['macro_recall']:.4f} | "
            f"**{m_tm['macro_f1']:.4f}** | {m_tm['weighted_f1']:.4f} | {me['calibration']['test_ece_calibrated']:.4f} | "
            f"{me['saved_model_size_mb']} MB | {me['cpu_latency_ms']['p50_ms']} ms |"
        )

    lines.extend([
        "",
        f"## 2. Per-Class Test Report (`{winner_name}`)",
        "",
        "| Canonical Class | Precision | Recall | F1-Score | Support |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ])
    for c in class_names:
        r = w_eval["per_class"][c]
        lines.append(f"| `{c}` | {r['precision']:.4f} | {r['recall']:.4f} | {r['f1_score']:.4f} | {r['support']} |")

    lines.extend([
        "",
        "## 3. Confidence-Based Abstention on Test Set",
        "",
        f"- **High Confidence (`>= {cal['thresholds']['high']}`):** `{ab['high_count']}/{ab['total']}` ({ab['high_pct']}%) — Conditional Accuracy: **{ab['high_conditional_accuracy']}**",
        f"- **Medium Confidence (`{cal['thresholds']['medium']}–{cal['thresholds']['high']}`, request confirmation):** `{ab['medium_count']}/{ab['total']}` ({ab['medium_pct']}%) — Conditional Accuracy: **{ab['medium_conditional_accuracy']}**",
        f"- **Low Confidence (`< {cal['thresholds']['medium']}`, unknown/abstain):** `{ab['low_abstain_count']}/{ab['total']}` ({ab['low_abstain_pct']}%)",
        "",
        "## 4. Difficult Scenario & OOD Stress Tests",
        "",
        "| Scenario | Accuracy / Hit Rate | Macro F1 | High Conf % | Medium % | Low/Abstain % | Key Finding |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        f"| Low Lighting (`0.45x`) | {stress['low_lighting_0.45x']['accuracy']:.4f} | {stress['low_lighting_0.45x']['macro_f1']:.4f} | {stress['low_lighting_0.45x']['abstention']['high_pct']}% | {stress['low_lighting_0.45x']['abstention']['medium_pct']}% | {stress['low_lighting_0.45x']['abstention']['low_abstain_pct']}% | Brightness drop degrades confidence gracefully |",
        f"| Gaussian Blur (`r=2.5`) | {stress['gaussian_blur_r2.5']['accuracy']:.4f} | {stress['gaussian_blur_r2.5']['macro_f1']:.4f} | {stress['gaussian_blur_r2.5']['abstention']['high_pct']}% | {stress['gaussian_blur_r2.5']['abstention']['medium_pct']}% | {stress['gaussian_blur_r2.5']['abstention']['low_abstain_pct']}% | Motion/focus blur increases uncertainty |",
        f"| Dark Shifted Background | {stress['dark_shifted_background']['accuracy']:.4f} | {stress['dark_shifted_background']['macro_f1']:.4f} | {stress['dark_shifted_background']['abstention']['high_pct']}% | {stress['dark_shifted_background']['abstention']['medium_pct']}% | {stress['dark_shifted_background']['abstention']['low_abstain_pct']}% | Background shift robustness check |",
        f"| Multi-Object 2×2 Collage (50) | {stress['multi_object_2x2_collage']['top1_matches_any_of_4_objects_rate']:.4f} (any-of-4) | — | {stress['multi_object_2x2_collage']['abstention_breakdown']['high_pct']}% | {stress['multi_object_2x2_collage']['abstention_breakdown']['medium_pct']}% | {stress['multi_object_2x2_collage']['abstention_breakdown']['low_abstain_pct']}% | Single-crop classifier needs detector boxes for multi-item scenes |",
        f"| **OOD Unsupported (`Textile Trash`, 55)** | — | — | {stress['unsupported_ood_textile_trash']['abstention_breakdown']['high_pct']}% ({stress['unsupported_ood_textile_trash']['high_conf_false_recyclable_count']} high false recyclable) | {stress['unsupported_ood_textile_trash']['abstention_breakdown']['medium_pct']}% | {stress['unsupported_ood_textile_trash']['abstention_breakdown']['low_abstain_pct']}% | Closed-set softmax over-confidence risk on unseen textiles documented |",
        f"| Synthetic Non-Waste Frames (20) | — | — | {stress['synthetic_non_waste_frames']['abstention_breakdown']['high_pct']}% ({stress['synthetic_non_waste_frames']['high_conf_false_recyclable_count']} high false recyclable) | {stress['synthetic_non_waste_frames']['abstention_breakdown']['medium_pct']}% | {stress['synthetic_non_waste_frames']['abstention_breakdown']['low_abstain_pct']}% | Blank/gradient/noise frames |",
        "",
        "## 5. Artifacts Generated",
        "",
        "- `ai/evaluation/metrics.json`",
        "- `ai/evaluation/per_class_report.csv`",
        "- `ai/evaluation/confusion_matrix.png`",
    ])
    (reports_dir / "MODEL_EVALUATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Evaluation complete! Metrics -> {metrics_path} | Winner test macro_f1={tm['macro_f1']:.4f}, acc={tm['accuracy']:.4f}")


if __name__ == "__main__":
    main()
