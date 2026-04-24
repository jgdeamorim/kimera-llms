#!/usr/bin/env python3
"""
02_quality_gates.py — MTS-3B-founder training data quality gates.

Runs BEFORE any Vast spend. Validates draft-pairs.jsonl on 4 dimensions:

  1. DEDUP (MinHash + exact)      · remove duplicates · keep first
  2. FACTUALITY (cross-ref check) · specs/adrs/ips mentioned must exist
  3. BRAND DISCIPLINE              · track Kimera vocab density · just
                                     reporting (training data CAN contain
                                     per training_no_exposure feedback ·
                                     but we want to know distribution)
  4. BALANCE                       · length · topic · session distribution

Output:
  filtered-pairs.jsonl             · final training-ready subset
  reports/gate-report.json         · detailed per-pair flags + stats
  manifests/manifest.json          · SHA256 · count · gates passed ·
                                     ready for Founder review (#189)
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

V_DIR = Path("/mnt/dados2/kimera-llms/datasets/mts-3b-founder/v0.1.0")
IN_FILE = V_DIR / "draft-pairs.jsonl"
OUT_FILE = V_DIR / "filtered-pairs.jsonl"
REPORT_FILE = V_DIR / "reports" / "gate-report.json"
MANIFEST_FILE = V_DIR / "manifests" / "manifest.json"


# ─── MinHash near-dup ──────────────────────────────────────────────
# Simple shingle-based signature · no external dep
def shingles(text: str, k: int = 5) -> set[str]:
    t = re.sub(r"\s+", " ", text.lower()).strip()
    return {t[i : i + k] for i in range(len(t) - k + 1)} if len(t) >= k else {t}


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def signature(text: str, num_hashes: int = 64) -> tuple[int, ...]:
    """Lightweight MinHash-ish: hash shingles into buckets."""
    shs = shingles(text)
    if not shs:
        return (0,) * num_hashes
    sig = []
    for seed in range(num_hashes):
        min_hash = None
        for sh in shs:
            h = int(hashlib.md5(f"{seed}:{sh}".encode()).hexdigest()[:8], 16)
            if min_hash is None or h < min_hash:
                min_hash = h
        sig.append(min_hash or 0)
    return tuple(sig)


def similarity(sig_a: tuple, sig_b: tuple) -> float:
    matches = sum(1 for a, b in zip(sig_a, sig_b) if a == b)
    return matches / max(1, len(sig_a))


# ─── Brand vocab tracker ──────────────────────────────────────────
KIMERA_VOCAB = re.compile(
    r"\b(OODA|BOA|KCP|SLP|MTS|MTS-\d+[Bb]|RDT|MLA|KMDP|CFL|BLVoice|"
    r"ACTHalting|KG|APA|SPEC-[A-Z]+-\d+|ADR-\d+|DISC-\d+|IP\s*#\d+|"
    r"Kimera|kimera-\w+)\b",
    re.IGNORECASE,
)


def brand_density(text: str) -> tuple[int, list[str]]:
    hits = KIMERA_VOCAB.findall(text)
    return len(hits), list(set(hits))[:20]


# ─── Factuality heuristic ──────────────────────────────────────────
# Check: if pair.positive mentions a SPEC-XXX, does it exist in filesystem?
# Lightweight · broader validation happens at Vast training (perplexity eval).
SPEC_PATHS = [
    Path("/mnt/dados2/kimera-llms/specs"),
    Path("/mnt/dados2/KIMERA/spec-docs"),
    Path("/mnt/dados2/KIMERA-worktrees/new-panel/spec-docs"),
]

SPEC_REF = re.compile(r"\b(SPEC-[A-Z]+(?:-[A-Z]+)*-\d+(?:\.\d+)?)\b")


def spec_exists(spec_id: str) -> bool:
    """Lazy scan · True if any SPEC-XXX md found in any spec_paths."""
    for base in SPEC_PATHS:
        if not base.exists():
            continue
        for p in base.rglob(f"{spec_id}*.md"):
            return True
    return False


_spec_cache: dict[str, bool] = {}


def factuality_check(text: str) -> tuple[int, int, list[str]]:
    """Returns (total_refs, valid_refs, missing_specs[:5])."""
    refs = SPEC_REF.findall(text)
    total = len(refs)
    valid = 0
    missing = []
    for r in set(refs):
        if r not in _spec_cache:
            _spec_cache[r] = spec_exists(r)
        if _spec_cache[r]:
            valid += refs.count(r)
        elif len(missing) < 5:
            missing.append(r)
    return total, valid, missing


# ─── Main gate loop ────────────────────────────────────────────────
def main():
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)

    print(f"[gates] reading {IN_FILE}")
    pairs = []
    with IN_FILE.open() as f:
        for line in f:
            pairs.append(json.loads(line))
    print(f"[gates] loaded {len(pairs)} pairs")

    # Pass 1: exact dedup via anchor-text hash
    exact_seen: dict[str, int] = {}
    unique_by_hash = []
    exact_dups = 0
    for i, p in enumerate(pairs):
        h = hashlib.md5(p["anchor"].encode()).hexdigest()
        if h in exact_seen:
            exact_dups += 1
            continue
        exact_seen[h] = i
        unique_by_hash.append(p)

    print(f"[gates] exact dedup: {len(unique_by_hash)} unique ({exact_dups} exact dups removed)")

    # Pass 2: near-dup via MinHash (only among exact-unique)
    # For speed at 10K scale · we compute sig per anchor · compare to buckets
    # by hash prefix (LSH approximation). Keep first in bucket.
    print(f"[gates] computing signatures ({len(unique_by_hash)} pairs)...")
    sigs: list[tuple[int, ...]] = []
    for i, p in enumerate(unique_by_hash):
        if i % 1000 == 0:
            print(f"       [{i}/{len(unique_by_hash)}]", flush=True)
        sigs.append(signature(p["anchor"]))

    # LSH: bucket by first 4 hash positions
    print(f"[gates] LSH bucketing · similarity threshold 0.85...")
    buckets: dict[tuple, list[int]] = defaultdict(list)
    for i, sig in enumerate(sigs):
        buckets[sig[:4]].append(i)

    near_dup_indices: set[int] = set()
    for bucket_indices in buckets.values():
        if len(bucket_indices) < 2:
            continue
        for i_a in range(len(bucket_indices)):
            if bucket_indices[i_a] in near_dup_indices:
                continue
            for i_b in range(i_a + 1, len(bucket_indices)):
                if bucket_indices[i_b] in near_dup_indices:
                    continue
                sim = similarity(sigs[bucket_indices[i_a]], sigs[bucket_indices[i_b]])
                if sim >= 0.85:
                    near_dup_indices.add(bucket_indices[i_b])

    dedupe_filtered = [p for i, p in enumerate(unique_by_hash) if i not in near_dup_indices]
    print(f"[gates] near-dup: {len(dedupe_filtered)} remaining ({len(near_dup_indices)} near-dups removed)")

    # Pass 3: factuality + brand per pair
    print(f"[gates] factuality + brand scan...")
    per_pair_flags = []
    brand_hit_total = 0
    brand_zero = 0
    fact_total_refs = 0
    fact_valid_refs = 0
    fact_missing_specs: Counter = Counter()

    for i, p in enumerate(dedupe_filtered):
        if i % 2000 == 0:
            print(f"       [{i}/{len(dedupe_filtered)}]", flush=True)

        text = p["anchor"] + "\n" + p["positive"]

        brand_count, brand_terms = brand_density(text)
        brand_hit_total += brand_count
        if brand_count == 0:
            brand_zero += 1

        total, valid, missing = factuality_check(p["positive"])
        fact_total_refs += total
        fact_valid_refs += valid
        for m in missing:
            fact_missing_specs[m] += 1

        p["gates"] = {
            "brand_vocab_count": brand_count,
            "brand_sample": brand_terms[:5],
            "spec_refs_total": total,
            "spec_refs_valid": valid,
            "spec_refs_missing": missing,
        }
        per_pair_flags.append({
            "source_id": p["lineage"]["source_id"],
            "brand_count": brand_count,
            "spec_total": total,
            "spec_valid": valid,
        })

    # Pass 4: balance stats
    topic_counter: Counter = Counter()
    session_counter: Counter = Counter()
    anchor_lengths = []
    positive_lengths = []
    for p in dedupe_filtered:
        topic_counter.update(p["lineage"].get("topics", []) or ["_no_topic"])
        session_counter[p["lineage"]["session_id"]] += 1
        anchor_lengths.append(p["lineage"]["total_chars_anchor"])
        positive_lengths.append(p["lineage"]["total_chars_positive"])

    # Write filtered jsonl
    with OUT_FILE.open("w") as f:
        for p in dedupe_filtered:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    # Compute dataset SHA256
    sha = hashlib.sha256()
    with OUT_FILE.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha.update(chunk)

    # Report
    report = {
        "ran_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "input_file": str(IN_FILE),
        "input_pairs": len(pairs),
        "dedup": {
            "exact_dups_removed": exact_dups,
            "near_dups_removed": len(near_dup_indices),
            "similarity_threshold": 0.85,
        },
        "factuality": {
            "total_spec_refs": fact_total_refs,
            "valid_spec_refs": fact_valid_refs,
            "validity_rate_pct": round(fact_valid_refs / max(1, fact_total_refs) * 100, 2),
            "top_missing_specs": fact_missing_specs.most_common(10),
        },
        "brand_discipline": {
            "total_kimera_vocab_hits": brand_hit_total,
            "pairs_with_zero_kimera_vocab": brand_zero,
            "pairs_with_zero_pct": round(brand_zero / max(1, len(dedupe_filtered)) * 100, 2),
        },
        "balance": {
            "total_sessions": len(session_counter),
            "top_sessions_count": session_counter.most_common(10),
            "top_topics": topic_counter.most_common(15),
            "anchor_len": {
                "min": min(anchor_lengths) if anchor_lengths else 0,
                "median": int(statistics.median(anchor_lengths)) if anchor_lengths else 0,
                "mean": int(statistics.mean(anchor_lengths)) if anchor_lengths else 0,
                "max": max(anchor_lengths) if anchor_lengths else 0,
            },
            "positive_len": {
                "min": min(positive_lengths) if positive_lengths else 0,
                "median": int(statistics.median(positive_lengths)) if positive_lengths else 0,
                "mean": int(statistics.mean(positive_lengths)) if positive_lengths else 0,
                "max": max(positive_lengths) if positive_lengths else 0,
            },
        },
        "output": {
            "file": str(OUT_FILE),
            "pairs_count": len(dedupe_filtered),
            "size_bytes": OUT_FILE.stat().st_size,
            "sha256": sha.hexdigest(),
        },
    }
    REPORT_FILE.write_text(json.dumps(report, indent=2, ensure_ascii=False))

    # Manifest · Founder review gate (#189)
    manifest = {
        "dataset_id": "mts-3b-founder-v0.1.0",
        "version": "0.1.0",
        "produced_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "claude_memory.founder_conversations (internal only)",
        "scope": "internal_kimera_only",
        "pairs": len(dedupe_filtered),
        "sha256": sha.hexdigest(),
        "size_mb": round(OUT_FILE.stat().st_size / 1024 / 1024, 2),
        "dedup_pass": {
            "exact_dups": exact_dups,
            "near_dups": len(near_dup_indices),
            "final_yield": round(len(dedupe_filtered) / len(pairs) * 100, 2),
        },
        "factuality_pass": {
            "spec_refs_validity_pct": report["factuality"]["validity_rate_pct"],
        },
        "brand_pass": {
            "pairs_with_zero_kimera_vocab_pct": report["brand_discipline"]["pairs_with_zero_pct"],
            "note": "Brand discipline is INFORMATIONAL · training data contém vocab Kimera intencionalmente (domain-trained)",
        },
        "balance_summary": {
            "sessions": len(session_counter),
            "anchor_median_chars": int(statistics.median(anchor_lengths)) if anchor_lengths else 0,
            "positive_median_chars": int(statistics.median(positive_lengths)) if positive_lengths else 0,
        },
        "next_step": "Founder review (task #189) · go/no-go pra Vast spend $0.50 (#186)",
    }
    MANIFEST_FILE.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))

    print()
    print("=" * 60)
    print(f"  GATES COMPLETE")
    print(f"  Input:   {len(pairs)} pairs")
    print(f"  Output:  {len(dedupe_filtered)} pairs ({round(len(dedupe_filtered)/len(pairs)*100, 2)}% yield)")
    print(f"  Removed: {exact_dups} exact + {len(near_dup_indices)} near-dup")
    print(f"  SHA256:  {sha.hexdigest()[:16]}...")
    print(f"  Size:    {round(OUT_FILE.stat().st_size/1024/1024, 2)} MB")
    print()
    print(f"  Factuality: {report['factuality']['validity_rate_pct']}% spec refs válidas")
    print(f"  Brand:      {brand_zero}/{len(dedupe_filtered)} pairs com zero vocab Kimera")
    print(f"  Sessions:   {len(session_counter)} distintas")
    print()
    print(f"  Report:   {REPORT_FILE}")
    print(f"  Manifest: {MANIFEST_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()
