# Open-Source Inspirations & Borrowed Patterns in KoshVyuh

KoshVyuh stays lightweight, **\$0/month**, and monetization-safe by borrowing the strongest architectural patterns from specialized open-source repos instead of gluing heavy frameworks together.

| Upstream Repo / Source | License / Cost | Pattern Borrowed | Where It Lives in KoshVyuh |
| :--- | :--- | :--- | :--- |
| [`harry0703/MoneyPrinterTurbo`](https://github.com/harry0703/MoneyPrinterTurbo) | MIT / \$0 | Free Pexels & Pixabay HD stock video B-roll fetching | [`scripts/fetch_broll.py`](../scripts/fetch_broll.py) |
| [`RayVentura/ShortGPT`](https://github.com/RayVentura/ShortGPT) | MIT / \$0 | Keyword-to-B-roll asset matching & automated scene assembly | [`scripts/fetch_broll.py`](../scripts/fetch_broll.py) |
| [`lcy362/agnes-video-generator`](https://github.com/lcy362/agnes-video-generator) | Open-source / promo API | Optional promo-tier `agnes-video-2.5-flash` AI hero-clip adapter with automatic fallback | [`scripts/fetch_broll.py`](../scripts/fetch_broll.py) |
| [`ukumr59/ange-enna-nadakkuthu`](https://github.com/ukumr59/ange-enna-nadakkuthu) | Own repo / \$0 | RSS news candidate discovery, scoring, and selection | [`scripts/discover_topics.py`](../scripts/discover_topics.py) |
| [`ukumr59/astro-hindi-ai`](https://github.com/ukumr59/astro-hindi-ai) | Own repo / \$0 | Jaccard token similarity check for topic diversity & anti-repetition | [`scripts/discover_topics.py`](../scripts/discover_topics.py) |
| [`sansan0/TrendRadar`](https://github.com/sansan0/TrendRadar) | Open-source / \$0 | Multi-source trend weighting + noise/safety filtering | [`scripts/discover_topics.py`](../scripts/discover_topics.py), [`scripts/seo_optimizer.py`](../scripts/seo_optimizer.py) |
| [`assafelovic/gpt-researcher`](https://github.com/assafelovic/gpt-researcher) | Apache-2.0 / \$0 | Source-grounded pre-script research + citation tracking before writing | [`scripts/generate_episode.py`](../scripts/generate_episode.py) |
| [`AI4Finance-Foundation/FinRobot`](https://github.com/AI4Finance-Foundation/FinRobot) | Apache-2.0 / \$0 | Financial metric grounding (verified figures, consistent currency units) | [`scripts/generate_episode.py`](../scripts/generate_episode.py) |
| [`The-AI-Alliance/deep-research-agent-for-applications`](https://github.com/The-AI-Alliance/deep-research-agent-for-applications) | Apache-2.0 / \$0 | Case-study narrative arc (*overview → moat/model → news → risks/lesson*) | [`scripts/generate_episode.py`](../scripts/generate_episode.py) |
| [`aipiratesMunich/open-strategy-firm`](https://github.com/aipiratesMunich/open-strategy-firm) | Open-source / \$0 | Consultant-grade strategic framing & red-team safety/accuracy gate | [`scripts/generate_episode.py`](../scripts/generate_episode.py), [`scripts/qa_gate.py`](../scripts/qa_gate.py) |
| [`remotion-dev/remotion`](https://github.com/remotion-dev/remotion) | Free for individuals/small teams | Local B-roll pre-download + Chromium/HarfBuzz native EN/HI/TA rendering | [`renderer/src/`](../renderer/src/), [`scripts/fetch_broll.py`](../scripts/fetch_broll.py) |

## Optional Free Secrets That Unlock Extra Capabilities
- `GEMINI_API_KEY` (already active): `gemini-3.8-flash-tts` expressive human male voice (`Orus`) + `gemini-3.8-flash` script generation.
- `PEXELS_API_KEY` (free 20k req/month at pexels.com/api): real 1080p looping HD video B-roll behind Kuber.
- `PIXABAY_API_KEY` (free at pixabay.com/api/docs): backup free HD stock video B-roll.
- `AGNES_API_KEY` (optional while promo lasts): AI-generated 4–8s hero clips, auto-fallback to Pexels/JPGs.
