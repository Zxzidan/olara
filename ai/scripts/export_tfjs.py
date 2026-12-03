"""Step I1: Export Selected TensorFlow SavedModel to TensorFlow.js GraphModel.

Exports:
  - ai/models/tensorflowjs/<winner>/
  - public/models/olara-waste-model/
    - model.json
    - group1-shard*.bin
    - metadata.json (classes, OLARA ID mappings, calibration, preprocessing, provenance)
"""

from __future__ import annotations

import json
import shutil
import sys
import types
from pathlib import Path

# Stub Linux-only / optional converter imports so Windows tensorflowjs runs cleanly
sys.modules["tensorflow_decision_forests"] = types.ModuleType("tensorflow_decision_forests")
_jax_conv = types.ModuleType("tensorflowjs.converters.jax_conversion")
_jax_conv.convert_jax = None
sys.modules["tensorflowjs.converters.jax_conversion"] = _jax_conv

from tensorflowjs.converters import tf_saved_model_conversion_v2
from tensorflowjs.converters.tf_saved_model_conversion_v2 import convert_tf_saved_model

# Prevent TF 2.18 Grappler 'remap' pass from fusing HardSwish into _FusedConv2D('_FusedHardSwish'),
# which is not implemented in @tensorflow/tfjs 4.22.0 WebGL backend.
_orig_run_grappler = tf_saved_model_conversion_v2._run_grappler


def _run_grappler_no_hardswish_fusion(config, graph_def, graph, signature_def):
    opts = list(config.graph_options.rewrite_options.optimizers)
    if "remap" in opts:
        config.graph_options.rewrite_options.optimizers[:] = [o for o in opts if o != "remap"]
    return _orig_run_grappler(config, graph_def, graph, signature_def)


tf_saved_model_conversion_v2._run_grappler = _run_grappler_no_hardswish_fusion


def get_dir_size_mb(path: Path) -> float:
    return round(sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) / (1024 * 1024), 2)


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    summary = json.loads((repo_root / "ai" / "models" / "tensorflow" / "training_summary.json").read_text(encoding="utf-8"))
    eval_metrics = json.loads((repo_root / "ai" / "evaluation" / "metrics.json").read_text(encoding="utf-8"))
    label_map = json.loads((repo_root / "ai" / "labels" / "olara_label_mapping.json").read_text(encoding="utf-8"))
    dataset_stats = json.loads((repo_root / "ai" / "reports" / "dataset_statistics.json").read_text(encoding="utf-8"))

    winner = summary["selected_model"]
    winner_train = next(m for m in summary["models"] if m["model_name"] == winner)
    winner_eval = eval_metrics["models"][winner]

    saved_model_dir = repo_root / winner_train["saved_model_dir"]
    tfjs_archive_dir = repo_root / "ai" / "models" / "tensorflowjs" / winner
    public_model_dir = repo_root / "public" / "models" / "olara-waste-model"

    for d in [tfjs_archive_dir, public_model_dir]:
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    print(f"Converting {saved_model_dir} -> {public_model_dir} (TFJS GraphModel)...")
    convert_tf_saved_model(
        saved_model_dir=str(saved_model_dir),
        output_dir=str(public_model_dir),
        signature_def="serving_default",
        saved_model_tags="serve",
        weight_shard_size_bytes=4 * 1024 * 1024,
    )

    # Mirror exact TFJS artifacts to ai/models/tensorflowjs/<winner>
    for item in public_model_dir.iterdir():
        if item.is_file():
            shutil.copy2(item, tfjs_archive_dir / item.name)

    canonical_by_name = {c["canonical_class"]: c for c in label_map["canonical_training_classes"]}
    ordered_classes = []
    for idx, cls_name in enumerate(summary["class_names"]):
        meta = canonical_by_name[cls_name]
        ordered_classes.append({
            "index": idx,
            "canonical_class": cls_name,
            "display_label_id": meta["display_label_id"],
            "mapping_type": meta["mapping_type"],
            "primary_official_id": meta["primary_official_id"],
            "primary_official_name": meta["primary_official_name"],
            "candidate_official_ids": meta["candidate_official_ids"],
            "requires_user_confirmation": meta["requires_user_confirmation"],
            "notes": meta["notes"],
        })

    insufficient_ids = [
        m["official_id"] for m in label_map["official_materials"] if m["training_eligibility"] == "INSUFFICIENT_DATA"
    ]

    metadata = {
        "schema_version": "1.0.0",
        "model_version": "olara-waste-v1.0.0-option-a",
        "architecture": winner_train["backbone"],
        "model_name": winner,
        "format": "graph_model",
        "model_url": "/models/olara-waste-model/model.json",
        "input_shape": [1, int(summary["image_size"]), int(summary["image_size"]), 3],
        "preprocessing": {
            "color_space": "RGB",
            "resize_method": "bilinear",
            "dtype": "float32",
            "scale": 1.0 / 127.5,
            "offset": -1.0,
            "range": [-1.0, 1.0],
            "formula": "(pixel / 127.5) - 1.0",
        },
        "calibration": {
            "temperature": winner_eval["calibration"]["temperature"],
            "high_confidence_threshold": winner_eval["calibration"]["thresholds"]["high"],
            "medium_confidence_threshold": winner_eval["calibration"]["thresholds"]["medium"],
            "policy": {
                "high": "Display supported prediction (prompt variant selection if requires_user_confirmation=true).",
                "medium": "Display tentative prediction + top alternatives and request manual confirmation.",
                "low": "Return unknown/unsupported abstention; never fabricate material or price.",
            },
        },
        "classes": ordered_classes,
        "unsupported_policy": {
            "total_official_olara_materials": 54,
            "insufficient_data_official_ids_count": len(insufficient_ids),
            "insufficient_data_official_ids": insufficient_ids,
            "non_visual_service_id": 55,
            "note": "Materials marked INSUFFICIENT_DATA are selectable manually in OLARA UI and are never fabricated by the vision model.",
        },
        "provenance": {
            "policy": "OPTION_A_STRICT_COMMERCIAL_PROVENANCE",
            "datasets": label_map["approved_local_sources"],
            "excluded_datasets": label_map["excluded_local_sources"],
            "total_clean_images": dataset_stats["total_clean_images"],
            "splits": dataset_stats["counts_by_split"],
        },
        "evaluation_summary": {
            "test_accuracy": winner_eval["test_metrics"]["accuracy"],
            "test_macro_f1": winner_eval["test_metrics"]["macro_f1"],
            "test_weighted_f1": winner_eval["test_metrics"]["weighted_f1"],
            "test_ece_calibrated": winner_eval["calibration"]["test_ece_calibrated"],
            "tfjs_bundle_size_mb": get_dir_size_mb(public_model_dir),
        },
    }

    (public_model_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (tfjs_archive_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"TFJS export successful! Size={metadata['evaluation_summary']['tfjs_bundle_size_mb']} MB -> {public_model_dir}")


if __name__ == "__main__":
    main()
