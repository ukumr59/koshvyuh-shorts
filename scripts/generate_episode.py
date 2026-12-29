"""Optional free-tier LLM episode generator (Gemini API or Groq).

Only runs when you explicitly pass --generate or when the curated queue runs out
AND GEMINI_API_KEY / GROQ_API_KEY is configured in GitHub Secrets.
Zero paid APIs required — curated queue works 100% offline.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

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

PROMPT_TEMPLATE = """Create a monetization-safe, factual, high-retention {duration_label} vertical finance/business episode JSON about:
"{topic}"

Rules:
- Strictly factual and educational. No guaranteed returns, no stock tips, no get-rich-quick claims.
- Audience: global founders learning India business + Indian audiences.
- OPENING STRUCTURE (MANDATORY):
  1. Scene 1 (`id: "hook"`, `pose: "hook_point"`): A punchy 1-2 line summary hook that grabs attention immediately.
  2. Scene 2 (`id: "intro"`, `pose: "explain"`): Kuber introduces the channel and himself right after the hook:
     - English: "Hi, you're watching Koshvyuh, I'm Kuber, and today we'll discuss ..."
     - Hindi: "नमस्ते, आप देख रहे हैं कोषव्यूह, मैं हूँ कुबेर, और आज हम बात करेंगे ..."
     - Tamil: "வணக்கம், நீங்கள் பார்ப்பது கோஷ்வியூஹ், நான் குபேர், இன்று நாம் பார்க்கப்போவது ..."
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
    "en": {{ "title": "...", "description": "...", "tags": ["..."], "pinned_comment": "...", "scenes": [{{ "id": "hook", "pose": "hook_point", "kicker": "...", "headline": "...", "narration": "...", "visual": {{ "type": "big_stat", "badge": "...", "value": "...", "label": "...", "sub": "..." }} }}] }},
    "hi": {{ ... }},
    "ta": {{ ... }}
  }}
}}
"""


def call_gemini(prompt: str, key: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
    resp = requests.post(
        url,
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4},
        },
        timeout=90,
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def call_groq(prompt: str, key: str) -> str:
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
            "response_format": {"type": "json_object"},
        },
        timeout=90,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default=None)
    ap.add_argument("--mode", choices=["short", "deep_dive"], default="short")
    args = ap.parse_args()

    existing = sorted(EPISODES_DIR.glob("*.json"))
    next_num = len(existing) + 1
    topic = args.topic or TOPIC_POOL[(next_num - 1) % len(TOPIC_POOL)]
    if args.mode == "deep_dive":
        duration_label = "4-to-6-minute deep-dive case study"
        scene_count_guidance = "10 to 14 detailed (450-850 words EN/HI, 350-650 words TA)"
    else:
        duration_label = "45-to-90-second"
        scene_count_guidance = "5 to 7 concise"
    prompt = PROMPT_TEMPLATE.format(
        topic=topic, duration_label=duration_label, scene_count_guidance=scene_count_guidance
    )

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()

    if gemini_key:
        raw = call_gemini(prompt, gemini_key)
    elif groq_key:
        raw = call_groq(prompt, groq_key)
    else:
        raise RuntimeError("No free LLM key set (GEMINI_API_KEY or GROQ_API_KEY).")

    data = json.loads(raw)
    slug = re.sub(r"[^a-z0-9-]+", "-", data.get("id", f"ep-{next_num}").lower()).strip("-")
    data["id"] = f"{next_num:03d}-{slug}" if not slug[:3].isdigit() else slug

    # Quick policy safety check before saving
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    blob = json.dumps(data, ensure_ascii=False).lower()
    for banned in policy["banned_phrases"]:
        if banned.lower() in blob:
            raise RuntimeError(f"Generated episode blocked by banned phrase: {banned}")

    out_path = EPISODES_DIR / f"{data['id']}.json"
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"GENERATED_EPISODE={out_path.as_posix()}", flush=True)


if __name__ == "__main__":
    main()
