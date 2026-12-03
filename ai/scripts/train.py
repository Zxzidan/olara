"""Step G: CPU-Optimized Transfer Learning Training Pipeline.

Trains and compares MobileNetV2 and MobileNetV3-Small on:
  - ai/datasets/processed/train
  - ai/datasets/processed/validation

Test set (ai/datasets/processed/test) is NEVER touched during training or model selection.

Outputs:
  - ai/models/checkpoints/<model_name>/
  - ai/models/tensorflow/<model_name>/          (SavedModel)
  - ai/models/tensorflow/training_summary.json
  - ai/reports/TRAINING_REPORT.md
"""

from __future__ import annotations

import argparse
import json
import os
import random
import time
from pathlib import Path

os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "1")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
import tensorflow as tf
import tf_keras
import yaml
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.utils.class_weight import compute_class_weight


def set_global_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    tf.random.set_seed(seed)


def get_dir_size_mb(path: Path) -> float:
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            total += p.stat().st_size
    return round(total / (1024 * 1024), 2)


def build_datasets(cfg: dict, repo_root: Path):
    img_size = int(cfg["image_size"])
    batch_size = int(cfg["batch_size"])
    seed = int(cfg["seed"])

    train_dir = repo_root / cfg["data"]["train_dir"]
    val_dir = repo_root / cfg["data"]["val_dir"]

    train_raw = tf_keras.utils.image_dataset_from_directory(
        train_dir,
        labels="inferred",
        label_mode="categorical",
        image_size=(img_size, img_size),
        batch_size=batch_size,
        shuffle=True,
        seed=seed,
    )
    class_names = list(train_raw.class_names)

    val_raw = tf_keras.utils.image_dataset_from_directory(
        val_dir,
        labels="inferred",
        label_mode="categorical",
        class_names=class_names,
        image_size=(img_size, img_size),
        batch_size=batch_size,
        shuffle=False,
    )

    aug_cfg = cfg["augmentation"]
    aug_layers = []
    if aug_cfg.get("horizontal_flip", True):
        aug_layers.append(tf_keras.layers.RandomFlip("horizontal", seed=seed))
    if aug_cfg.get("rotation_factor", 0) > 0:
        aug_layers.append(tf_keras.layers.RandomRotation(aug_cfg["rotation_factor"], seed=seed))
    if aug_cfg.get("zoom_factor", 0) > 0:
        aug_layers.append(tf_keras.layers.RandomZoom(aug_cfg["zoom_factor"], seed=seed))
    if aug_cfg.get("contrast_factor", 0) > 0:
        aug_layers.append(tf_keras.layers.RandomContrast(aug_cfg["contrast_factor"], seed=seed))
    if aug_cfg.get("brightness_factor", 0) > 0:
        aug_layers.append(tf_keras.layers.RandomBrightness(aug_cfg["brightness_factor"], seed=seed))

    augmenter = tf_keras.Sequential(aug_layers, name="train_augmentation")

    def preprocess_train(images, labels):
        images = tf.cast(images, tf.float32)
        images = augmenter(images, training=True)
        images = (images / 127.5) - 1.0
        return images, labels

    def preprocess_eval(images, labels):
        images = tf.cast(images, tf.float32)
        images = (images / 127.5) - 1.0
        return images, labels

    autotune = tf.data.AUTOTUNE
    train_ds = train_raw.map(preprocess_train, num_parallel_calls=autotune).prefetch(autotune)
    val_ds = val_raw.map(preprocess_eval, num_parallel_calls=autotune).prefetch(autotune)

    # Compute balanced class weights from directory file counts
    y_train_ints = []
    for idx, cls in enumerate(class_names):
        cnt = len(list((train_dir / cls).glob("*.jpg")))
        y_train_ints.extend([idx] * cnt)
    y_train_arr = np.array(y_train_ints)
    weights = compute_class_weight(class_weight="balanced", classes=np.arange(len(class_names)), y=y_train_arr)
    class_weight_dict = {i: float(w) for i, w in enumerate(weights)}

    return train_ds, val_ds, class_names, class_weight_dict


