#!/usr/bin/env python3
"""
02_clone_extract.py — shallow-clone top-N per specialist, extract content, delete.

Strategy: process one repo at a time to keep disk usage minimal.
For each repo:
  1. git clone --depth 1 <url> tmp/
  2. Harvest targeted files (README, manifests, schemas, components)
  3. Write extracted JSON to corpus/<specialist>/<repo-slug>.json
  4. rm -rf tmp/

Output structure:
  corpus/<specialist>/<slug>.json = {
      name, url, specialist, license, stars,
      readme_head, manifests: [...], file_tree_sample: [...],
      doc_files: {...}, size_kb, extracted_at
  }

Runs on vs2. Usage:
  python3 scripts/02_clone_extract.py --specialist design --top 5
  python3 scripts/02_clone_extract.py --specialist all --top 5   # pilot: 25 repos
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "reports"
CORPUS_DIR = ROOT / "corpus"
TMP_DIR = ROOT / ".tmp_clone"

SPECIALISTS = ["design", "code", "enterprise", "docs", "schema"]

# Files to harvest per repo (small and structured — NOT source code bulk)
TARGET_FILES = [
    "README.md", "README.rst", "readme.md", "README",
    "LICENSE", "LICENSE.md",
    "package.json", "Cargo.toml", "pyproject.toml", "requirements.txt",
    "go.mod", "composer.json", "pom.xml", "Gemfile",
    "docker-compose.yml", "docker-compose.yaml", "Dockerfile",
    "CHANGELOG.md", "CONTRIBUTING.md", "ARCHITECTURE.md",
    "openapi.yml", "openapi.yaml", "swagger.yaml",
    "prisma/schema.prisma", "schema.sql",
]

# Directories to list (not clone file contents, just file tree sample)
TARGET_DIRS = ["src", "app", "components", "docs", "migrations", "schemas", "api", "routes"]


def slugify(name: str) -> str:
    s = re.sub(r"[^\w.-]+", "_", name).strip("_").lower()
    return s[:60] or "repo"


def shallow_clone(url: str, dest: Path, timeout: int = 120) -> bool:
    if dest.exists():
        shutil.rmtree(dest)
    try:
        r = subprocess.run(
            ["git", "clone", "--depth", "1", "--quiet", url, str(dest)],
            timeout=timeout, capture_output=True, text=True,
        )
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        if dest.exists(): shutil.rmtree(dest, ignore_errors=True)
        return False


def harvest(repo_path: Path, entry_meta: dict) -> dict:
    """Extract structured info without keeping the repo."""
    out = {
        "name": entry_meta["name"],
        "url": entry_meta["url"],
        "stars": int(entry_meta.get("stars", 0) or 0),
        "priority": float(entry_meta.get("priority", 0) or 0),
        "specialist": entry_meta["specialist"],
        "extracted_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }

    # Target files
    harvested: list[dict] = []
    for rel in TARGET_FILES:
        p = repo_path / rel
        if p.is_file() and p.stat().st_size < 200_000:
            try:
                content = p.read_text(errors="replace")
            except Exception:
                continue
            harvested.append({"path": rel, "size_b": p.stat().st_size,
                              "content": content[:30000]})  # cap 30KB per file
    out["files"] = harvested

    # File tree sample — up to 2000 file paths (for design/code pattern learning)
    tree: list[str] = []
    for root, dirs, files in os.walk(repo_path):
        # skip heavy or irrelevant dirs
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "dist", "build",
                                                  "target", "vendor", ".venv", "__pycache__")]
        for fn in files:
            full = Path(root) / fn
            rel = full.relative_to(repo_path).as_posix()
            tree.append(rel)
            if len(tree) >= 2000:
                break
        if len(tree) >= 2000:
            break
    out["file_tree_sample"] = tree

    # Total size of cloned dir (before deletion)
    total = sum(p.stat().st_size for p in repo_path.rglob("*") if p.is_file())
    out["cloned_size_kb"] = round(total / 1024, 1)

    return out


def read_urls(specialist: str, top: int) -> list[dict]:
    """Read <specialist>_urls.txt (priority\tstars\tname\turl), return top N."""
    p = REPORT_DIR / f"{specialist}_urls.txt"
    if not p.exists():
        return []
    items = []
    for line in p.read_text().splitlines():
        parts = line.strip().split("\t")
        if len(parts) < 4:
            continue
        priority, stars, name, url = parts
        items.append({"priority": priority, "stars": stars, "name": name, "url": url,
                      "specialist": specialist})
    return items[:top]


def process_specialist(specialist: str, top: int) -> dict:
    out_dir = CORPUS_DIR / specialist
    out_dir.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    urls = read_urls(specialist, top)
    processed, failed, skipped = 0, 0, 0
    for entry in urls:
        slug = slugify(entry["name"])
        out_file = out_dir / f"{slug}.json"
        if out_file.exists():
            skipped += 1
            continue

        print(f"[{specialist}] {entry['name']} ({entry['stars']}★)", flush=True)
        tmp = TMP_DIR / slug
        if not shallow_clone(entry["url"], tmp):
            print(f"  ✗ clone failed", flush=True)
            failed += 1
            if tmp.exists(): shutil.rmtree(tmp, ignore_errors=True)
            continue
        try:
            data = harvest(tmp, entry)
            out_file.write_text(json.dumps(data, indent=2, ensure_ascii=False))
            print(f"  ✓ {len(data.get('files', []))} files · {len(data.get('file_tree_sample', []))} tree entries · {data['cloned_size_kb']:.0f}KB", flush=True)
            processed += 1
        except Exception as exc:
            print(f"  ✗ harvest failed: {exc}", flush=True)
            failed += 1
        finally:
            if tmp.exists():
                shutil.rmtree(tmp, ignore_errors=True)

    return {"specialist": specialist, "processed": processed, "failed": failed, "skipped": skipped}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--specialist", default="all", choices=SPECIALISTS + ["all"])
    p.add_argument("--top", type=int, default=5)
    args = p.parse_args()

    targets = SPECIALISTS if args.specialist == "all" else [args.specialist]

    print(f"=== Pipeline starts · specialists={targets} top={args.top} ===")
    stats = []
    for s in targets:
        stats.append(process_specialist(s, args.top))

    # Summary + cleanup tmp
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR, ignore_errors=True)

    print("\n=== Summary ===")
    total_p = sum(s["processed"] for s in stats)
    total_f = sum(s["failed"] for s in stats)
    total_s = sum(s["skipped"] for s in stats)
    for s in stats:
        print(f"  {s['specialist']:12s}: {s['processed']} processed · {s['failed']} failed · {s['skipped']} skipped")
    print(f"  TOTAL: {total_p} processed · {total_f} failed · {total_s} skipped")

    # Final disk snapshot
    corpus_size = sum(p.stat().st_size for p in CORPUS_DIR.rglob("*") if p.is_file())
    print(f"\nCorpus size: {corpus_size/1024/1024:.1f} MB ({CORPUS_DIR})")


if __name__ == "__main__":
    main()
