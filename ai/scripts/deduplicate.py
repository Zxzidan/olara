"""Step E2: Exact & Perceptual Deduplication + Cross-Class Conflict Removal.

Reads:  ai/datasets/metadata/validated_manifest.csv
Writes: ai/datasets/metadata/deduplicated_manifest.csv
        ai/datasets/metadata/deduplication_summary.json

Rules:
  1. Compute 64-bit pHash and dHash using imagehash.
  2. Exact SHA-256 duplicates:
     - If they span conflicting canonical classes, REMOVE ALL involved copies.
     - If same canonical class, keep 1 deterministic copy (prefer RealWaste/TrashNet sorted path).
  3. Perceptual near-duplicates (pHash Hamming <= 4 OR dHash Hamming <= 4):
     - If a near-duplicate cluster spans conflicting canonical classes, REMOVE ALL copies in the conflict cluster.
     - For same-class near-duplicates (Hamming <= 6), assign a shared `group_id` via Union-Find so
       near-duplicate variants NEVER leak across train / validation / test splits.
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import imagehash
from PIL import Image

CONFLICT_HAMMING_THRESHOLD = 4
GROUP_HAMMING_THRESHOLD = 6


class UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if ra < rb:
                self.parent[rb] = ra
            else:
                self.parent[ra] = rb


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    meta_dir = repo_root / "ai" / "datasets" / "metadata"
    in_csv = meta_dir / "validated_manifest.csv"

    with open(in_csv, newline="", encoding="utf-8") as f:
        records = list(csv.DictReader(f))

    print(f"Loaded {len(records)} validated records. Computing pHash & dHash...")
    for rec in records:
        with Image.open(rec["abs_path"]) as im:
            rgb = im.convert("RGB")
            rec["phash_obj"] = imagehash.phash(rgb)
            rec["dhash_obj"] = imagehash.dhash(rgb)
            rec["phash"] = str(rec["phash_obj"])
            rec["dhash"] = str(rec["dhash_obj"])

    # Phase 1: Exact SHA-256 handling
    sha_groups: dict[str, list[int]] = defaultdict(list)
    for idx, rec in enumerate(records):
        sha_groups[rec["sha256"]].append(idx)

    dropped_indices: set[int] = set()
    sha_conflict_records = []
    sha_exact_dupes_removed = 0

    for sha, idxs in sha_groups.items():
        if len(idxs) <= 1:
            continue
        classes = sorted({records[i]["canonical_class"] for i in idxs})
        if len(classes) > 1:
            # Remove ALL copies involved in a cross-class exact conflict
            for i in idxs:
                dropped_indices.add(i)
            sha_conflict_records.append({
                "sha256": sha[:16],
                "classes": classes,
                "files": [f"{records[i]['source_dataset']}/{records[i]['original_label']}/{records[i]['filename']}" for i in idxs],
            })
        else:
            # Keep deterministic first sorted by source+filename, drop extras
            idxs_sorted = sorted(idxs, key=lambda i: (records[i]["source_dataset"], records[i]["filename"]))
            for i in idxs_sorted[1:]:
                dropped_indices.add(i)
                sha_exact_dupes_removed += 1

    surviving = [i for i in range(len(records)) if i not in dropped_indices]
    print(f"After SHA-256 phase: {len(surviving)} surviving (conflicts removed={len(sha_conflict_records)} clusters, exact dupes removed={sha_exact_dupes_removed})")

    # Phase 2: Perceptual near-duplicate conflict detection & group clustering (O(N^2) on ~4.8k is ~11M pairs -> < 3s with integer XOR popcount)
    n = len(surviving)
    phash_ints = [int(records[i]["phash"], 16) for i in surviving]
    dhash_ints = [int(records[i]["dhash"], 16) for i in surviving]
    classes_arr = [records[i]["canonical_class"] for i in surviving]

    conflict_pairs = []
    near_dupe_conflict_local_indices: set[int] = set()

    for a in range(n):
        pa = phash_ints[a]
        da = dhash_ints[a]
        ca = classes_arr[a]
        for b in range(a + 1, n):
            ph_dist = (pa ^ phash_ints[b]).bit_count()
            dh_dist = (da ^ dhash_ints[b]).bit_count()
            if ph_dist <= CONFLICT_HAMMING_THRESHOLD or dh_dist <= CONFLICT_HAMMING_THRESHOLD:
                if ca != classes_arr[b]:
                    near_dupe_conflict_local_indices.add(a)
                    near_dupe_conflict_local_indices.add(b)
                    conflict_pairs.append({
                        "phash_dist": ph_dist,
                        "dhash_dist": dh_dist,
                        "a": f"{records[surviving[a]]['canonical_class']}:{records[surviving[a]]['filename']}",
                        "b": f"{records[surviving[b]]['canonical_class']}:{records[surviving[b]]['filename']}",
                    })

    # Drop perceptual cross-class conflict samples
    clean_indices = [surviving[k] for k in range(n) if k not in near_dupe_conflict_local_indices]

    # Phase 3: Group remaining same-class near-duplicates (hamming <= GROUP_HAMMING_THRESHOLD)
    m = len(clean_indices)
    uf = UnionFind(m)
    c_phash = [int(records[i]["phash"], 16) for i in clean_indices]
    c_dhash = [int(records[i]["dhash"], 16) for i in clean_indices]

    same_class_links = 0
    for a in range(m):
        pa = c_phash[a]
        da = c_dhash[a]
        for b in range(a + 1, m):
            if (pa ^ c_phash[b]).bit_count() <= GROUP_HAMMING_THRESHOLD or (da ^ c_dhash[b]).bit_count() <= GROUP_HAMMING_THRESHOLD:
                uf.union(a, b)
                same_class_links += 1

    # Assign group IDs and optionally collapse exact perceptual clones (dist == 0 within same class)
    exact_perceptual_dropped = 0
    seen_exact_perceptual: set[tuple[str, str, str]] = set()
    final_rows: list[dict] = []

    for local_idx, orig_idx in enumerate(clean_indices):
        rec = records[orig_idx]
        key_exact = (rec["canonical_class"], rec["phash"], rec["dhash"])
        if key_exact in seen_exact_perceptual:
            exact_perceptual_dropped += 1
            continue
        seen_exact_perceptual.add(key_exact)

        root_id = uf.find(local_idx)
        final_rows.append({
            "source_dataset": rec["source_dataset"],
            "source_license": rec["source_license"],
            "original_label": rec["original_label"],
            "canonical_class": rec["canonical_class"],
            "group_id": f"grp_{rec['canonical_class']}_{root_id}",
            "abs_path": rec["abs_path"],
            "filename": rec["filename"],
            "size_bytes": rec["size_bytes"],
            "sha256": rec["sha256"],
            "phash": rec["phash"],
            "dhash": rec["dhash"],
            "width": rec["width"],
            "height": rec["height"],
        })

    out_csv = meta_dir / "deduplicated_manifest.csv"
    fieldnames = [
        "source_dataset",
        "source_license",
        "original_label",
        "canonical_class",
        "group_id",
        "abs_path",
        "filename",
        "size_bytes",
        "sha256",
        "phash",
        "dhash",
        "width",
        "height",
    ]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(final_rows)

    group_sizes = Counter(r["group_id"] for r in final_rows)
    multi_item_groups = sum(1 for g, cnt in group_sizes.items() if cnt > 1)
    class_counts = Counter(r["canonical_class"] for r in final_rows)
    source_counts = Counter(r["source_dataset"] for r in final_rows)

    summary = {
        "input_validated_count": len(records),
        "sha256_cross_class_conflict_clusters": len(sha_conflict_records),
        "sha256_cross_class_conflict_details": sha_conflict_records,
        "sha256_same_class_duplicates_removed": sha_exact_dupes_removed,
        "perceptual_cross_class_conflicts_removed": len(near_dupe_conflict_local_indices),
        "perceptual_cross_class_conflict_samples": conflict_pairs[:30],
        "same_class_exact_perceptual_clones_removed": exact_perceptual_dropped,
        "final_clean_count": len(final_rows),
        "total_unique_groups": len(group_sizes),
        "multi_item_near_duplicate_groups": multi_item_groups,
        "same_class_near_duplicate_links": same_class_links,
        "final_counts_by_class": dict(sorted(class_counts.items())),
        "final_counts_by_source": dict(sorted(source_counts.items())),
    }

    summary_path = meta_dir / "deduplication_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"Deduplication complete: {len(records)} -> {len(final_rows)} clean images ({len(group_sizes)} groups, {multi_item_groups} near-dup groups)")
    print(f"Final class counts: {dict(sorted(class_counts.items()))}")
    print(f"Summary saved -> {summary_path}")


if __name__ == "__main__":
    main()
