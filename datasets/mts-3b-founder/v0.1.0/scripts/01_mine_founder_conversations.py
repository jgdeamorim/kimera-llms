#!/usr/bin/env python3
"""
01_mine_founder_conversations.py — MTS-3B-founder training data mining.

Scope LOCKED · APENAS fontes internas Kimera (Founder decision 2026-04-23):
  1. claude_memory.founder_conversations (Mongo kma-mongodb:27022)

Schema descoberto 2026-04-23: cada doc JÁ É um turn completo com
user_msg + assistant_msg inline (não separate role-based docs).

Exclusões explícitas: zero external · zero web · zero self-hosted
(context7 MCP resolve tech externa em runtime, não em training).

Output: /mnt/dados2/kimera-llms/datasets/mts-3b-founder/v0.1.0/draft-pairs.jsonl
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

OUT_DIR = Path("/mnt/dados2/kimera-llms/datasets/mts-3b-founder/v0.1.0")
OUT_FILE = OUT_DIR / "draft-pairs.jsonl"
STATS_FILE = OUT_DIR / "mining-stats.json"

MONGO_URI = "mongodb://127.0.0.1:27022/?directConnection=true"

MIN_ANCHOR = 10
MAX_ANCHOR = 8000
MIN_POSITIVE = 30
MAX_POSITIVE = 30000


def get_db():
    from pymongo import MongoClient
    return MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000).claude_memory


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    db = get_db()
    turns_coll = db.founder_conversations

    total = turns_coll.count_documents({})
    print(f"[mine] founder_conversations total: {total} turns")

    cursor = turns_coll.find(
        {
            "user_msg": {"$exists": True, "$ne": None, "$ne": ""},
            "assistant_msg": {"$exists": True, "$ne": None, "$ne": ""},
        },
        projection={
            "session_id": 1,
            "turn_number": 1,
            "user_msg": 1,
            "assistant_msg": 1,
            "user_ts": 1,
            "assistant_ts": 1,
            "topics": 1,
            "cross_refs": 1,
            "length_chars": 1,
            "project_id": 1,
            "tenant_id": 1,
            "_id": 1,
        },
    )

    pairs_written = 0
    skipped_empty = 0
    skipped_too_short = 0
    skipped_too_long = 0
    skipped_error_turn = 0  # turns que são apenas erro API
    processed = 0

    ERROR_MARKERS = [
        "API Error:",
        "Please run /login",
        "Restricted data blocked",
        "rate_limit_exceeded",
    ]

    with OUT_FILE.open("w") as out:
        for doc in cursor:
            processed += 1
            if processed % 2000 == 0:
                print(f"  [{processed}/{total}] · pairs={pairs_written}", flush=True)

            anchor = (doc.get("user_msg") or "").strip()
            positive = (doc.get("assistant_msg") or "").strip()

            if not anchor or not positive:
                skipped_empty += 1
                continue

            # Skip API error turns (no semantic value for training)
            if any(m in positive for m in ERROR_MARKERS) and len(positive) < 500:
                skipped_error_turn += 1
                continue

            if len(anchor) < MIN_ANCHOR or len(positive) < MIN_POSITIVE:
                skipped_too_short += 1
                continue

            if len(anchor) > MAX_ANCHOR or len(positive) > MAX_POSITIVE:
                skipped_too_long += 1
                continue

            cross_refs = doc.get("cross_refs") or {}

            pair = {
                "anchor": anchor,
                "positive": positive,
                "lineage": {
                    "source_type": "conversation",
                    "source_id": doc.get("_id") or f"{doc.get('session_id')}_turn_{doc.get('turn_number')}",
                    "session_id": doc.get("session_id"),
                    "turn_number": doc.get("turn_number"),
                    "extracted_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "author": "founder",
                    "tenant_id": doc.get("tenant_id") or "internal",
                    "project_id": doc.get("project_id") or "founder",
                    "total_chars_anchor": len(anchor),
                    "total_chars_positive": len(positive),
                    "user_ts": doc.get("user_ts"),
                    "assistant_ts": doc.get("assistant_ts"),
                    "topics": doc.get("topics") or [],
                    "cross_refs_count": {
                        "specs": len(cross_refs.get("specs", [])),
                        "adrs": len(cross_refs.get("adrs", [])),
                        "ips": len(cross_refs.get("ips", [])),
                        "discoveries": len(cross_refs.get("discoveries", [])),
                    },
                },
            }
            out.write(json.dumps(pair, ensure_ascii=False) + "\n")
            pairs_written += 1

    stats = {
        "total_turns_processed": processed,
        "pairs_written": pairs_written,
        "skipped_empty": skipped_empty,
        "skipped_too_short": skipped_too_short,
        "skipped_too_long": skipped_too_long,
        "skipped_error_turn": skipped_error_turn,
        "pair_yield_rate": round(pairs_written / max(1, processed) * 100, 2),
        "output_file": str(OUT_FILE),
        "output_size_bytes": OUT_FILE.stat().st_size if OUT_FILE.exists() else 0,
        "mined_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "claude_memory.founder_conversations",
        "scope": "internal_kimera_only",
    }
    STATS_FILE.write_text(json.dumps(stats, indent=2, ensure_ascii=False))

    print()
    print("=" * 60)
    print(f"  MINING COMPLETE")
    print(f"  Pairs written: {pairs_written}/{processed}  (yield: {stats['pair_yield_rate']}%)")
    print(f"  Skipped · empty: {skipped_empty}")
    print(f"              short: {skipped_too_short}")
    print(f"              long:  {skipped_too_long}")
    print(f"              error-turns: {skipped_error_turn}")
    print(f"  Output: {OUT_FILE}")
    print(f"          {stats['output_size_bytes']/1024/1024:.1f} MB")
    print(f"  Stats:  {STATS_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()
