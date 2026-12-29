"""Fact-grounded, consultant-grade episode generator for KoshVyuh.

Inspired by:
- assafelovic/gpt-researcher: Pre-script source gathering & citation tracking
- AI4Finance-Foundation/FinRobot: Financial metric grounding & consistent currencies
- The-AI-Alliance/deep-research-agent-for-applications: Structured case-study arc
- aipiratesMunich/open-strategy-firm: Strategic consultant tone & red-team framing
- ukumr59/ange-enna-nadakkuthu + sansan0/TrendRadar: Picks #1 trending topic from discover_topics.py

Uses free-tier Gemini 3.8 Flash (fallback: Gemini 2.5 Flash -> Groq Llama 3.3 70B).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
EPISODES_DIR = ROOT / "content" / "episodes"
POLICY_PATH = ROOT / "config" / "monetization_policy.json"

TOPIC_POOL = [
    "How Amul's cooperative model scaled dairy across India without middlemen",
    "Why Asian Paints built the smartest supply chain in Indian retail",
    "How Apple turned India into a major global manufacturing hub",
    "How McDonald's localized its menu and pricing to win India",
    "Why Maruti Suzuki dominated India's car market for decades",
    "How Zomato and Blinkit cracked quick commerce unit economics",
    "Why compounding beats market timing: the 10-year rule explained simply",
    "How Indian SaaS companies sell globally from Chennai and Bengaluru",
    "GST basics every foreign founder entering India must understand",
    "How Titan turned Tanishq into a trusted jewelry powerhouse in India",
]

PROMPT_TEMPLATE = """Create a monetization-safe, factual, Bloomberg / Think School caliber {duration_label} vertical finance/business episode JSON about:
"{topic}"

GROUNDED PUBLIC RESEARCH (use ONLY verified facts/numbers from here or well-established public record; NEVER invent revenue or growth numbers):
{research_context}

Rules:
- STRICTLY Harvard Business School / Think School / Bloomberg Originals caliber. ZERO generic "patience wins" or kindergarten summary fluff!
- Every episode MUST include: (a) boardroom conflict/stakes, (b) real balance-sheet/debt/unit-economics mechanics, (c) specific verified numbers & dates, and (d) a counter-intuitive strategic insight plus a smart closing question.
- Strictly factual, educational, consultant-grade strategy breakdown. No guaranteed returns, no stock tips, no hype.
- Consistent currency units in bar/comparison charts (never mix USD & GBP on one bar scale without converting!).
- Audience: global founders learning India business + Indian audiences.
- OPENING STRUCTURE (MANDATORY):
  1. Scene 1 (`id: "hook"`, `pose: "hook_point"`, `backdrop: "hook_suv.jpg"`, `mood: "amber"`, `layout: "hero"`): A punchy 1-2 line summary hook with a concrete fact/number.
  2. Scene 2 (`id: "intro"`, `pose: "explain"`, `backdrop: "victory_studio.jpg"`, `mood: "gold"`, `layout: "hero"`): Kuber introduces the channel and himself right after the hook:
     - English: "Hi, you're watching Koshvyuh, I'm Kuber, and today we'll discuss ..."
     - Hindi: "नमस्ते, आप देख रहे हैं कोषव्यूह, मैं हूँ कुबेर, और आज हम बात करेंगे ..."
     - Tamil: "வணக்கம், நீங்கள் பார்ப்பது கோஷ்வியூஹ், நான் குபேர், இன்று நாம் பார்க்கப்போவது ..."
- NARRATIVE ARC (deep-research + strategy-consultant structure):
  Hook -> Intro -> Stakes/Backstory (`crimson`, `crash_2008.jpg`, `split_right`) -> Strategic Moat / Playbook (`cyan`, `factory.jpg`, `split_left`) -> Verified Numbers (`amber`, `global_skyline.jpg`, `focus_data`) -> Playbook Lesson / Comparison (`emerald`, `factory.jpg`, `split_right`) -> CTA (`gold`, `victory_studio.jpg`, `hero`).
