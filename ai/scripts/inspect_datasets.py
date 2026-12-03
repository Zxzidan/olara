"""Read-only inspector for OLARA's three local datasets.

Scans:
  1. C:\\Users\\Thinkpad\\Downloads\\Recycling dataset
  2. C:\\Users\\Thinkpad\\Downloads\\New Trash
  3. C:\\Users\\Thinkpad\\Downloads\\Trash Net

Outputs:
  ai/reports/dataset_inventory.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import statistics
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from PIL import Image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff"}

DATASETS: dict[str, dict[str, Any]] = {
    "recycling_dataset": {
        "display_name": "Recycling Dataset (NawanolT/Garbage-Dataset)",
        "source_path": r"C:\Users\Thinkpad\Downloads\Recycling dataset",
        "upstream_repo": "https://github.com/NawanolT/Garbage-Dataset",
        "license_summary": "GitHub repository licensed under MIT; README states images originate from 12 public datasets, social media platforms, and original author photos.",
        "commercial_status": "REVIEW_REQUIRED_MIXED_PROVENANCE",
    },
    "new_trash": {
        "display_name": "New Trash Classification (new-dataset-trash-type-v2)",
        "source_path": r"C:\Users\Thinkpad\Downloads\New Trash",
        "upstream_repo": "Unattributed local compilation (contains mostafaabla, RealWaste, TrashNet, and aug_* files)",
        "license_summary": "No LICENSE file in local folder. Contains non-commercial web-scraped mostafaabla images (clothes, shoes, glass, biological, battery), RealWaste-prefixed items, TrashNet-style items, and 494 aug_* pre-augmented files.",
        "commercial_status": "CONTAINS_NON_COMMERCIAL_AND_AUGMENTED_LEAKAGE",
    },
    "trash_net": {
        "display_name": "TrashNet (dataset-resized)",
        "source_path": r"C:\Users\Thinkpad\Downloads\Trash Net",
        "upstream_repo": "https://github.com/garythung/trashnet",
        "license_summary": "MIT License (Gary Thung, 2017). Studio images on white posterboard; no brand/model releases on photographed packaging.",
        "commercial_status": "APPROVED_MIT_WITH_ATTRIBUTION",
    },
}


def compute_dhash(img: Image.Image, hash_size: int = 8) -> str:
    """Compute 64-bit difference hash (dHash) as 16-char hex string."""
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = list(gray.getdata())
    bits = 0
    bit_idx = 0
    stride = hash_size + 1
    for y in range(hash_size):
        row_offset = y * stride
        for x in range(hash_size):
            if pixels[row_offset + x + 1] > pixels[row_offset + x]:
                bits |= 1 << bit_idx
            bit_idx += 1
    return f"{bits:016x}"


def parse_class_and_split(dataset_key: str, rel_path: str) -> tuple[str | None, str]:
    """Extract (split, class_name) from relative image path."""
    parts = Path(rel_path).parts
    if dataset_key == "recycling_dataset":
        # train/<Class>/<file>
        if len(parts) >= 3:
            return parts[0], parts[1]
        return None, parts[0] if parts else "unknown"
    if dataset_key == "new_trash":
        # new-dataset-trash-type-v2/<class>/<file>
        if len(parts) >= 3:
            return None, parts[1]
        return None, parts[0] if parts else "unknown"
    if dataset_key == "trash_net":
        # dataset-resized/<class>/<file>
        if len(parts) >= 3:
            return None, parts[1]
        return None, parts[0] if parts else "unknown"
    return None, "unknown"


def normalize_coarse_label(raw_label: str) -> str:
    """Normalize raw folder name to coarse material group for cross-dataset conflict checks."""
    low = raw_label.lower()
    if low in {"cardboard"}:
        return "cardboard"
    if low in {"paper", "paper-white", "paper-other", "paper-milk_carton"}:
        return "paper"
    if low in {"glass"}:
        return "glass"
    if low in {"metal", "construction-metal"}:
        return "metal"
    if low in {"plastic"}:
        return "plastic"
    if low in {"trash", "other", "foam", "food", "organic"}:
        return "residual_other"
    if low in {"appliance", "e-waste"}:
        return "electronics"
    if low in {"textile"}:
        return "textile"
    return low


def inspect_single_image(args: tuple[str, str, str]) -> dict[str, Any]:
    """Read-only inspection of one image file."""
    dataset_key, root_str, rel_path = args
    fp = os.path.join(root_str, rel_path)
    size_bytes = 0
    sha256 = None
    pil_format = None
    mode = None
    width = None
    height = None
    dhash = None
    corrupted = False
    error_msg = None

    try:
        size_bytes = os.path.getsize(fp)
        with open(fp, "rb") as f:
            raw_bytes = f.read()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()

        with Image.open(fp) as im:
            pil_format = im.format
            mode = im.mode
            width, height = im.size
            im.load()
            dhash = compute_dhash(im)
    except Exception as exc:
        corrupted = True
        error_msg = f"{type(exc).__name__}: {exc}"

    split_name, class_name = parse_class_and_split(dataset_key, rel_path)
    return {
        "dataset": dataset_key,
        "rel_path": rel_path.replace("\\", "/"),
        "split": split_name,
        "class_name": class_name,
        "ext": os.path.splitext(rel_path)[1].lower(),
        "size_bytes": size_bytes,
        "sha256": sha256,
        "dhash": dhash,
        "pil_format": pil_format,
        "mode": mode,
        "width": width,
        "height": height,
        "corrupted": corrupted,
        "error": error_msg,
    }


def extract_prefix(filename: str) -> str:
    """Extract leading provenance prefix from filename."""
    m = re.match(r"^([A-Za-z_ -]+?)[_\s]*\d", filename)
    if m:
        return m.group(1).strip(" _")
    return "OTHER"


def main() -> None:
    t0 = time.perf_counter()
    repo_root = Path(__file__).resolve().parents[2]
    out_path = repo_root / "ai" / "reports" / "dataset_inventory.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    all_records: list[dict[str, Any]] = []
    dataset_summaries: dict[str, Any] = {}

    for key, meta in DATASETS.items():
        root = meta["source_path"]
        if not os.path.isdir(root):
            dataset_summaries[key] = {
                **meta,
                "exists": False,
                "error": f"Directory not found: {root}",
            }
            continue

        top_entries = sorted(os.listdir(root))
        ext_counts: Counter[str] = Counter()
        non_image_files: list[dict[str, Any]] = []
        image_tasks: list[tuple[str, str, str]] = []
        total_bytes = 0
        total_files = 0

        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                fp = os.path.join(dirpath, fn)
                rel = os.path.relpath(fp, root)
                total_files += 1
                sz = os.path.getsize(fp)
                total_bytes += sz
                ext = os.path.splitext(fn)[1].lower()
                ext_counts[ext] += 1
                if ext in IMAGE_EXTENSIONS:
                    image_tasks.append((key, root, rel))
                else:
                    non_image_files.append({
                        "rel_path": rel.replace("\\", "/"),
                        "size_bytes": sz,
                    })

        records: list[dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(inspect_single_image, t) for t in image_tasks]
            for fut in as_completed(futures):
                records.append(fut.result())

        all_records.extend(records)

        # Aggregate per-dataset statistics
        corrupted_files = [r["rel_path"] for r in records if r["corrupted"]]
        valid_records = [r for r in records if not r["corrupted"]]

        pil_formats = Counter(r["pil_format"] for r in valid_records)
        color_modes = Counter(r["mode"] for r in valid_records)
        dims = Counter((r["width"], r["height"]) for r in valid_records)
        widths = [r["width"] for r in valid_records if r["width"] is not None]
        heights = [r["height"] for r in valid_records if r["height"] is not None]
        sizes_kb = [r["size_bytes"] / 1024.0 for r in records]

        class_counts: Counter[str] = Counter()
        split_class_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        prefix_by_class: dict[str, Counter[str]] = defaultdict(Counter)

        for r in records:
            cls = r["class_name"]
            class_counts[cls] += 1
            if r["split"]:
                split_class_counts[r["split"]][cls] += 1
            if key == "new_trash":
                pref = extract_prefix(os.path.basename(r["rel_path"]))
                prefix_by_class[cls][pref] += 1

        # Within-dataset duplicates
        sha_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        dhash_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in valid_records:
            if r["sha256"]:
                sha_groups[r["sha256"]].append(r)
            if r["dhash"]:
                dhash_groups[r["dhash"]].append(r)

        within_exact_extra = sum(len(g) - 1 for g in sha_groups.values() if len(g) > 1)
        within_exact_clusters = sum(1 for g in sha_groups.values() if len(g) > 1)
        within_dhash_extra = sum(len(g) - 1 for g in dhash_groups.values() if len(g) > 1)
        within_dhash_clusters = sum(1 for g in dhash_groups.values() if len(g) > 1)

        within_cross_class_exact = []
        for h, g in sha_groups.items():
            classes_in_g = sorted({x["class_name"] for x in g})
            if len(classes_in_g) > 1:
                within_cross_class_exact.append({
                    "sha256": h[:16],
                    "classes": classes_in_g,
                    "sample_paths": [x["rel_path"] for x in g[:4]],
                })

        within_cross_class_dhash = 0
        for h, g in dhash_groups.items():
            classes_in_g = {x["class_name"] for x in g}
            if len(classes_in_g) > 1:
                within_cross_class_dhash += 1

        readme_preview = None
        for nif in non_image_files:
            if nif["rel_path"].lower().endswith("readme.md"):
                readme_full = os.path.join(root, nif["rel_path"].replace("/", os.sep))
                with open(readme_full, encoding="utf-8", errors="replace") as rf:
                    readme_preview = rf.read()[:2000]

        summary: dict[str, Any] = {
            **meta,
            "exists": True,
            "top_level_entries": top_entries,
            "total_files": total_files,
            "total_image_files": len(records),
            "total_size_mb": round(total_bytes / (1024 * 1024), 2),
            "extensions": dict(ext_counts),
            "non_image_files": non_image_files,
            "has_annotation_files": False,
            "annotation_format": "folder_per_class" if key != "recycling_dataset" else "pre_split_train_val_test_folder_per_class",
            "class_count": len(class_counts),
            "class_counts": dict(sorted(class_counts.items())),
            "split_class_counts": {sp: dict(sorted(cc.items())) for sp, cc in sorted(split_class_counts.items())},
            "corrupted_count": len(corrupted_files),
            "corrupted_samples": corrupted_files[:50],
            "pil_formats": dict(pil_formats),
            "color_modes": dict(color_modes),
            "dimensions_summary": {
                "min_width": min(widths) if widths else None,
                "median_width": int(statistics.median(widths)) if widths else None,
                "max_width": max(widths) if widths else None,
                "min_height": min(heights) if heights else None,
                "median_height": int(statistics.median(heights)) if heights else None,
                "max_height": max(heights) if heights else None,
                "top_10_dimensions": [
                    {"width": w, "height": h, "count": cnt}
                    for (w, h), cnt in dims.most_common(10)
                ],
            },
            "file_size_kb_summary": {
                "min_kb": round(min(sizes_kb), 2) if sizes_kb else None,
                "median_kb": round(statistics.median(sizes_kb), 2) if sizes_kb else None,
                "mean_kb": round(statistics.mean(sizes_kb), 2) if sizes_kb else None,
                "max_kb": round(max(sizes_kb), 2) if sizes_kb else None,
            },
            "within_dataset_duplicates": {
                "exact_sha256_clusters": within_exact_clusters,
                "exact_sha256_extra_copies": within_exact_extra,
                "exact_dhash_clusters": within_dhash_clusters,
                "exact_dhash_extra_copies": within_dhash_extra,
                "cross_class_exact_conflicts": within_cross_class_exact[:30],
                "cross_class_exact_conflict_count": len(within_cross_class_exact),
                "cross_class_dhash_conflict_count": within_cross_class_dhash,
            },
            "readme_excerpt": readme_preview,
        }
        if key == "new_trash":
            summary["provenance_filename_prefixes"] = {
                cls: dict(cnts.most_common(20))
                for cls, cnts in sorted(prefix_by_class.items())
            }
            summary["aug_prefixed_count"] = sum(
                1 for r in records if os.path.basename(r["rel_path"]).lower().startswith("aug_")
            )
        dataset_summaries[key] = summary

    # Cross-dataset overlap analysis
    global_sha: dict[str, list[dict[str, Any]]] = defaultdict(list)
    global_dhash: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in all_records:
        if r["corrupted"]:
            continue
        if r["sha256"]:
            global_sha[r["sha256"]].append(r)
        if r["dhash"]:
            global_dhash[r["dhash"]].append(r)

    pairwise_sha: Counter[tuple[str, str]] = Counter()
    pairwise_dhash: Counter[tuple[str, str]] = Counter()
    cross_dataset_label_conflicts = []

    for h, items in global_sha.items():
        ds_set = sorted({x["dataset"] for x in items})
        if len(ds_set) > 1:
            for i in range(len(ds_set)):
                for j in range(i + 1, len(ds_set)):
                    pairwise_sha[(ds_set[i], ds_set[j])] += 1
            coarse = sorted({normalize_coarse_label(x["class_name"]) for x in items})
            if len(coarse) > 1:
                cross_dataset_label_conflicts.append({
                    "hash_type": "sha256",
                    "hash": h[:16],
                    "entries": [
                        {"dataset": x["dataset"], "class": x["class_name"], "rel_path": x["rel_path"]}
                        for x in items[:6]
                    ],
                })

    for h, items in global_dhash.items():
        ds_set = sorted({x["dataset"] for x in items})
        if len(ds_set) > 1:
            for i in range(len(ds_set)):
                for j in range(i + 1, len(ds_set)):
                    pairwise_dhash[(ds_set[i], ds_set[j])] += 1
            coarse = sorted({normalize_coarse_label(x["class_name"]) for x in items})
            if len(coarse) > 1 and len(cross_dataset_label_conflicts) < 50:
                cross_dataset_label_conflicts.append({
                    "hash_type": "dhash",
                    "hash": h,
                    "entries": [
                        {"dataset": x["dataset"], "class": x["class_name"], "rel_path": x["rel_path"]}
                        for x in items[:6]
                    ],
                })

    disk = shutil.disk_usage("C:\\")
    elapsed = round(time.perf_counter() - t0, 2)

    inventory = {
        "schema_version": "1.0.0",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "inspection_duration_sec": elapsed,
        "disk_c_summary": {
            "total_gb": round(disk.total / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
            "total_raw_datasets_mb": round(
                sum(d.get("total_size_mb", 0) for d in dataset_summaries.values()), 2
            ),
        },
        "total_images_across_all_datasets": sum(
            d.get("total_image_files", 0) for d in dataset_summaries.values()
        ),
        "datasets": dataset_summaries,
        "cross_dataset_overlap": {
            "pairwise_exact_sha256_clusters": {
                f"{a}__vs__{b}": cnt for (a, b), cnt in sorted(pairwise_sha.items())
            },
            "pairwise_exact_dhash_clusters": {
                f"{a}__vs__{b}": cnt for (a, b), cnt in sorted(pairwise_dhash.items())
            },
            "cross_dataset_coarse_label_conflict_samples": cross_dataset_label_conflicts[:30],
            "cross_dataset_coarse_label_conflict_sample_count": len(cross_dataset_label_conflicts),
        },
    }

    with open(out_path, "w", encoding="utf-8") as out_f:
        json.dump(inventory, out_f, indent=2, ensure_ascii=False)

    print(f"Inspection completed in {elapsed}s -> {out_path}")
    print(f"Total images: {inventory['total_images_across_all_datasets']}")
    for dk, dv in dataset_summaries.items():
        dup = dv.get("within_dataset_duplicates", {})
        print(
            f"  {dk}: {dv.get('total_image_files')} imgs, {dv.get('total_size_mb')} MB, "
            f"corrupt={dv.get('corrupted_count')}, "
            f"sha_extra={dup.get('exact_sha256_extra_copies')}, "
            f"dhash_extra={dup.get('exact_dhash_extra_copies')}, "
            f"sha_conflicts={dup.get('cross_class_exact_conflict_count')}"
        )
    print("Cross-dataset SHA256 overlaps:", inventory["cross_dataset_overlap"]["pairwise_exact_sha256_clusters"])
    print("Cross-dataset dHash overlaps:", inventory["cross_dataset_overlap"]["pairwise_exact_dhash_clusters"])


if __name__ == "__main__":
    main()