def build_model(model_cfg: dict, img_size: int, num_classes: int):
    backbone_name = model_cfg["backbone"]
    alpha = float(model_cfg.get("alpha", 1.0))
    dropout_rate = float(model_cfg.get("dropout", 0.3))
    input_shape = (img_size, img_size, 3)

    if backbone_name == "MobileNetV2":
        backbone = tf_keras.applications.MobileNetV2(
            input_shape=input_shape,
            alpha=alpha,
            include_top=False,
            weights="imagenet",
        )
    elif backbone_name == "MobileNetV3Small":
        backbone = tf_keras.applications.MobileNetV3Small(
            input_shape=input_shape,
            alpha=alpha,
            include_top=False,
            weights="imagenet",
            include_preprocessing=False,
        )
    else:
        raise ValueError(f"Unsupported backbone: {backbone_name}")

    backbone.trainable = False

    inputs = tf_keras.Input(shape=input_shape, dtype=tf.float32, name="image_input")
    x = backbone(inputs, training=False)
    x = tf_keras.layers.GlobalAveragePooling2D(name="gap")(x)
    x = tf_keras.layers.Dropout(dropout_rate, name="head_dropout")(x)
    outputs = tf_keras.layers.Dense(num_classes, activation="softmax", name="predictions")(x)

    model = tf_keras.Model(inputs=inputs, outputs=outputs, name=f"olara_{model_cfg['name']}")
    return model, backbone


def measure_cpu_latency_ms(model: tf_keras.Model, img_size: int, runs: int = 30) -> dict[str, float]:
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


