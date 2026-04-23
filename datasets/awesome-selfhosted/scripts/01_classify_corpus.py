#!/usr/bin/env python3
"""
01_classify_corpus.py — classify awesome-selfhosted YAMLs into specialist buckets.

Reads 1309 YAML entries. Assigns each one to zero or more specialist buckets
based on tags, platforms, and description keywords. Writes a JSON report to
reports/classification.json plus per-specialist lists to reports/<specialist>.txt
containing source_code_urls ready for shallow clone.

No external API calls. Runs on vs2.

Specialist buckets (MTS Fleet training material):
  design      — strong UI/frontend, design systems, dashboards, themes
  code        — dev tools, CI/CD, APIs, libraries, testing
  enterprise  — CRM, ERP, HR, accounting, project management, invoicing
  docs        — wiki, knowledge base, documentation, note-taking
  schema      — databases, ETL, data modeling, analytics

Usage (on vs2):
  cd ~/kimera-corpus/awesome-selfhosted
  python3 scripts/01_classify_corpus.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
META_DIR = ROOT / "metadata" / "awesome-selfhosted-data" / "software"
REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ─── Specialist classification rules ────────────────────────────────────
# Each rule: (keyword_regex_for_tags, keyword_regex_for_description)
# Matching tags / description puts the app in that bucket.
SPECIALIST_RULES = {
    "design": {
        "tag_re": re.compile(
            r"dashboard|theme|wysiwyg|note.*taking|blog|cms|page builder|"
            r"web gallery|portfolio|presentation|diagram",
            re.IGNORECASE,
        ),
        "desc_re": re.compile(
            r"dashboard|ui|frontend|theme|layout|visual|design system|"
            r"interface|drag.and.drop|style guide|storyboard",
            re.IGNORECASE,
        ),
    },
    "code": {
        "tag_re": re.compile(
            r"software development|ci/cd|continuous integration|git|"
            r"code review|version control|testing|package registry|"
            r"development.*environment|bug tracker|issue",
            re.IGNORECASE,
        ),
        "desc_re": re.compile(
            r"\bci/cd\b|\bgit\b|continuous integration|build system|"
            r"test runner|code quality|linting|package manager",
            re.IGNORECASE,
        ),
    },
    "enterprise": {
        "tag_re": re.compile(
            r"enterprise resource planning|erp|customer relationship|crm|"
            r"human resource|hrm|accounting|invoic|project management|"
            r"document management|dms|support.*helpdesk|ticketing|"
            r"asset management|inventory|booking|scheduling|workflow",
            re.IGNORECASE,
        ),
        "desc_re": re.compile(
            r"\berp\b|\bcrm\b|invoicing|payroll|ticketing|helpdesk|"
            r"workflow engine|business process|compliance|audit trail",
            re.IGNORECASE,
        ),
    },
    "docs": {
        "tag_re": re.compile(
            r"wiki|knowledge base|documentation|note.*taking|"
            r"personal dashboard|bookmark|reading list|archiving",
            re.IGNORECASE,
        ),
        "desc_re": re.compile(
            r"wiki|knowledge base|documentation|markdown editor|"
            r"note.*taking|bookmark|annotate",
            re.IGNORECASE,
        ),
    },
    "schema": {
        "tag_re": re.compile(
            r"databas|\betl\b|data warehouse|data pipeline|analytics|"
            r"metric|monitoring|time series|business intelligence",
            re.IGNORECASE,
        ),
        "desc_re": re.compile(
            r"relational database|time.series|data lake|etl|"
            r"schema migration|olap|olap|data warehouse|analytics engine",
            re.IGNORECASE,
        ),
    },
}


def load_entries() -> list[dict]:
    entries = []
    for p in sorted(META_DIR.glob("*.yml")):
        try:
            with p.open() as f:
                data = yaml.safe_load(f)
            if not isinstance(data, dict) or not data.get("source_code_url"):
                continue
            data["_file"] = p.name
            entries.append(data)
        except Exception as exc:
            print(f"[warn] {p.name}: {exc}", file=sys.stderr)
    return entries


def tags_text(e: dict) -> str:
    tags = e.get("tags") or []
    return " | ".join(tags) if isinstance(tags, list) else str(tags)


def classify(entry: dict) -> list[str]:
    tags = tags_text(entry)
    desc = entry.get("description") or ""
    hits = []
    for bucket, rules in SPECIALIST_RULES.items():
        if rules["tag_re"].search(tags) or rules["desc_re"].search(desc):
            hits.append(bucket)
    return hits


def priority_score(e: dict) -> float:
    """Higher score = better training material.
    Factors: stars, recent commits, active maintenance, rich metadata."""
    score = 0.0
    stars = e.get("stargazers_count") or 0
    if stars >= 10000: score += 4
    elif stars >= 1000: score += 3
    elif stars >= 100: score += 2
    elif stars >= 10: score += 1

    if e.get("archived"):
        score -= 3
    if e.get("current_release"):
        score += 1
    ch = e.get("commit_history") or {}
    if isinstance(ch, dict) and sum(v for v in ch.values() if isinstance(v, int)) > 30:
        score += 1
    return score


def main():
    entries = load_entries()
    print(f"Loaded {len(entries)} entries from {META_DIR.name}")

    by_specialist: dict[str, list[dict]] = defaultdict(list)
    uncategorized = []

    for e in entries:
        buckets = classify(e)
        if not buckets:
            uncategorized.append(e)
            continue
        e["_priority"] = priority_score(e)
        for b in buckets:
            by_specialist[b].append(e)

    # sort each specialist by priority desc
    for b in by_specialist:
        by_specialist[b].sort(key=lambda x: -x["_priority"])

    # Write report
    report = {
        "total_entries": len(entries),
        "uncategorized": len(uncategorized),
        "buckets": {
            b: {
                "count": len(lst),
                "top10_by_priority": [
                    {"name": e["name"], "stars": e.get("stargazers_count"), "priority": e["_priority"],
                     "url": e["source_code_url"]}
                    for e in lst[:10]
                ],
            }
            for b, lst in by_specialist.items()
        },
    }
    (REPORT_DIR / "classification.json").write_text(json.dumps(report, indent=2))

    # Per-bucket URL lists (for shallow-clone step 02)
    for b, lst in by_specialist.items():
        out = REPORT_DIR / f"{b}_urls.txt"
        with out.open("w") as f:
            for e in lst:
                f.write(f"{e['_priority']:.1f}\t{e.get('stargazers_count',0)}\t{e['name']}\t{e['source_code_url']}\n")
        print(f"  {b:12s}: {len(lst):4d} repos → {out.name}")

    print(f"  uncategorized: {len(uncategorized)}")
    print(f"\nReport: {REPORT_DIR / 'classification.json'}")

    # Summary markdown
    md = [f"# awesome-selfhosted classification report", ""]
    md += [f"- Total entries: {len(entries)}",
           f"- Uncategorized: {len(uncategorized)}",
           ""]
    md += ["## Buckets\n"]
    md += ["| Specialist | Count | Top by priority |", "|---|---|---|"]
    for b, lst in sorted(by_specialist.items(), key=lambda x: -len(x[1])):
        top3 = ", ".join(e["name"] for e in lst[:3])
        md.append(f"| {b} | {len(lst)} | {top3} |")
    (REPORT_DIR / "classification.md").write_text("\n".join(md))
    print(f"Markdown: {REPORT_DIR / 'classification.md'}")


if __name__ == "__main__":
    main()