- Include a concise English `broll_query` (3-6 words) on every scene for free HD stock video matching (e.g., "indian corporate skyscraper night").
- Must provide 3 languages: "en" (natural crisp English), "hi" (natural Hindi in Devanagari script), "ta" (natural Tamil in Tamil script).
- Each language needs {scene_count_guidance} scenes with distinct poses from: ["hook_point", "think", "explain", "shocked", "win"] and at least 3 distinct visual types from: ["big_stat", "timeline", "steps", "bars", "comparison", "cta_card"].
- Output ONLY valid JSON matching this exact top-level schema:
{{
  "id": "slug-name",
  "category": "Business Case Study",
  "audience": "global_and_india",
  "requires_disclaimer": true,
  "sources": ["Public source 1", "Public source 2"],
  "languages": {{
    "en": {{ "title": "...", "description": "...", "tags": ["..."], "pinned_comment": "...", "scenes": [{{ "id": "hook", "pose": "hook_point", "backdrop": "hook_suv.jpg", "mood": "amber", "layout": "hero", "broll_query": "...", "kicker": "...", "headline": "...", "narration": "...", "visual": {{ "type": "big_stat", "badge": "...", "value": "...", "label": "...", "sub": "..." }} }}] }},
    "hi": {{ ... }},
    "ta": {{ ... }}
  }}
}}
"""


def gather_research_context(topic: str) -> tuple[str, list[str]]:
    """Gather free public news + Wikipedia summary context before scripting (gpt-researcher pattern)."""
    snippets: list[str] = []
    sources: list[str] = []

    # 1. Google News RSS for recent factual context
    try:
        q = quote(topic[:80])
        rss_url = f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
        resp = requests.get(rss_url, timeout=10, headers={"User-Agent": "Mozilla/5.0 KoshVyuhBot/1.0"})
        if resp.status_code < 400:
            root = ET.fromstring(resp.text)
            for item in root.findall(".//item")[:5]:
                title = (item.findtext("title") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                if title:
                    snippets.append(f"- News ({pub[:16]}): {title}")
                    sources.append(title)
    except Exception:
        pass

    # 2. Wikipedia search summary for durable historical facts (free, no key)
    try:
        w = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "query", "list": "search", "srsearch": topic[:60], "srlimit": 2, "format": "json"},
            timeout=10,
            headers={"User-Agent": "KoshVyuhResearchBot/1.0"},
        )
        if w.status_code < 400:
            hits = w.json().get("query", {}).get("search", [])
            for h in hits[:2]:
                clean = re.sub(r"<[^>]+>", "", h.get("snippet", "")).strip()
                page_title = h.get("title", "")
                if clean:
                    snippets.append(f"- Background ({page_title}): {clean}")
                    sources.append(f"Wikipedia: {page_title}")
    except Exception:
        pass

    if not snippets:
        return "No live snippets fetched; rely only on well-established conservative public facts and avoid speculative numbers.", []
    return "\n".join(snippets[:7]), sources[:5]


def call_gemini(prompt: str, key: str) -> str:
    headers = {"Content-Type": "application/json", "x-goog-api-key": key}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.35},
    }
    last_err: Exception | None = None
    for model in ("gemini-3.8-flash", "gemini-2.5-flash"):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            resp = requests.post(url, headers=headers, json=payload, timeout=90)
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"ALL_GEMINI_MODELS_FAILED: {last_err}")


def call_groq(prompt: str, key: str) -> str:
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.35,
            "response_format": {"type": "json_object"},
        },
        timeout=90,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _pick_trending_topic(next_num: int) -> str:
    try:
        from discover_topics import refresh_queue, QUEUE_PATH

        data = json.loads(QUEUE_PATH.read_text(encoding="utf-8")) if QUEUE_PATH.exists() else refresh_queue()
        cands = data.get("candidates", [])
        if cands:
            return cands[0]["topic"]
    except Exception:
        pass
    return TOPIC_POOL[(next_num - 1) % len(TOPIC_POOL)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default=None)
    ap.add_argument("--mode", choices=["short", "deep_dive"], default="short")
    args = ap.parse_args()

    existing = sorted(EPISODES_DIR.glob("*.json"))
    next_num = len(existing) + 1
    topic = args.topic or _pick_trending_topic(next_num)
    if args.mode == "deep_dive":
        duration_label = "4-to-6-minute deep-dive case study"
        scene_count_guidance = "10 to 14 detailed (450-850 words EN/HI, 350-650 words TA)"
    else:
        duration_label = "55-to-90-second"
        scene_count_guidance = "6 to 7 concise"

    research_context, auto_sources = gather_research_context(topic)
    prompt = PROMPT_TEMPLATE.format(
        topic=topic,
        duration_label=duration_label,
        scene_count_guidance=scene_count_guidance,
        research_context=research_context,
    )

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()

    if gemini_key:
        raw = call_gemini(prompt, gemini_key)
    elif groq_key:
        raw = call_groq(prompt, groq_key)
    else:
        raise SystemExit("NO_LLM_KEY: Set GEMINI_API_KEY or GROQ_API_KEY to auto-generate episodes.")

    data = json.loads(raw)
    if auto_sources:
        existing_src = list(data.get("sources", []))
        for s in auto_sources:
            if s not in existing_src:
                existing_src.append(s)
        data["sources"] = existing_src[:8]

    slug = re.sub(r"[^a-z0-9]+", "-", data.get("id", f"topic-{next_num}").lower()).strip("-")
    out_path = EPISODES_DIR / f"{next_num:03d}-{slug}.json"
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"GENERATED_EPISODE={out_path} topic={topic!r}")


if __name__ == "__main__":
    main()
