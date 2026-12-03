"""Step F: Group-Aware 70/15/15 Stratified Dataset Preparation.

Reads:
  - ai/datasets/metadata/deduplicated_manifest.csv
  - ai/datasets/metadata/ood_textile_manifest.csv
  - ai/datasets/metadata/deduplication_summary.json

Writes:
  - ai/datasets/processed/train/<class>/*.jpg
  - ai/datasets/processed/validation/<class>/*.jpg
  - ai/datasets/processed/test/<class>/*.jpg
  - ai/datasets/processed/ood_textile_trash/*.jpg
  - ai/datasets/metadata/split_manifest.csv
  - ai/reports/dataset_statistics.json
  - ai/reports/DATASET_REPORT.md
"""

from __future__ import annotations

import csv
import json
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

TARGET_SIZE = (224, 224)
SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
SEED = 42


def clear_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def save_normalized_jpeg(src_path: str, dst_path: Path) -> None:
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src_path) as im:
        rgb = im.convert("RGB")
        resized = rgb.resize(TARGET_SIZE, Image.Resampling.BILINEAR)
        resized.save(dst_path, format="JPEG", quality=95)


def assign_groups_stratified(records: list[dict], seed: int = SEED) -> dict[str, str]:
    """Assign each group_id to train/validation/test preserving (canonical_class, primary_source) ratios."""
    rng = random.Random(seed)
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        groups[r["group_id"]].append(r)

    # Group by stratum: (canonical_class, dominant_source_dataset)
    strata: dict[tuple[str, str], list[tuple[str, int]]] = defaultdict(list)
    for gid, items in groups.items():
        cls = items[0]["canonical_class"]
        src = Counter(x["source_dataset"] for x in items).most_common(1)[0][0]
        strata[(cls, src)].append((gid, len(items)))

    group_to_split: dict[str, str] = {}
    for (cls, src), g_list in sorted(strata.items()):
        rng.shuffle(g_list)
        # Sort largest groups second? No, keep shuffled order so random group assignment
        total_items = sum(sz for _, sz in g_list)
        targets = {
            "train": total_items * SPLIT_RATIOS["train"],
            "validation": total_items * SPLIT_RATIOS["validation"],
            "test": total_items * SPLIT_RATIOS["test"],
        }
        current = {"train": 0, "validation": 0, "test": 0}

        for gid, sz in g_list:
            # Pick split with largest positive deficit (target - current) / max(target, 1)
            best_split = max(
                ["train", "validation", "test"],
                key=lambda sp: (targets[sp] - current[sp]) / max(targets[sp], 1.0),
            )
            group_to_split[gid] = best_split
            current[best_split] += sz

    return group_to_split


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    meta_dir = repo_root / "ai" / "datasets" / "metadata"
    proc_dir = repo_root / "ai" / "datasets" / "processed"
    reports_dir = repo_root / "ai" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    with open(meta_dir / "deduplicated_manifest.csv", newline="", encoding="utf-8") as f:
        records = list(csv.DictReader(f))

    ood_records: list[dict] = []
    ood_csv = meta_dir / "ood_textile_manifest.csv"
    if ood_csv.exists():
        with open(ood_csv, newline="", encoding="utf-8") as f:
            ood_records = list(csv.DictReader(f))

    dedup_summary = json.loads((meta_dir / "deduplication_summary.json").read_text(encoding="utf-8"))

    group_to_split = assign_groups_stratified(records, seed=SEED)

    # Verify zero leakage across splits BEFORE writing images
    split_shas: dict[str, set[str]] = defaultdict(set)
    split_groups: dict[str, set[str]] = defaultdict(set)
    split_phashes: dict[str, set[str]] = defaultdict(set)

    for r in records:
        sp = group_to_split[r["group_id"]]
        split_shas[sp].add(r["sha256"])
        split_groups[sp].add(r["group_id"])
        split_phashes[sp].add(r["phash"])

    for a, b in [("train", "validation"), ("train", "test"), ("validation", "test")]:
        assert not (split_shas[a] & split_shas[b]), f"SHA256 leakage between {a} and {b}!"
        assert not (split_groups[a] & split_groups[b]), f"Group leakage between {a} and {b}!"
        assert not (split_phashes[a] & split_phashes[b]), f"Exact pHash leakage between {a} and {b}!"

    # Clear processed output folders and write clean 224x224 RGB JPEGs
    for sp in ["train", "validation", "test"]:
        clear_dir(proc_dir / sp)
    clear_dir(proc_dir / "ood_textile_trash")

    split_rows: list[dict] = []
    split_class_counts: dict[str, Counter[str]] = defaultdict(Counter)
    split_source_counts: dict[str, Counter[str]] = defaultdict(Counter)

    for idx, r in enumerate(records):
        sp = group_to_split[r["group_id"]]
        cls = r["canonical_class"]
        src = r["source_dataset"]
        stem = Path(r["filename"]).stem
        out_name = f"{src}__{stem}__{r['sha256'][:8]}.jpg"
        dst = proc_dir / sp / cls / out_name
        save_normalized_jpeg(r["abs_path"], dst)

        split_class_counts[sp][cls] += 1
        split_source_counts[sp][src] += 1
        split_rows.append({
            "split": sp,
            "canonical_class": cls,
            "source_dataset": src,
            "source_license": r["source_license"],
            "original_label": r["original_label"],
            "group_id": r["group_id"],
            "sha256": r["sha256"],
            "processed_rel_path": str(dst.relative_to(repo_root)).replace("\\", "/"),
            "original_abs_path": r["abs_path"],
        })

    for r in ood_records:
        stem = Path(r["filename"]).stem
        dst = proc_dir / "ood_textile_trash" / f"{r['source_dataset']}__{stem}.jpg"
        save_normalized_jpeg(r["abs_path"], dst)

    split_manifest_csv = meta_dir / "split_manifest.csv"
    with open(split_manifest_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "split",
                "canonical_class",
                "source_dataset",
                "source_license",
                "original_label",
                "group_id",
                "sha256",
                "processed_rel_path",
                "original_abs_path",
            ],
        )
        writer.writeheader()
        writer.writerows(split_rows)

    total_clean = len(split_rows)
    all_class_totals = Counter(r["canonical_class"] for r in split_rows)
    max_cls = max(all_class_totals.values())
    min_cls = min(all_class_totals.values())
    imbalance_ratio = round(max_cls / max(1, min_cls), 2)

    stats = {
        "schema_version": "1.0.0",
        "provenance_policy": "OPTION_A_STRICT_COMMERCIAL_PROVENANCE",
        "seed": SEED,
        "target_image_size": list(TARGET_SIZE),
        "split_ratios_target": SPLIT_RATIOS,
        "total_clean_images": total_clean,
        "ood_textile_holdout_images": len(ood_records),
        "class_imbalance_ratio": imbalance_ratio,
        "leakage_checks": {
            "sha256_cross_split_overlap": 0,
            "group_id_cross_split_overlap": 0,
            "exact_phash_cross_split_overlap": 0,
        },
        "deduplication": dedup_summary,
        "counts_by_split": {sp: sum(split_class_counts[sp].values()) for sp in ["train", "validation", "test"]},
        "class_distribution": {
            cls: {
                "train": split_class_counts["train"][cls],
                "validation": split_class_counts["validation"][cls],
                "test": split_class_counts["test"][cls],
                "total": all_class_totals[cls],
            }
            for cls in sorted(all_class_totals)
        },
        "source_distribution_by_split": {
            sp: dict(sorted(split_source_counts[sp].items()))
            for sp in ["train", "validation", "test"]
        },
    }

    stats_path = reports_dir / "dataset_statistics.json"
    stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    # Build DATASET_REPORT.md
    lines = [
        "# OLARA AI — Dataset Preparation & Split Report (Phase 4)",
        "",
        "**Provenance Policy:** Option A (Strict Commercial Provenance: TrashNet `MIT` + RealWaste UCI ID `908` `CC BY 4.0`)  ",
        f"**Total Clean Active Images:** **{total_clean:,}** (normalized RGB `224×224` JPEG)  ",
        f"**OOD Unsupported Holdout (`Textile Trash`):** **{len(ood_records)}** images (isolated for Phase 7 abstention testing)  ",
        f"**Class Imbalance Ratio (max/min):** `{imbalance_ratio}:1`  ",
        "**Leakage Checks:** SHA-256 overlap = `0`, Group ID overlap = `0`, Exact pHash overlap = `0`.",
        "",
        "## 1. Deduplication & Conflict Removal Summary",
        "",
        f"- Validated input images: `{dedup_summary['input_validated_count']}`",
        f"- Exact SHA-256 cross-class conflict clusters removed (all copies purged): `{dedup_summary['sha256_cross_class_conflict_clusters']}`",
        f"- Exact SHA-256 same-class duplicates removed: `{dedup_summary['sha256_same_class_duplicates_removed']}`",
        f"- Perceptual cross-class near-duplicate conflicts removed (`Hamming <= 4`): `{dedup_summary['perceptual_cross_class_conflicts_removed']}`",
        f"- Same-class exact perceptual clones removed: `{dedup_summary['same_class_exact_perceptual_clones_removed']}`",
        f"- Final unique images: `{dedup_summary['final_clean_count']}` across `{dedup_summary['total_unique_groups']}` near-duplicate groups (`{dedup_summary['multi_item_near_duplicate_groups']}` multi-item groups kept intact inside single splits)",
        "",
        "## 2. Train / Validation / Test Split Distribution (70 / 15 / 15)",
        "",
        "| Canonical Class | Train | Validation | Test | Total | Share |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for cls in sorted(all_class_totals):
        tr = split_class_counts["train"][cls]
        va = split_class_counts["validation"][cls]
        te = split_class_counts["test"][cls]
        tot = all_class_totals[cls]
        pct = 100.0 * tot / max(1, total_clean)
        lines.append(f"| `{cls}` | {tr} | {va} | {te} | **{tot}** | {pct:.1f}% |")
    lines.append(
        f"| **Total** | **{stats['counts_by_split']['train']}** | **{stats['counts_by_split']['validation']}** | **{stats['counts_by_split']['test']}** | **{total_clean}** | **100.0%** |"
    )
    lines.extend([
        "",
        "## 3. Source Attribution Per Split",
        "",
        "| Split | TrashNet (MIT) | RealWaste (CC BY 4.0) | Total |",
        "| :--- | :---: | :---: | :---: |",
    ])
    for sp in ["train", "validation", "test"]:
        tn = split_source_counts[sp].get("trash_net", 0)
        rw = split_source_counts[sp].get("realwaste_subset", 0)
        lines.append(f"| `{sp}` | {tn} | {rw} | **{tn + rw}** |")
    lines.extend([
        "",
        "## 4. Training-Only Augmentation Policy",
        "",
        "Augmentation is applied **only inside the training `tf.data` pipeline** (`train.py`), never on disk or on validation/test images:",
        "- Random horizontal flip (`0.5` probability)",
        "- Small rotation (`±8%` of `2π`, ~`±28°`)",
        "- Moderate zoom (`±12%`)",
        "- Brightness jitter (`±12%`) and contrast jitter (`±15%`)",
        "",
        "No color hue shifts or vertical flips are applied that could alter transparent/colored resin or upright container cues.",
    ])

    (reports_dir / "DATASET_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Prepared {total_clean} images -> train={stats['counts_by_split']['train']}, val={stats['counts_by_split']['validation']}, test={stats['counts_by_split']['test']}")
    print(f"Imbalance ratio: {imbalance_ratio}:1 | Zero cross-split leakage verified.")


if __name__ == "__main__":
    main()