def train_single_model(model_cfg: dict, cfg: dict, train_ds, val_ds, class_names: list[str], class_weight_dict: dict[int, float], repo_root: Path, resume: bool = False) -> dict:
    name = model_cfg["name"]
    img_size = int(cfg["image_size"])
    train_cfg = cfg["training"]

    ckpt_dir = repo_root / "ai" / "models" / "checkpoints" / name
    saved_dir = repo_root / "ai" / "models" / "tensorflow" / name
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    saved_dir.mkdir(parents=True, exist_ok=True)

    warmup_weights = ckpt_dir / "warmup_best.weights.h5"
    finetune_weights = ckpt_dir / "finetune_best.weights.h5"

    model, backbone = build_model(model_cfg, img_size, len(class_names))
    loss_fn = tf_keras.losses.CategoricalCrossentropy(label_smoothing=float(train_cfg.get("label_smoothing", 0.05)))
    cw = class_weight_dict if train_cfg.get("use_class_weights", True) else None

    t_start = time.perf_counter()

    # Stage 1: Frozen-backbone warm-up
    print(f"\n=== [{name}] Stage 1: Frozen Backbone Warm-up (up to {model_cfg['warmup_epochs']} epochs) ===")
    model.compile(
        optimizer=tf_keras.optimizers.Adam(learning_rate=float(model_cfg["warmup_lr"])),
        loss=loss_fn,
        metrics=["accuracy"],
    )

    if resume and warmup_weights.exists():
        print(f"[{name}] Resuming from {warmup_weights}")
        model.load_weights(str(warmup_weights))
        warmup_hist = {"epochs_run": 0, "resumed": True}
    else:
        callbacks_s1 = [
            tf_keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=int(train_cfg["early_stopping_patience"]),
                restore_best_weights=True,
                verbose=1,
            ),
            tf_keras.callbacks.ModelCheckpoint(
                filepath=str(warmup_weights),
                monitor="val_loss",
                save_best_only=True,
                save_weights_only=True,
                verbose=0,
            ),
        ]
        hist1 = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=int(model_cfg["warmup_epochs"]),
            class_weight=cw,
            callbacks=callbacks_s1,
            verbose=2,
        )
        warmup_hist = {
            "epochs_run": len(hist1.history["loss"]),
            "best_val_loss": round(float(min(hist1.history["val_loss"])), 4),
            "best_val_acc": round(float(max(hist1.history["val_accuracy"])), 4),
            "history": {k: [round(float(v), 5) for v in vals] for k, vals in hist1.history.items()},
        }

    # Stage 2: Controlled Fine-Tuning (unfreeze top fraction, keep BatchNorm frozen)
    unfreeze_frac = float(model_cfg.get("unfreeze_fraction", 0.30))
    total_backbone_layers = len(backbone.layers)
    unfreeze_from = int(total_backbone_layers * (1.0 - unfreeze_frac))

    backbone.trainable = True
    for i, layer in enumerate(backbone.layers):
        if i < unfreeze_from or isinstance(layer, tf_keras.layers.BatchNormalization):
            layer.trainable = False
        else:
            layer.trainable = True

    trainable_params = int(sum(np.prod(w.shape) for w in model.trainable_weights))
    total_params = int(model.count_params())

    print(f"\n=== [{name}] Stage 2: Fine-Tuning layers {unfreeze_from}/{total_backbone_layers} (trainable params: {trainable_params:,}/{total_params:,}) ===")
    model.compile(
        optimizer=tf_keras.optimizers.Adam(learning_rate=float(model_cfg["finetune_lr"])),
        loss=loss_fn,
        metrics=["accuracy"],
    )

    if resume and finetune_weights.exists():
        print(f"[{name}] Resuming from {finetune_weights}")
        model.load_weights(str(finetune_weights))
        finetune_hist = {"epochs_run": 0, "resumed": True}
    else:
        callbacks_s2 = [
            tf_keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=int(train_cfg["early_stopping_patience"]),
                restore_best_weights=True,
                verbose=1,
            ),
            tf_keras.callbacks.ReduceLROnPlateau(
                monitor="val_loss",
                factor=0.5,
                patience=int(train_cfg["reduce_lr_patience"]),
                min_lr=float(train_cfg["min_lr"]),
                verbose=1,
            ),
            tf_keras.callbacks.ModelCheckpoint(
                filepath=str(finetune_weights),
                monitor="val_loss",
                save_best_only=True,
                save_weights_only=True,
                verbose=0,
            ),
        ]
        hist2 = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=int(model_cfg["finetune_epochs"]),
            class_weight=cw,
            callbacks=callbacks_s2,
            verbose=2,
        )
        finetune_hist = {
            "epochs_run": len(hist2.history["loss"]),
            "best_val_loss": round(float(min(hist2.history["val_loss"])), 4),
            "best_val_acc": round(float(max(hist2.history["val_accuracy"])), 4),
            "history": {k: [round(float(v), 5) for v in vals] for k, vals in hist2.history.items()},
        }

    train_duration_sec = round(time.perf_counter() - t_start, 2)

    # Save TensorFlow SavedModel
    tf_keras.models.save_model(model, str(saved_dir), save_format="tf")
    saved_size_mb = get_dir_size_mb(saved_dir)

    # Validation metrics (test set stays untouched!)
    val_probs = []
    val_true = []
    for x_batch, y_batch in val_ds:
        preds = model.predict(x_batch, verbose=0)
        val_probs.append(preds)
        val_true.append(np.argmax(y_batch.numpy(), axis=1))
    val_probs_arr = np.concatenate(val_probs, axis=0)
    val_true_arr = np.concatenate(val_true, axis=0)
    val_pred_arr = np.argmax(val_probs_arr, axis=1)

    val_acc = float(accuracy_score(val_true_arr, val_pred_arr))
    val_macro_f1 = float(f1_score(val_true_arr, val_pred_arr, average="macro", zero_division=0))
    val_weighted_f1 = float(f1_score(val_true_arr, val_pred_arr, average="weighted", zero_division=0))
    val_report = classification_report(val_true_arr, val_pred_arr, target_names=class_names, output_dict=True, zero_division=0)
    latency = measure_cpu_latency_ms(model, img_size)

    result = {
        "model_name": name,
        "backbone": model_cfg["backbone"],
        "total_params": total_params,
        "trainable_params_finetune": trainable_params,
        "saved_model_dir": str(saved_dir.relative_to(repo_root)).replace("\\", "/"),
        "saved_model_size_mb": saved_size_mb,
        "training_duration_sec": train_duration_sec,
        "warmup": warmup_hist,
        "finetune": finetune_hist,
        "validation_metrics": {
            "accuracy": round(val_acc, 4),
            "macro_f1": round(val_macro_f1, 4),
            "weighted_f1": round(val_weighted_f1, 4),
            "per_class_recall": {c: round(float(val_report[c]["recall"]), 4) for c in class_names},
            "per_class_f1": {c: round(float(val_report[c]["f1-score"]), 4) for c in class_names},
        },
        "cpu_latency_ms": latency,
    }
    print(
        f"[{name}] DONE in {train_duration_sec}s | val_acc={val_acc:.4f} | "
        f"val_macro_f1={val_macro_f1:.4f} | val_weighted_f1={val_weighted_f1:.4f} | "
        f"size={saved_size_mb}MB | p50={latency['p50_ms']}ms"
    )
    return result


