"""Self-updating trend-aware SEO engine for KoshVyuh (YouTube & Instagram).

Sources (100% free, zero paid API keys required):
- YouTube Suggest Autocomplete API (en / hi / ta live search intent)
- Google Trends Daily RSS (IN & US trending business/finance queries)
- Optional Gemini flash filter when GEMINI_API_KEY is available

Two modes:
1. `python scripts/seo_optimizer.py --refresh`
   Fetches fresh live search trends and writes config/seo_trends.json.
2. Imported by upload_youtube.py & upload_instagram.py to dynamically inject
   up-to-date SEO titles, structured descriptions, chapter timestamps,
   monetization-safe tags, and platform-appropriate hashtag counts.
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
TRENDS_PATH = ROOT / "config" / "seo_trends.json"
POLICY_PATH = ROOT / "config" / "monetization_policy.json"

SEED_QUERIES: dict[str, list[str]] = {
    "en": [
        "business case study",
        "india business strategy",
        "tata motors case study",
        "personal finance india",
        "how companies make money",
    ],
    "hi": [
        "business case study hindi",
        "paise kaise kamaye business",
        "tata motors success story hindi",
        "share market basics hindi",
        "startup strategy hindi",
    ],
    "ta": [
        "business case study tamil",
        "business ideas tamil",
        "tata motors story tamil",
        "money management tamil",
        "india business news tamil",
    ],
}

CORE_EVERGREEN: dict[str, list[str]] = {
    "en": ["business case study", "india business", "finance explained", "corporate strategy", "startup lessons", "wealth mindset"],
    "hi": ["business case study hindi", "indian business", "finance hindi", "startup hindi", "money habits hindi", "business strategy"],
    "ta": ["business case study tamil", "india business tamil", "finance tamil", "startup tamil", "money tips tamil", "business strategy"],
}


def _load_banned_phrases() -> list[str]:
    if not POLICY_PATH.exists():
        return []
    pol = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    out: list[str] = []
    for key in ("banned_phrases_en", "banned_phrases_hi", "banned_phrases_ta"):
        out.extend(p.lower() for p in pol.get(key, []))
    return out


BLOCKED_SEO_TERMS = (
    "quotex", "olymp", "binomo", "iq option", "pocket option", "betting",
    "gambling", "satta", "matka", "polymarket", "casino", "cramer", "stock tip",
    "buying ", "buy ", "think school", "malayalam", "telugu", "kannada",
)


def _is_safe(term: str, banned: list[str], lang: str | None = None) -> bool:
    low = term.lower().strip()
    if len(low) < 4 or len(low) > 60:
        return False
    if any(b in low for b in banned) or any(b in low for b in BLOCKED_SEO_TERMS):
        return False
    if lang == "en" and any(x in low for x in ("in hindi", "in tamil", "hindi", "tamil")):
        return False
    return True


def _fetch_yt_autocomplete(query: str, hl: str) -> list[str]:
    try:
        resp = requests.get(
            "https://suggestqueries.google.com/complete/search",
            params={"client": "firefox", "ds": "yt", "hl": hl, "gl": "IN", "q": query},
            timeout=10,
        )
        if resp.status_code >= 400:
            return []
        data = resp.json()
        return [str(x).strip() for x in data[1] if isinstance(x, str)]
    except Exception:
        return []


def _fetch_google_trends_rss(geo: str) -> list[str]:
    try:
        resp = requests.get(
            f"https://trends.google.com/trending/rss?geo={geo}",
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code >= 400:
            return []
        root = ET.fromstring(resp.text)
        items = root.findall(".//item/title")
        return [el.text.strip() for el in items if el.text]
    except Exception:
        return []


def _slug_hashtag(phrase: str) -> str:
    clean = re.sub(r"[^\w\u0900-\u097F\u0B80-\u0BFF]+", "", phrase.title())
    if not clean or len(clean) < 3 or len(clean) > 28:
        return ""
    return f"#{clean}"


def refresh_trends() -> dict[str, Any]:
    banned = _load_banned_phrases()
    by_lang: dict[str, list[str]] = {}
    for lang, seeds in SEED_QUERIES.items():
        collected: list[str] = []
        seen: set[str] = set()
        for q in seeds:
            for s in _fetch_yt_autocomplete(q, hl=lang):
                k = s.lower()
                if k not in seen and _is_safe(s, banned, lang=lang):
                    seen.add(k)
                    collected.append(s)
        # Keep top 20 clean search terms per language
        by_lang[lang] = collected[:20]

    # Broad finance/business pulse terms (filtered strictly for business relevance)
    finance_kw = ("stock", "market", "tata", "reliance", "upi", "rbi", "bank", "ipo", "tax", "gst", "rupee", "dollar", "gold", "invest", "tesla", "apple", "ford", "business", "company", "profit", "fund")
    raw_rss = _fetch_google_trends_rss("IN") + _fetch_google_trends_rss("US")
    hot_topics: list[str] = []
    seen_rss: set[str] = set()
    for t in raw_rss:
        low = t.lower()
        if low not in seen_rss and any(k in low for k in finance_kw) and _is_safe(t, banned):
            seen_rss.add(low)
            hot_topics.append(t)

    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "youtube_autocomplete_and_google_trends_rss",
        "evergreen": CORE_EVERGREEN,
        "trending_queries": by_lang,
        "hot_finance_topics": hot_topics[:15],
    }
    TRENDS_PATH.parent.mkdir(parents=True, exist_ok=True)
    TRENDS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SEO_TRENDS_UPDATED at={payload['updated_at']} counts={{en:{len(by_lang['en'])}, hi:{len(by_lang['hi'])}, ta:{len(by_lang['ta'])}, rss:{len(hot_topics)}}}")
    return payload


def _load_trends() -> dict[str, Any]:
    if not TRENDS_PATH.exists():
        return {"evergreen": CORE_EVERGREEN, "trending_queries": {}, "hot_finance_topics": []}
    try:
        return json.loads(TRENDS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"evergreen": CORE_EVERGREEN, "trending_queries": {}, "hot_finance_topics": []}


def _dedupe_tags(candidates: list[str], max_total_chars: int = 440, max_count: int = 15) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    used = 0
    for raw in candidates:
        t = str(raw).strip().lstrip("#")
        k = t.lower()
        if not t or k in seen or len(t) > 45:
            continue
        if used + len(t) + 1 > max_total_chars or len(out) >= max_count:
            break
        seen.add(k)
        out.append(t)
        used += len(t) + 1
    return out


def optimize_youtube_metadata(
    ep_lang: dict[str, Any],
    lang: str,
    cfg: dict[str, Any],
    duration_sec: float,
    manifest_scenes: list[dict[str, Any]] | None = None,
) -> tuple[str, str, list[str]]:
    """Build search-optimized YouTube title, description (with chapters), and tags."""
    trends = _load_trends()
    is_short = duration_sec <= 180.0

    # Title: front-load curiosity + keyword, append #Shorts only when <=180s
    title = ep_lang["title"].strip()
    if is_short and "#shorts" not in title.lower() and len(title) <= 91:
        title = f"{title} #Shorts"
    title = title[:100]

    # Chapter timestamps (hugely boosts YouTube Search & Google Key Moments for >60s videos)
    chapter_lines: list[str] = []
    if manifest_scenes and len(manifest_scenes) >= 3:
        for i, sc in enumerate(manifest_scenes):
            sec = 0 if i == 0 else int(max(0, round(float(sc.get("startSec", 0)))))
            mm, ss = divmod(sec, 60)
            label = str(sc.get("headline", sc.get("kicker", sc.get("id", "Section")))).replace("\n", " ").strip()
            chapter_lines.append(f"{mm:02d}:{ss:02d} {label[:50]}")

    # Rotate 2 live trending search hashtags alongside 3 core hashtags (YT best practice: 3-5 total!)
    live_terms = trends.get("trending_queries", {}).get(lang, [])
    live_tags_clean = [t for t in live_terms if _slug_hashtag(t)][:4]
    base_hashtags = list(cfg.get("default_hashtags", []))[:3]
    extra_hashtags = [_slug_hashtag(t) for t in live_tags_clean[:2]]
    hashtags: list[str] = []
    for h in base_hashtags + extra_hashtags + (["#Shorts"] if is_short else []):
        if h and h.lower() not in {x.lower() for x in hashtags}:
            hashtags.append(h)
    hashtags = hashtags[:6]

    desc_parts = [ep_lang["description"].strip()]
    if chapter_lines and not is_short:
        desc_parts.append("Chapters:\n" + "\n".join(chapter_lines))
    pinned = ep_lang.get("pinned_comment", "").strip()
    if pinned:
        desc_parts.append(f"Question for you: {pinned}")
    desc_parts.append(" ".join(hashtags))
    description = "\n\n".join(p for p in desc_parts if p)[:4900]

    # Tags: episode tags + evergreen + live autocomplete search queries
    tag_pool = (
        list(ep_lang.get("tags", []))
        + list(trends.get("evergreen", {}).get(lang, []))
        + live_terms[:6]
        + [cfg.get("brand_display", "KoshVyuh"), "KoshVyuh"]
    )
    tags = _dedupe_tags(tag_pool)
    return title, description, tags


def optimize_instagram_caption(
    ep_lang: dict[str, Any],
    lang: str,
    cfg: dict[str, Any],
) -> str:
    """Build reach-optimized Instagram Reels caption (save/comment hook + 8-12 clean hashtags)."""
    trends = _load_trends()
    live_terms = trends.get("trending_queries", {}).get(lang, [])
    hook_q = ep_lang.get("pinned_comment", "").strip()

    tags: list[str] = []
    for h in list(cfg.get("default_hashtags", [])) + [_slug_hashtag(t) for t in live_terms[:5]]:
        if h and h.lower() not in {x.lower() for x in tags}:
            tags.append(h)
    tags = tags[:12]

    body = ep_lang["description"].strip()
    parts = [body]
    if hook_q:
        parts.append(f"💬 {hook_q}")
    parts.append(" ".join(tags))
    return "\n\n".join(p for p in parts if p)[:2200]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="Fetch live YouTube & Google Trends SEO keywords")
    args = ap.parse_args()
    if args.refresh or not TRENDS_PATH.exists():
        refresh_trends()
    else:
        print(json.dumps(_load_trends(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
