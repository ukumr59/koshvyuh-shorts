"""Automated India + Global business trend discovery & diversity scorer.

Inspired by:
- ukumr59/ange-enna-nadakkuthu (discover_candidates.py, score_candidates.py, select_candidate.py)
- ukumr59/astro-hindi-ai (content_engine/diversity.py)
- sansan0/TrendRadar: multi-feed business hot-topic scoring & filtering
- GNews RSS pattern: 100% free, zero API keys required!

Outputs ranked, monetization-safe, non-duplicate case-study ideas into state/topic_queue.json.
"""
from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
EPISODES_DIR = ROOT / "content" / "episodes"
TRENDS_PATH = ROOT / "config" / "seo_trends.json"
POLICY_PATH = ROOT / "config" / "monetization_policy.json"
QUEUE_PATH = ROOT / "state" / "topic_queue.json"

# 100% free public RSS feeds covering India + Global business strategy & finance
RSS_FEEDS: list[tuple[str, str]] = [
    ("google_news_india_biz", "https://news.google.com/rss/search?q=India+business+acquisition+OR+strategy+OR+IPO+when:7d&hl=en-IN&gl=IN&ceid=IN:en"),
    ("google_news_global_india", "https://news.google.com/rss/search?q=Tata+OR+Reliance+OR+Infosys+OR+Apple+India+OR+Zomato+business+when:7d&hl=en-IN&gl=IN&ceid=IN:en"),
    ("economic_times_biz", "https://economictimes.indiatimes.com/news/company/corporate-trends/rssfeeds/13352306.cms"),
    ("livemint_companies", "https://www.livemint.com/rss/companies"),
]

HIGH_SIGNAL_KEYWORDS: dict[str, int] = {
    "acquisition": 18, "acquire": 16, "deal": 12, "merger": 16, "turnaround": 18,
    "profit": 14, "revenue": 14, "billion": 14, "crore": 14, "valuation": 12,
    "ipo": 14, "strategy": 15, "expansion": 12, "india": 12, "global": 10,
    "tata": 14, "reliance": 14, "apple": 12, "tesla": 12, "zomato": 12,
    "upi": 14, "rbi": 10, "manufacturing": 12, "supply chain": 14, "startup": 12,
    "market share": 15, "moat": 16, "earnings": 10, "growth": 10,
}

BLOCKED_TOPICS = (
    "election", "minister", "parliament", "murder", "crime", "arrest", "scam",
    "betting", "casino", "gambling", "lottery", "porn", "celebrity", "cricket",
    "bollywood", "stock tip", "multibagger", "sure shot", "buy now", "quotex",
    "polymarket", "crypto pump", "war ", "killed", "crash death", "suicide",
)


def _tokens(text: str) -> set[str]:
    stop = {"the", "and", "for", "with", "that", "this", "from", "how", "why", "into", "over", "after", "news", "says", "india", "indian", "business"}
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in stop}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _load_existing_titles() -> list[set[str]]:
    sets: list[set[str]] = []
    for p in EPISODES_DIR.glob("*.json"):
        try:
            ep = json.loads(p.read_text(encoding="utf-8"))
            title = ep.get("languages", {}).get("en", {}).get("title", p.stem)
            sets.append(_tokens(f"{p.stem} {title}"))
        except Exception:
            continue
    return sets


def _load_trend_tokens() -> set[str]:
    if not TRENDS_PATH.exists():
        return set()
    try:
        data = json.loads(TRENDS_PATH.read_text(encoding="utf-8"))
        words: set[str] = set()
        for q in data.get("trending_queries", {}).get("en", []):
            words |= _tokens(q)
        for q in data.get("hot_finance_topics", []):
            words |= _tokens(q)
        return words
    except Exception:
        return set()


def _load_banned() -> list[str]:
    if not POLICY_PATH.exists():
        return []
    pol = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    out: list[str] = []
    for k in ("banned_phrases_en", "banned_phrases_hi", "banned_phrases_ta"):
        out.extend(p.lower() for p in pol.get(k, []))
    return out


def fetch_candidates() -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for source, url in RSS_FEEDS:
        try:
            resp = requests.get(url, timeout=12, headers={"User-Agent": "Mozilla/5.0 KoshVyuhBot/1.0"})
            if resp.status_code >= 400:
                continue
            root = ET.fromstring(resp.text)
            for item in root.findall(".//item")[:20]:
                title = (item.findtext("title") or "").strip()
                title = re.sub(r"\s*-\s*[^-]+$", "", title).strip()  # strip publisher suffix
                link = (item.findtext("link") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                if len(title) >= 24:
                    candidates.append({"source": source, "title": title, "url": link, "published": pub})
        except Exception as exc:
            print(f"DISCOVER_FEED_SKIP source={source} err={exc}", flush=True)
    return candidates


def score_and_select(candidates: list[dict[str, Any]], max_items: int = 12) -> list[dict[str, Any]]:
    banned = _load_banned()
    trend_toks = _load_trend_tokens()
    existing_sets = _load_existing_titles()

    scored: list[dict[str, Any]] = []
    picked_sets: list[set[str]] = []

    for c in candidates:
        low = c["title"].lower()
        if any(b in low for b in BLOCKED_TOPICS) or any(b in low for b in banned):
            continue
        toks = _tokens(c["title"])
        if len(toks) < 3:
            continue
        # Diversity check vs already-published/curated episodes (astro-hindi-ai diversity.py pattern)
        if any(_jaccard(toks, ex) >= 0.42 for ex in existing_sets):
            continue

        score = 20
        for kw, pts in HIGH_SIGNAL_KEYWORDS.items():
            if kw in low:
                score += pts
        # Boost alignment with live YouTube / Google search trends (TrendRadar pattern)
        overlap = len(toks & trend_toks)
        score += min(20, overlap * 6)
        # Prefer concrete dollar/crore/percent hooks
        if re.search(r"(\$|₹|rs\.?|%|billion|crore|million)", low):
            score += 12

        scored.append({**c, "score": score, "tokens": toks})

    scored.sort(key=lambda x: x["score"], reverse=True)

    # Deduplicate among newly picked candidates
    final: list[dict[str, Any]] = []
    for item in scored:
        if any(_jaccard(item["tokens"], ps) >= 0.42 for ps in picked_sets):
            continue
        picked_sets.append(item["tokens"])
        final.append(
            {
                "topic": item["title"],
                "source": item["source"],
                "url": item["url"],
                "published": item["published"],
                "score": item["score"],
            }
        )
        if len(final) >= max_items:
            break
    return final


def refresh_queue() -> dict[str, Any]:
    raw = fetch_candidates()
    ranked = score_and_select(raw, max_items=12)
    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scanned_items": len(raw),
        "candidates": ranked,
    }
    QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    QUEUE_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"TOPIC_QUEUE_UPDATED scanned={len(raw)} selected={len(ranked)} top={ranked[0]['topic'] if ranked else 'NONE'}")
    return payload


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--pick-best", action="store_true", help="Print only the #1 untapped trending business topic")
    args = ap.parse_args()

    if args.refresh or not QUEUE_PATH.exists():
        data = refresh_queue()
    else:
        data = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))

    if args.pick_best:
        cands = data.get("candidates", [])
        if cands:
            print(cands[0]["topic"])
    elif not args.refresh:
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