def write_training_report(summary: dict, reports_dir: Path) -> None:
    winner = summary["selected_model"]
    models = summary["models"]
    lines = [
        "# OLARA AI — Model Training & Validation Comparison Report (Phase 6)",
        "",
        f"**Seed:** `{summary['seed']}` | **Input:** `{summary['image_size']}×{summary['image_size']}×3` (`[-1, 1]`) | **Batch Size:** `{summary['batch_size']}`  ",
        "**Selection Policy:** Winner selected strictly on **validation** Macro F1, per-class recall, SavedModel footprint, and CPU inference latency. Test set remained 100% untouched.",
        "",
        "## 1. Architecture Comparison (Validation Set)",
        "",
        "| Model | Total Params | SavedModel Size | Train Time | Val Accuracy | Val Macro F1 | Val Weighted F1 | CPU p50 Latency |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for m in models:
        vm = m["validation_metrics"]
        lat = m["cpu_latency_ms"]
        tag = " **(Selected)**" if m["model_name"] == winner else ""
        lines.append(
            f"| `{m['model_name']}`{tag} | {m['total_params']:,} | {m['saved_model_size_mb']} MB | {m['training_duration_sec']}s | "
            f"{vm['accuracy']:.4f} | **{vm['macro_f1']:.4f}** | {vm['weighted_f1']:.4f} | {lat['p50_ms']} ms |"
        )

    lines.extend([
        "",
        "## 2. Per-Class Validation Recall Comparison",
        "",
        "| Canonical Class | " + " | ".join(f"`{m['model_name']}`" for m in models) + " |",
        "| :--- | " + " | ".join(":---:" for _ in models) + " |",
    ])
    for cls in summary["class_names"]:
        vals = " | ".join(f"{m['validation_metrics']['per_class_recall'][cls]:.4f}" for m in models)
        lines.append(f"| `{cls}` | {vals} |")

    lines.extend([
        "",
        "## 3. Model Selection Decision",
        "",
        f"- **Selected Winner:** `{winner}`",
        f"- **Rationale:** {summary['selection_rationale']}",
    ])
    (reports_dir / "TRAINING_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="all", help="all, mobilenet_v2, or mobilenet_v3_small")
    parser.add_argument("--resume", action="store_true", help="Resume from saved checkpoints if present")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    cfg = yaml.safe_load((repo_root / "ai" / "config" / "training_config.yaml").read_text(encoding="utf-8"))
    set_global_seed(int(cfg["seed"]))

    train_ds, val_ds, class_names, class_weight_dict = build_datasets(cfg, repo_root)
    print(f"Classes ({len(class_names)}): {class_names}")
    print(f"Class weights: { {class_names[k]: round(v, 3) for k, v in class_weight_dict.items()} }")

    results = []
    for m_cfg in cfg["models"]:
        if args.model != "all" and m_cfg["name"] != args.model:
            continue
        res = train_single_model(m_cfg, cfg, train_ds, val_ds, class_names, class_weight_dict, repo_root, resume=args.resume)
        results.append(res)

    # Select winner based on validation Macro F1 (tie-breaker: smaller model size & faster latency)
    best = max(
        results,
        key=lambda r: (r["validation_metrics"]["macro_f1"], -r["saved_model_size_mb"], -r["cpu_latency_ms"]["p50_ms"]),
    )
    rationale = (
        f"Achieved highest validation Macro F1 ({best['validation_metrics']['macro_f1']:.4f}), "
        f"Weighted F1 ({best['validation_metrics']['weighted_f1']:.4f}), "
        f"with SavedModel size {best['saved_model_size_mb']} MB and CPU p50 latency {best['cpu_latency_ms']['p50_ms']} ms."
    )

    summary = {
        "schema_version": "1.0.0",
        "seed": int(cfg["seed"]),
        "image_size": int(cfg["image_size"]),
        "batch_size": int(cfg["batch_size"]),
        "class_names": class_names,
        "class_weights": {class_names[k]: round(v, 4) for k, v in class_weight_dict.items()},
        "models": results,
        "selected_model": best["model_name"],
        "selection_rationale": rationale,
    }

    summary_path = repo_root / "ai" / "models" / "tensorflow" / "training_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    write_training_report(summary, repo_root / "ai" / "reports")
    print(f"\nTraining complete! Winner: {best['model_name']} -> {summary_path}")


if __name__ == "__main__":
    main()
