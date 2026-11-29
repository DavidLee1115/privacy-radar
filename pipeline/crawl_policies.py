#!/usr/bin/env python3
"""Gentle multi-threaded crawler for public Privacy Policy & Terms of Service pages across 238 global SaaS vendors.

Reuses the verified 238-vendor watchlist from ../price-radar/server/watchlist_expanded.py.
Discovers actual privacy/terms links from each vendor's homepage footer first, then falls back to common paths
(/privacy, /privacy-policy, /legal/privacy, /terms, /terms-of-service, /legal/terms).
Zero AI cost; resumable local cache in data/raw_cache/<slug>.json.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import ssl
import sys
import time
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PRICE_RADAR_SERVER = ROOT.parent / "price-radar" / "server"
sys.path.insert(0, str(PRICE_RADAR_SERVER))

from fetcher import USER_AGENT, clean_html_to_pricing_text, compute_content_hash, fetch_url  # noqa: E402
from watchlist_expanded import EXPANDED_VENDORS  # noqa: E402

RAW_CACHE_DIR = ROOT / "data" / "raw_cache"

PRIVACY_SIGNAL_RE = re.compile(
    r"\b(privacy\s+policy|personal\s+data|personal\s+information|gdpr|ccpa|data\s+retention|"
    r"train(?:ing)?\s+(?:our\s+|ai\s+|machine\s+learning\s+)?models?|third[- ]part(?:y|ies)|"
    r"subprocessors?|cookies?|opt[- ]out|delete\s+your\s+data|data\s+controller|soc\s*2)\b",
    re.IGNORECASE,
)

TERMS_SIGNAL_RE = re.compile(
    r"\b(terms\s+of\s+(?:service|use)|acceptable\s+use|intellectual\s+property|customer\s+data|"
    r"your\s+content|license\s+to\s+use|train(?:ing)?|ai\s+features?|artificial\s+intelligence|"
    r"indemnif|liability|arbitration|termination|governing\s+law)\b",
    re.IGNORECASE,
)

PRIVACY_PATHS = [
    "/privacy",
    "/privacy-policy",
    "/legal/privacy",
    "/legal/privacy-policy",
    "/en/privacy",
    "/trust/privacy",
]

TERMS_PATHS = [
    "/terms",
    "/terms-of-service",
    "/legal/terms",
    "/legal/terms-of-service",
    "/tos",
    "/legal/tos",
]


class _LinkExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            for k, v in attrs:
                if k.lower() == "href" and v:
                    self._href = v.strip()
                    self._text = []
                    break

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            txt = re.sub(r"\s+", " ", "".join(self._text)).strip()
            self.links.append((self._href, txt))
            self._href = None
            self._text = []


def _discover_policy_links(homepage_url: str, timeout: int = 12) -> tuple[list[str], list[str]]:
    """Fetch raw homepage HTML to discover real privacy & terms links."""
    priv_urls: list[str] = []
    terms_urls: list[str] = []
    parsed_home = urlparse(homepage_url)
    origin = f"{parsed_home.scheme}://{parsed_home.netloc}"

    try:
        req = Request(
            homepage_url,
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.9"},
        )
        ctx = ssl.create_default_context()
        with urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read(1_800_000).decode("utf-8", errors="replace")
        parser = _LinkExtractor()
        parser.feed(raw)
        parser.close()

        for href, label in parser.links:
            if href.startswith(("mailto:", "javascript:", "#")):
                continue
            full = urljoin(homepage_url, href)
            low_u = full.lower()
            low_l = label.lower()
            if ("privacy" in low_u or "privacy" in low_l) and full not in priv_urls:
                if not any(bad in low_u for bad in ("cookie-settings", "twitter.com", "linkedin.com", "youtube.com")):
                    priv_urls.append(full)
            if (
                any(k in low_u for k in ("/terms", "terms-of-service", "terms-of-use", "/tos", "/legal/terms"))
                or any(k in low_l for k in ("terms of service", "terms of use", "terms & conditions", "terms"))
            ) and full not in terms_urls:
                if not any(bad in low_u for bad in ("twitter.com", "linkedin.com", "youtube.com")):
                    terms_urls.append(full)
    except Exception:
        pass

    for p in PRIVACY_PATHS:
        u = origin + p
        if u not in priv_urls:
            priv_urls.append(u)
    for p in TERMS_PATHS:
        u = origin + p
        if u not in terms_urls:
            terms_urls.append(u)

    return priv_urls[:6], terms_urls[:5]


def _extract_focused_excerpts(text: str, max_chars: int = 16_000) -> str:
    """Keep intro + high-signal AI training / retention / deletion / compliance paragraphs within budget."""
    if len(text) <= max_chars:
        return text
    lines = text.splitlines()
    head_lines: list[str] = []
    head_len = 0
    for ln in lines:
        if head_len + len(ln) > 4500:
            break
        head_lines.append(ln)
        head_len += len(ln) + 1

    ai_kw = re.compile(
        r"(train|artificial intelligence|\bai\b|machine learning|\bllm\b|model|opt[- ]out|opt[- ]in|"
        r"retention|retain|delete|deletion|zero data|subprocessor|third[- ]part|sell|share|gdpr|ccpa|hipaa|soc\s*2|dpa|enterprise|customer data|user content|ownership|license)",
        re.IGNORECASE,
    )
    selected: list[str] = []
    sel_len = 0
    used_idx = set(range(len(head_lines)))
    for idx, ln in enumerate(lines):
        if idx in used_idx:
            continue
        if ai_kw.search(ln):
            # Include 1 line of surrounding context
            for j in (idx - 1, idx, idx + 1):
                if 0 <= j < len(lines) and j not in used_idx:
                    used_idx.add(j)
                    selected.append(lines[j])
                    sel_len += len(lines[j]) + 1
            if sel_len >= max_chars - head_len - 200:
                break

    combined = "\n".join(head_lines) + "\n\n[...HIGH-SIGNAL CLAUSES...]\n" + "\n".join(selected)
    return combined[:max_chars]


def _try_fetch_policy(urls: list[str], signal_re: re.Pattern[str]) -> dict[str, Any] | None:
    for u in urls:
        try:
            res = fetch_url(u, timeout=14)
            txt = res["clean_text"]
            sigs = len(signal_re.findall(txt))
            if len(txt) >= 600 and sigs >= 4:
                focused = _extract_focused_excerpts(txt, max_chars=15_000)
                return {
                    "url": res["final_url"],
                    "title": res["title"],
                    "char_count": len(txt),
                    "signals": sigs,
                    "content_hash": compute_content_hash(txt),
                    "excerpt": focused,
                }
        except Exception:
            continue
    return None


def _crawl_vendor(vendor: dict[str, Any], force: bool = False) -> dict[str, Any]:
    RAW_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = RAW_CACHE_DIR / f"{vendor['slug']}.json"
    if cache_path.exists() and not force:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached.get("privacy") or cached.get("terms"):
            return {"vendor": vendor, "cached": True, "record": cached}

    home = vendor.get("homepage_url") or vendor["pricing_url"]
    priv_candidates, terms_candidates = _discover_policy_links(home)
    privacy_doc = _try_fetch_policy(priv_candidates, PRIVACY_SIGNAL_RE)
    terms_doc = _try_fetch_policy(terms_candidates, TERMS_SIGNAL_RE)

    record = {
        "crawled_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "vendor": vendor,
        "privacy": privacy_doc,
        "terms": terms_doc,
    }
    if privacy_doc or terms_doc:
        cache_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"vendor": vendor, "cached": False, "record": record}


def main() -> None:
    parser = argparse.ArgumentParser(description="Crawl public Privacy & Terms pages for 238 global SaaS vendors")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    targets = EXPANDED_VENDORS[: args.limit] if args.limit else list(EXPANDED_VENDORS)
    print(f"[privacy-crawl] Crawling {len(targets)} SaaS vendors (workers={args.workers})...", flush=True)
    ok_both = 0
    ok_any = 0
    done = 0

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(_crawl_vendor, v, args.force): v for v in targets}
        for fut in as_completed(futs):
            done += 1
            res = fut.result()
            rec = res["record"]
            p_ok = bool(rec.get("privacy"))
            t_ok = bool(rec.get("terms"))
            if p_ok or t_ok:
                ok_any += 1
            if p_ok and t_ok:
                ok_both += 1
            tag = "CACHE" if res["cached"] else "FETCH"
            p_str = f"P({rec['privacy']['signals']}sig)" if p_ok else "P(-)"
            t_str = f"T({rec['terms']['signals']}sig)" if t_ok else "T(-)"
            print(f"  [{done:>3}/{len(targets)}] {tag} {res['vendor']['name']:<18} {p_str:<11} {t_str}", flush=True)

    print(f"\n[privacy-crawl] Done: targets={len(targets)} any_policy={ok_any} both_privacy_and_terms={ok_both}", flush=True)


if __name__ == "__main__":
    main()
