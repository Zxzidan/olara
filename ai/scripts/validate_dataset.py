"""Step E1: Validate Option A approved local datasets strictly read-only.

Sources permitted under Option A (Strict Commercial Provenance):
  1. TrashNet (MIT): C:\\Users\\Thinkpad\\Downloads\\Trash Net\\dataset-resized
  2. RealWaste subset (CC BY 4.0, UCI ID 908): exact 524x524 images matching
     official RealWaste class prefixes inside C:\\Users\\Thinkpad\\Downloads\\New Trash\\new-dataset-trash-type-v2

All mostafaabla, aug_*, unattributed New Trash files, and Recycling dataset are excluded.

Outputs:
  - ai/datasets/metadata/validated_manifest.csv
  - ai/datasets/metadata/ood_textile_manifest.csv
"""

from __future__ import annotations

import csv
import hashlib
import os
import re
from collections import Counter
from pathlib import Path

from PIL import Image

TRASHNET_ROOT = Path(r"C:\Users\Thinkpad\Downloads\Trash Net\dataset-resized")
NEW_TRASH_ROOT = Path(r"C:\Users\Thinkpad\Downloads\New Trash\new-dataset-trash-type-v2")

REALWASTE_REGEX = re.compile(
    r"^(Cardboard|Food Organics|Glass|Metal|Miscellaneous Trash|Paper|Plastic|Textile Trash|Vegetation)_(\d+)\.jpg$"
)

TRASHNET_TO_CANONICAL = {
    "cardboard": "cardboard",
    "glass": "glass",
    "metal": "metal",
    "paper": "paper",
    "plastic": "plastic",
    "trash": "residual_trash",
}

REALWASTE_TO_CANONICAL = {
    "Cardboard": "cardboard",
    "Glass": "glass",
    "Metal": "metal",
    "Food Organics": "organic",
    "Vegetation": "organic",
    "Paper": "paper",
    "Plastic": "plastic",
    "Miscellaneous Trash": "residual_trash",
    "Textile Trash": "OOD_textile_trash",
}


def validate_image_file(fp: Path) -> tuple[bool, dict]:
    try:
        size_bytes = fp.stat().st_size
        raw = fp.read_bytes()
        sha256 = hashlib.sha256(raw).hexdigest()
        with Image.open(fp) as im:
            pil_format = im.format
            mode = im.mode
            width, height = im.size
            im.load()
        return True, {
            "size_bytes": size_bytes,
            "sha256": sha256,
            "pil_format": pil_format,
            "mode": mode,
            "width": width,
            "height": height,
        }
    except Exception as exc:
        return False, {"error": f"{type(exc).__name__}: {exc}"}


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    meta_dir = repo_root / "ai" / "datasets" / "metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)

    if not TRASHNET_ROOT.is_dir():
        raise FileNotFoundError(f"Missing TrashNet directory: {TRASHNET_ROOT}")
    if not NEW_TRASH_ROOT.is_dir():
        raise FileNotFoundError(f"Missing New Trash directory: {NEW_TRASH_ROOT}")

    rows: list[dict] = []
    ood_rows: list[dict] = []
    corrupted: list[str] = []
    excluded_new_trash = Counter()

    # 1. TrashNet (MIT)
    for folder in sorted(TRASHNET_ROOT.iterdir()):
        if not folder.is_dir():
            continue
        orig_label = folder.name
        canonical = TRASHNET_TO_CANONICAL.get(orig_label)
        if not canonical:
            continue
        for fp in sorted(folder.iterdir()):
            if not fp.is_file() or fp.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            ok, info = validate_image_file(fp)
            if not ok:
                corrupted.append(str(fp))
                continue
            rows.append({
                "source_dataset": "trash_net",
                "source_license": "MIT",
                "original_label": orig_label,
                "canonical_class": canonical,
                "abs_path": str(fp),
                "filename": fp.name,
                **info,
            })

    # 2. Verified RealWaste subset (CC BY 4.0) inside New Trash
    for folder in sorted(NEW_TRASH_ROOT.iterdir()):
        if not folder.is_dir():
            continue
        for fp in sorted(folder.iterdir()):
            if not fp.is_file():
                continue
            m = REALWASTE_REGEX.match(fp.name)
            if not m:
                excluded_new_trash["non_realwaste_or_aug_or_mostafaabla"] += 1
                continue
            rw_label = m.group(1)
            ok, info = validate_image_file(fp)
            if not ok:
                corrupted.append(str(fp))
                continue
            if (info["width"], info["height"]) != (524, 524):
                excluded_new_trash["dimension_mismatch_not_524x524"] += 1
                continue
            canonical = REALWASTE_TO_CANONICAL[rw_label]
            rec = {
                "source_dataset": "realwaste_subset",
                "source_license": "CC-BY-4.0",
                "original_label": rw_label,
                "canonical_class": canonical,
                "abs_path": str(fp),
                "filename": fp.name,
                **info,
            }
            if canonical == "OOD_textile_trash":
                ood_rows.append(rec)
            else:
                rows.append(rec)

    fieldnames = [
        "source_dataset",
        "source_license",
        "original_label",
        "canonical_class",
        "abs_path",
        "filename",
        "size_bytes",
        "sha256",
        "pil_format",
        "mode",
        "width",
        "height",
    ]

    val_csv = meta_dir / "validated_manifest.csv"
    with open(val_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    ood_csv = meta_dir / "ood_textile_manifest.csv"
    with open(ood_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(ood_rows)

    class_dist = Counter(r["canonical_class"] for r in rows)
    source_dist = Counter(r["source_dataset"] for r in rows)
    print(f"Validated active images: {len(rows)} -> {val_csv}")
    print(f"OOD Textile Trash holdout images: {len(ood_rows)} -> {ood_csv}")
    print(f"Corrupted images skipped: {len(corrupted)}")
    print(f"Excluded New Trash files: {dict(excluded_new_trash)}")
    print(f"By source: {dict(source_dist)}")
    print(f"By canonical class: {dict(sorted(class_dist.items()))}")


if __name__ == "__main__":
    main()
