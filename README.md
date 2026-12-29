# Koshvyuh Shorts & Reels Automation (`EN` / `HI` / `TA`)

Automated, **monetization-safe**, **$0-TTS** daily video pipeline producing crisp **1080×1920 @ 30fps** vertical finance & India business case studies featuring **Sutra** — a consistent, recognizable recurring mascot — for dedicated **English, Hindi, and Tamil** channels on **YouTube Shorts** and **Instagram Reels**.

---

## Why This Pipeline Works

- **Recurring Brand Character (`assets/character/poses/`):** 5 consistent Pixar-style 3D editorial poses (`hook_point`, `think`, `explain`, `shocked`, `win`) with clean transparent backgrounds. Zero flicker, zero uncanny valley, instant 0.5-second scroll recognition.
- **Broadcast-Crisp Motion Graphics (Remotion):** Pure CPU rendering in GitHub Actions (no Kaggle GPU queue timeouts). Animated charts, acquisition timelines, step playbooks, comparison cards, word-by-word karaoke subtitles, and native Devanagari & Tamil font shaping.
- **100% Free Neural TTS (`edge-tts`):** Indian English (`en-IN-PrabhatNeural`), Hindi (`hi-IN-MadhurNeural`), and Tamil (`ta-IN-ValluvarNeural`) with exact word-level timestamps and automatic fallback voices.
- **Monetization-Safe by Design:**
  - Procedural copyright-free background ambient bed + transition chimes (zero Content ID claims).
  - Hard QA gate (`scripts/qa_gate.py`) blocks hype/scam phrases ("guaranteed profit", "double your money", etc.), enforces disclaimers, sources, 5+ scenes, 3+ visual types, exact `1080×1920` H.264/AAC, `28–59s` duration, and `-14 LUFS` broadcast loudness.
- **All-Screen Safe Zones:** Critical headlines, visuals, mascot, and captions stay inside YouTube Shorts & Instagram Reels safe margins (`top ≥ 130px`, `right ≥ 136px`, captions above `bottom: 495px`).

---

## Curated Launch Library (6 Episodes × 3 Languages = 18 Videos)

1. `001-tata-jlr-acquisition` — How Tata Turned Ford's $2.3B Cast-Off Into a Profit Engine
2. `002-foreign-brand-india-entry` — 3 Legal Ways Global Brands Enter India (WOS vs JV vs Franchise)
3. `003-upi-zero-fee-economics` — If UPI Has Zero Fees, How Do Payment Apps Make Money?
4. `004-dmart-real-estate-moat` — D-Mart's Hidden Real Estate Secret
5. `005-zerodha-zero-ad-engine` — How Zerodha Built a Profit Machine With $0 Ad Spend
6. `006-money-framework-50-30-20-india` — Why Classic 50/30/20 Fails in India (And the Fix)

When the curated queue runs out, `scripts/generate_episode.py` can auto-draft new episodes using a free `GEMINI_API_KEY` or `GROQ_API_KEY` secret.

---

## One-Time Setup for Automated Uploads

Add these under **Settings → Secrets and variables → Actions**:

| Secret | Purpose |
| --- | --- |
| `YT_CLIENT_ID` | Google Cloud OAuth Client ID (YouTube Data API v3 enabled) |
| `YT_CLIENT_SECRET` | Google Cloud OAuth Client Secret |
| `YT_REFRESH_TOKEN_EN` | OAuth refresh token for **Koshvyuh Global** YouTube channel |
| `YT_REFRESH_TOKEN_HI` | OAuth refresh token for **Koshvyuh Hindi** YouTube channel |
| `YT_REFRESH_TOKEN_TA` | OAuth refresh token for **Koshvyuh Tamil** YouTube channel |
| `IG_USER_ID_EN` | Instagram Business/Creator User ID (English account) |
| `IG_USER_ID_HI` | Instagram Business/Creator User ID (Hindi account) |
| `IG_USER_ID_TA` | Instagram Business/Creator User ID (Tamil account) |
| `IG_ACCESS_TOKEN_EN` / `_HI` / `_TA` | Long-lived Page/IG access token (or set shared `META_SYSTEM_USER_TOKEN`) |
| `GEMINI_API_KEY` *(optional)* | Free-tier Gemini API key for auto-generating future episodes |
| `GROQ_API_KEY` *(optional)* | Free-tier Groq API key fallback for auto-generating episodes |

> **Important:** Instagram Graph API requires a **public HTTPS video URL**. Keep this repo **public** (zero secrets are committed here!) so GitHub Release MP4 URLs serve directly at `$0` cost — or swap `public_url` to Cloudflare R2/S3 if you prefer a private repo.

---

## Preview First (`publish=false`)

1. Go to **Actions → Koshvyuh Daily Production (EN / HI / TA) → Run workflow**.
2. Leave `publish` set to **`false`**.
3. Download the generated MP4s and QA reports from the workflow artifacts or GitHub Release.
4. Once satisfied with quality and voices, add your channel secrets — the daily `08:30 UTC (2:00 PM IST)` cron automatically produces, QA-checks, and publishes to all 6 channels.

---

## License

MIT
