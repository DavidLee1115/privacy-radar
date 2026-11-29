#!/usr/bin/env python3
"""Aggregate PrivacyRadar raw policy links + AI audit results into static web/public/data/privacy.json."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RAW_CACHE_DIR = ROOT / "data" / "raw_cache"
ANALYSIS_DIR = ROOT / "data" / "cache" / "analysis"
EXPORT_DIR = ROOT / "web" / "public" / "data"

STANCE_ORDER = {
    "never_trains_on_customer_data": 0,
    "opt_in_only": 1,
    "trains_by_default_with_opt_out": 2,
    "trains_on_free_or_consumer_tiers": 3,
    "trains_without_clear_opt_out": 4,
    "ambiguous_or_not_disclosed": 5,
}

GRADE_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3, "F": 4}


def main() -> None:
    vendors_out: list[dict[str, Any]] = []
    stance_counts: Counter[str] = Counter()
    grade_counts: Counter[str] = Counter()
    badge_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    zdr_count = 0

    for ap in sorted(ANALYSIS_DIR.glob("*.json")):
        slug = ap.stem
        raw_p = RAW_CACHE_DIR / f"{slug}.json"
        if not raw_p.exists():
            continue
        raw = json.loads(raw_p.read_text(encoding="utf-8"))
        ai = json.loads(ap.read_text(encoding="utf-8"))
        v = raw["vendor"]
        priv = raw.get("privacy")
        terms = raw.get("terms")

        stance = ai.get("ai_training_stance", "ambiguous_or_not_disclosed")
        grade = ai.get("privacy_grade", "C")
        stance_counts[stance] += 1
        grade_counts[grade] += 1
        category_counts[v["category"]] += 1
        if ai.get("zero_data_retention_mentioned"):
            zdr_count += 1
        for b in ai.get("compliance_badges", []):
            badge_counts[b] += 1

        vendors_out.append(
            {
                "slug": slug,
                "name": v["name"],
                "category": v["category"],
                "homepage_url": v.get("homepage_url", ""),
                "tagline": v.get("tagline", ""),
                "privacy_url": priv["url"] if priv else None,
                "terms_url": terms["url"] if terms else None,
                "ai_training_stance": stance,
                "opt_out_available": ai.get("opt_out_available", "unclear"),
                "zero_data_retention": bool(ai.get("zero_data_retention_mentioned")),
                "sells_personal_data": ai.get("sells_personal_data", "unclear"),
                "privacy_grade": grade,
                "compliance_badges": ai.get("compliance_badges", []),
                "ai_clause_zh": ai.get("ai_training_clause_zh", ""),
                "ai_clause_en": ai.get("ai_training_clause_en", ""),
                "retention_zh": ai.get("data_retention_summary_zh", ""),
                "retention_en": ai.get("data_retention_summary_en", ""),
                "verdict_zh": ai.get("verdict_zh", ""),
                "verdict_en": ai.get("verdict_en", ""),
                "red_flags": ai.get("red_flags", []),
                "green_flags": ai.get("green_flags", []),
                "evidence_quotes": ai.get("evidence_quotes", []),
            }
        )

    vendors_out.sort(key=lambda x: (GRADE_ORDER.get(x["privacy_grade"], 9), STANCE_ORDER.get(x["ai_training_stance"], 9), x["name"].lower()))

    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "stats": {
            "total_vendors": len(vendors_out),
            "never_trains": stance_counts["never_trains_on_customer_data"] + stance_counts["opt_in_only"],
            "trains_some_or_default": (
                stance_counts["trains_by_default_with_opt_out"]
                + stance_counts["trains_on_free_or_consumer_tiers"]
                + stance_counts["trains_without_clear_opt_out"]
            ),
            "ambiguous": stance_counts["ambiguous_or_not_disclosed"],
            "zdr_mentioned": zdr_count,
            "grade_a_or_b": grade_counts["A"] + grade_counts["B"],
            "grade_d_or_f": grade_counts["D"] + grade_counts["F"],
        },
        "stances": dict(stance_counts),
        "grades": dict(grade_counts),
        "badges": dict(badge_counts),
        "categories": [k for k, _ in category_counts.most_common()],
        "vendors": vendors_out,
    }

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    (EXPORT_DIR / "privacy.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[privacy:export] Exported {len(vendors_out)} audited SaaS vendors -> {EXPORT_DIR / 'privacy.json'}", flush=True)


if __name__ == "__main__":
    main()
