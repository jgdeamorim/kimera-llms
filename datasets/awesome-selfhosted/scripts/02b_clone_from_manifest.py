#!/usr/bin/env python3
"""
02b_clone_from_manifest.py — clone + extract from curated_repos.json.

Reads the manifest of hand-picked flagship repos and runs shallow clone +
harvest pattern one at a time. Keeps disk lean: clone → extract → delete tmp.

Usage:
  python3 scripts/02b_clone_from_manifest.py                 # all specialists
  python3 scripts/02b_clone_from_manifest.py --specialist code
  python3 scripts/02b_clone_from_manifest.py --dry-run       # just list
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = Path(__file__).resolve().parent / "curated_repos.json"
CORPUS_DIR = ROOT / "corpus"
TMP_DIR = ROOT / ".tmp_clone"

TARGET_FILES = [
    "README.md", "README.rst", "readme.md", "README",
    "LICENSE", "LICENSE.md",
    "package.json", "Cargo.toml", "pyproject.toml", "requirements.txt",
    "go.mod", "composer.json", "pom.xml", "Gemfile", "setup.py",
    "docker-compose.yml", "docker-compose.yaml", "Dockerfile",
    "CHANGELOG.md", "CONTRIBUTING.md", "ARCHITECTURE.md", "SECURITY.md",
    "openapi.yml", "openapi.yaml", "swagger.yaml", "schema.graphql",
    "prisma/schema.prisma", "schema.sql", "drizzle.config.ts",
    ".env.example", "Makefile", "CMakeLists.txt",
]


def slugify(name: str) -> str:
    return re.sub(r"[^\w.-]+", "_", name).strip("_").lower()[:60] or "repo"


def shallow_clone(url: str, dest: Path, timeout: int = 300) -> bool:
    if dest.exists():
        shutil.rmtree(dest)
    try:
        r = subprocess.run(
            ["git", "clone", "--depth", "1", "--quiet", url, str(dest)],
            timeout=timeout, capture_output=True, text=True,
        )
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        return False


def harvest(repo_path: Path, meta: dict, specialist: str) -> dict:
    out = {
        "name": meta["name"],
        "url": meta["url"],
        "reason": meta.get("reason"),
        "specialist": specialist,
        "extracted_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    harvested = []
    for rel in TARGET_FILES:
        p = repo_path / rel
        if p.is_file() and p.stat().st_size < 300_000:
            try:
                content = p.read_text(errors="replace")
            except Exception:
                continue
            harvested.append({"path": rel, "size_b": p.stat().st_size, "content": content[:50000]})
    out["files"] = harvested

    # Deep file tree sample (for design · component extraction later)
    tree = []
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "dist", "build",
                                                  "target", "vendor", ".venv", "__pycache__",
                                                  ".next", "out", "coverage", "tmp", ".cache")]
        for fn in files:
            rel = (Path(root) / fn).relative_to(repo_path).as_posix()
            tree.append(rel)
            if len(tree) >= 3000:
                break
        if len(tree) >= 3000:
            break
    out["file_tree_sample"] = tree
    total = sum(p.stat().st_size for p in repo_path.rglob("*") if p.is_file())
    out["cloned_size_kb"] = round(total / 1024, 1)
    return out


def process_repo(meta: dict, specialist: str) -> dict:
    slug = slugify(meta["name"])
    out_dir = CORPUS_DIR / specialist
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{slug}.json"
    if out_file.exists():
        return {"name": meta["name"], "status": "skipped_exists", "size_kb": 0}

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    tmp = TMP_DIR / slug

    print(f"  [{specialist}] {meta['name']:20s} · cloning {meta['url']}", flush=True)
    t0 = dt.datetime.now()
    if not shallow_clone(meta["url"], tmp):
        shutil.rmtree(tmp, ignore_errors=True)
        return {"name": meta["name"], "status": "clone_failed"}

    try:
        data = harvest(tmp, meta, specialist)
        out_file.write_text(json.dumps(data, indent=2, ensure_ascii=False))
        dt_s = (dt.datetime.now() - t0).total_seconds()
        print(f"       ✓ {len(data['files'])} files · {len(data['file_tree_sample'])} tree · "
              f"{data['cloned_size_kb']:.0f}KB · {dt_s:.0f}s", flush=True)
        return {"name": meta["name"], "status": "ok", "size_kb": data["cloned_size_kb"]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--specialist", default="all")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    manifest = json.loads(MANIFEST.read_text())
    specialists = [k for k in manifest if not k.startswith("_")]
    if args.specialist != "all":
        specialists = [args.specialist]

    total = sum(len(manifest[s]["repos"]) for s in specialists)
    print(f"Manifest: {total} repos across {len(specialists)} specialists")
    if args.dry_run:
        for s in specialists:
            print(f"\n[{s}]")
            for r in manifest[s]["repos"]:
                print(f"  - {r['name']:25s} {r['url']}")
        return

    stats = []
    for s in specialists:
        print(f"\n=== {s} ({len(manifest[s]['repos'])} repos) ===")
        for r in manifest[s]["repos"]:
            stats.append(process_repo(r, s))

    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR, ignore_errors=True)

    print("\n=== Summary ===")
    ok = sum(1 for s in stats if s["status"] == "ok")
    skip = sum(1 for s in stats if s["status"] == "skipped_exists")
    fail = sum(1 for s in stats if s["status"] == "clone_failed")
    total_size_mb = sum(s.get("size_kb", 0) for s in stats) / 1024
    print(f"  OK: {ok} · Skipped: {skip} · Failed: {fail}")
    print(f"  Cloned size (pre-harvest): {total_size_mb:.0f} MB")
    corpus_mb = sum(p.stat().st_size for p in CORPUS_DIR.rglob("*.json") if p.is_file()) / 1024 / 1024
    print(f"  Corpus size (post-harvest): {corpus_mb:.1f} MB")


if __name__ == "__main__":
    main()
