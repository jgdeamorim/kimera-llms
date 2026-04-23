#!/usr/bin/env python3
"""
01b_targeted_selection.py — STRICTER selection per specialist.

Replaces the permissive 01_classify_corpus.py. Filters 1309 YAMLs down to
only flagship repos that are:
  (1) Active (not archived, commits in last 3 months)
  (2) Flagship (stars >= THRESHOLD per specialty)
  (3) Language match (frontend stack for design, backend stack for code, etc.)
  (4) Multi-signal classification (tag AND description, not just OR)

Output: reports/targeted_<specialist>.txt · pre-clone review lists.

Rationale: cloning 1309 or even top-5-per-bucket wastes time on low-signal
repos. We only want training material from repos that we'd cite as quality
references in the domain.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
META_DIR = ROOT / "metadata" / "awesome-selfhosted-data" / "software"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# ─── Specialty selection rules (stricter) ───────────────────────────────
# Each spec has:
#   star_min : minimum stargazers (flagship bar)
#   tag_re   : primary signal
#   desc_re  : secondary signal (must ALSO match for inclusion)
#   platforms: required platform keywords (ANY match)
#   exclude_re: patterns that disqualify even on match
SPECIALTY_RULES = {
    "design": {
        "star_min": 3000,
        "tag_re": re.compile(r"dashboard|note.*taking|blog|cms|wiki|page builder|"
                              r"low.code|no.code|form builder|presentation",
                              re.IGNORECASE),
        "desc_re": re.compile(r"ui|interface|editor|visual|drag.*drop|dashboard|"
                               r"component|theme", re.IGNORECASE),
        "platforms": ["JavaScript", "TypeScript", "Vue", "React", "Svelte", "Next.js",
                       "Nuxt.js", "PHP"],
        "exclude_re": re.compile(r"bittorrent|rss|feed.*reader|media.*server",
                                   re.IGNORECASE),
    },
    "code": {
        "star_min": 5000,
        "tag_re": re.compile(r"software development|ci/cd|git|code review|"
                              r"package registry|development.*environment", re.IGNORECASE),
        "desc_re": re.compile(r"\bci/cd\b|continuous integration|git|code review|"
                               r"package manager|test runner", re.IGNORECASE),
        "platforms": ["Go", "Rust", "Python", "JavaScript", "TypeScript", "Ruby"],
        "exclude_re": re.compile(r"mining|cryptocurrency|bitcoin", re.IGNORECASE),
    },
    "enterprise": {
        "star_min": 2000,
        "tag_re": re.compile(r"erp|crm|hrm|invoic|project management|document management|"
                              r"helpdesk|ticketing|workflow|asset management|booking",
                              re.IGNORECASE),
        "desc_re": re.compile(r"\berp\b|\bcrm\b|invoic|payroll|ticketing|workflow|"
                               r"business process|compliance|audit", re.IGNORECASE),
        "platforms": ["Python", "PHP", "Go", "Ruby", "JavaScript", "TypeScript", "Java"],
        "exclude_re": re.compile(r"mining|cryptocurrency|torrent", re.IGNORECASE),
    },
    "docs": {
        "star_min": 3000,
        "tag_re": re.compile(r"wiki|knowledge base|documentation|note.*taking",
                              re.IGNORECASE),
        "desc_re": re.compile(r"wiki|knowledge base|documentation|markdown editor|"
                               r"note.*taking|outliner", re.IGNORECASE),
        "platforms": ["JavaScript", "TypeScript", "Go", "PHP", "Python", "Ruby"],
        "exclude_re": re.compile(r"bittorrent|rss.*reader", re.IGNORECASE),
    },
    "schema": {
        "star_min": 2000,
        "tag_re": re.compile(r"databas|\betl\b|data warehouse|data pipeline|analytics|"
                              r"metrics|time series|business intelligence", re.IGNORECASE),
        "desc_re": re.compile(r"database|time.series|etl|schema|olap|analytics engine|"
                               r"metric|data lake", re.IGNORECASE),
        "platforms": ["Go", "Rust", "Python", "Java", "TypeScript", "C++", "Scala"],
        "exclude_re": re.compile(r"monitoring.*agent", re.IGNORECASE),
    },
}

CUTOFF_MONTHS = 6  # recency cutoff for "active"


def load_entries() -> list[dict]:
    entries = []
    for p in sorted(META_DIR.glob("*.yml")):
        try:
            with p.open() as f:
                data = yaml.safe_load(f)
            if isinstance(data, dict) and data.get("source_code_url"):
                entries.append(data)
        except Exception as exc:
            print(f"[warn] {p.name}: {exc}", file=sys.stderr)
    return entries


def is_active(e: dict) -> bool:
    if e.get("archived"):
        return False
    ch = e.get("commit_history")
    if not isinstance(ch, dict):
        return False
    # check last 6 months have any activity
    now = dt.date.today()
    cutoff_year = now.year
    cutoff_month = now.month - CUTOFF_MONTHS
    if cutoff_month <= 0:
        cutoff_year -= 1
        cutoff_month += 12
    recent_commits = 0
    for ym, n in ch.items():
        try:
            y, m = map(int, ym.split("-"))
            if (y, m) >= (cutoff_year, cutoff_month):
                recent_commits += n if isinstance(n, int) else 0
        except Exception:
            pass
    return recent_commits >= 10


def platform_matches(e: dict, wanted: list[str]) -> bool:
    platforms = e.get("platforms") or []
    if not isinstance(platforms, list):
        return False
    pl_lower = {p.lower() for p in platforms if isinstance(p, str)}
    return any(w.lower() in pl_lower for w in wanted)


def select_for_spec(entries: list[dict], spec: str) -> list[dict]:
    rules = SPECIALTY_RULES[spec]
    out = []
    tags_blob = ""
    for e in entries:
        if (e.get("stargazers_count") or 0) < rules["star_min"]:
            continue
        if not is_active(e):
            continue
        if not platform_matches(e, rules["platforms"]):
            continue

        tags = " | ".join(e.get("tags") or [])
        desc = e.get("description") or ""
        if rules["exclude_re"].search(tags) or rules["exclude_re"].search(desc):
            continue
        tag_hit = bool(rules["tag_re"].search(tags))
        desc_hit = bool(rules["desc_re"].search(desc))
        # stricter: require BOTH signals (not just OR)
        if not (tag_hit and desc_hit):
            continue
        out.append(e)
    out.sort(key=lambda x: -(x.get("stargazers_count") or 0))
    return out


def main():
    entries = load_entries()
    print(f"Loaded {len(entries)} entries\n")
    print(f"Selection criteria per specialty:")
    for spec, r in SPECIALTY_RULES.items():
        print(f"  {spec}: stars>={r['star_min']} + active + lang in {r['platforms'][:3]}+ + tag AND desc match")
    print()

    summary_md = ["# Targeted selection per specialist", ""]
    summary_md += ["Stricter rules: flagship stars + active maintenance + language match",
                   "+ multi-signal classification. Output review list, NOT auto-clone.", ""]

    for spec in SPECIALTY_RULES:
        hits = select_for_spec(entries, spec)
        path = REPORT_DIR / f"targeted_{spec}.txt"
        with path.open("w") as f:
            f.write(f"# {spec} · {len(hits)} repos after strict filter\n")
            f.write(f"# stars\tplatforms\tname\turl\n")
            for e in hits:
                platforms = ",".join((e.get("platforms") or [])[:3])
                f.write(f"{e.get('stargazers_count', 0)}\t{platforms}\t{e['name']}\t{e['source_code_url']}\n")
        print(f"{spec:12s} → {len(hits):3d} repos · {path.name}")

        summary_md.append(f"\n## {spec} · {len(hits)} repos\n")
        summary_md.append("| Stars | Name | Platforms | URL |")
        summary_md.append("|---|---|---|---|")
        for e in hits[:20]:
            platforms = ", ".join((e.get("platforms") or [])[:2])
            stars = e.get("stargazers_count", 0)
            url = e["source_code_url"]
            summary_md.append(f"| {stars} | {e['name']} | {platforms} | [{url.split('/')[-1]}]({url}) |")
        if len(hits) > 20:
            summary_md.append(f"| ... +{len(hits)-20} more | | | |")

    (REPORT_DIR / "targeted_review.md").write_text("\n".join(summary_md))
    print(f"\nReview markdown: {REPORT_DIR / 'targeted_review.md'}")


if __name__ == "__main__":
    main()
