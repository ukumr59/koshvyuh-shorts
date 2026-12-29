"""Hybrid $0 B-Roll fetcher for KoshVyuh (Remotion background video clips).

Inspired by:
- harry0703/MoneyPrinterTurbo (MIT) & RayVentura/ShortGPT: Pexels & Pixabay free HD video APIs
- lcy362/agnes-video-generator: Optional promo-tier AI video clips via AGNES_API_KEY
- Remotion best practice: Pre-download & transcode locally into renderer/public/broll/
  so parallel renders never hit API throttling or codec glitches.

Priority order per scene (100% automatic graceful fallback, $0 forever):
1. Existing manual hero clip in assets/backdrops/clips/<scene_id>.mp4 (e.g., Seedance/Wan 2.2)
2. AGNES_API_KEY (optional promo-tier agnes-video-2.5-flash 4-8s AI clip)
3. PEXELS_API_KEY (free 20,000 req/month commercial-safe HD vertical video)
4. PIXABAY_API_KEY (free commercial-safe HD video)
5. Returns None -> Remotion seamlessly uses our 5 bundled cinematic 9:16 JPG backdrops!
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import time
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
MANUAL_CLIPS_DIR = ROOT / "assets" / "backdrops" / "clips"
CACHE_DIR = ROOT / "output" / "broll_cache"

# Default atmospheric business documentary search queries per scene type/mood
SCENE_QUERIES: dict[str, str] = {
    "hook": "luxury dark car headlights night cinematic",
    "intro": "modern dark architecture golden light rays",
    "context": "rainy city skyscrapers financial district night",
    "strategy": "industrial factory dramatic lighting automotive",
    "data": "city skyline twilight aerial traffic lights",
    "lesson": "corporate boardroom glass office moody",
    "cta": "golden abstract bokeh dark particles",
}


def _transcode_vertical_loop(src_mp4: Path, dst_mp4: Path, max_sec: int = 10) -> bool:
    """Normalize any downloaded clip to silent 1080x1920 30fps yuv420p H.264 loop."""
    try:
        dst_mp4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(src_mp4),
                "-t",
                str(max_sec),
                "-an",
                "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-movflags",
                "+faststart",
                str(dst_mp4),
            ],
            check=True,
        )
        return dst_mp4.exists() and dst_mp4.stat().st_size > 20_000
    except Exception as exc:
        print(f"BROLL_TRANSCODE_SKIP err={exc}", flush=True)
        return False


def _fetch_pexels_video(query: str, api_key: str, out_raw: Path) -> bool:
    try:
        resp = requests.get(
            "https://api.pexels.com/videos/search",
            headers={"Authorization": api_key},
            params={"query": query, "orientation": "portrait", "size": "medium", "per_page": 6},
            timeout=20,
        )
        if resp.status_code >= 400:
            print(f"PEXELS_SKIP status={resp.status_code}", flush=True)
            return False
        videos = resp.json().get("videos", [])
        for v in videos:
            files = sorted(
                [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("height", 0) >= 960],
                key=lambda x: abs(x.get("height", 1920) - 1920),
            )
            if not files:
                continue
            dl = requests.get(files[0]["link"], timeout=45, stream=True)
            if dl.status_code >= 400:
                continue
            out_raw.parent.mkdir(parents=True, exist_ok=True)
            with out_raw.open("wb") as wf:
                for chunk in dl.iter_content(chunk_size=131072):
                    if chunk:
                        wf.write(chunk)
            if out_raw.stat().st_size > 50_000:
                return True
        return False
    except Exception as exc:
        print(f"PEXELS_SKIP err={exc}", flush=True)
        return False


def _fetch_pixabay_video(query: str, api_key: str, out_raw: Path) -> bool:
    try:
        resp = requests.get(
            "https://pixabay.com/api/videos/",
            params={"key": api_key, "q": query, "per_page": 6, "safesearch": "true"},
            timeout=20,
        )
        if resp.status_code >= 400:
            print(f"PIXABAY_SKIP status={resp.status_code}", flush=True)
            return False
        for hit in resp.json().get("hits", []):
            vids = hit.get("videos", {})
            pick = vids.get("large") or vids.get("medium")
            if not pick or not pick.get("url"):
                continue
            dl = requests.get(pick["url"], timeout=45, stream=True)
            if dl.status_code >= 400:
                continue
            out_raw.parent.mkdir(parents=True, exist_ok=True)
            with out_raw.open("wb") as wf:
                for chunk in dl.iter_content(chunk_size=131072):
                    if chunk:
                        wf.write(chunk)
            if out_raw.stat().st_size > 50_000:
                return True
        return False
    except Exception as exc:
        print(f"PIXABAY_SKIP err={exc}", flush=True)
        return False


def _fetch_agnes_video(prompt: str, api_key: str, base_url: str, out_raw: Path) -> bool:
    """Optional promo-tier Agnes Video 2.5 Flash adapter (gracefully skips on quota/errors)."""
    try:
        create = requests.post(
            f"{base_url.rstrip('/')}/videos/generations",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "agnes-video-2.5-flash",
                "prompt": f"{prompt}, moody dark Bloomberg documentary aesthetic, vertical 9:16, no text, no logos",
                "duration": 5,
                "aspect_ratio": "9:16",
            },
            timeout=30,
        )
        if create.status_code >= 400:
            print(f"AGNES_SKIP status={create.status_code}", flush=True)
            return False
        data = create.json()
        vid_url = data.get("url") or (data.get("data") or [{}])[0].get("url")
        task_id = data.get("id") or data.get("task_id")

        if not vid_url and task_id:
            deadline = time.time() + 90
            while time.time() < deadline:
                time.sleep(6)
                st = requests.get(
                    f"{base_url.rstrip('/')}/videos/generations/{task_id}",
                    headers={"Authorization": f"Bearer {api_key}"},
                    timeout=20,
                )
                if st.status_code >= 400:
                    return False
                sj = st.json()
                vid_url = sj.get("url") or (sj.get("data") or [{}])[0].get("url")
                if vid_url:
                    break
                if str(sj.get("status", "")).lower() in ("failed", "error"):
                    return False

        if not vid_url:
            return False
        dl = requests.get(vid_url, timeout=60, stream=True)
        if dl.status_code >= 400:
            return False
        out_raw.parent.mkdir(parents=True, exist_ok=True)
        with out_raw.open("wb") as wf:
            for chunk in dl.iter_content(chunk_size=131072):
                if chunk:
                    wf.write(chunk)
        return out_raw.stat().st_size > 50_000
    except Exception as exc:
        print(f"AGNES_SKIP err={exc}", flush=True)
        return False


def fetch_scene_broll(scene: dict[str, Any], episode_id: str, public_broll_dir: Path) -> str | None:
    """Resolve a silent 1080x1920 looping MP4 for a scene, returning its public relative path or None."""
    scene_id = str(scene.get("id", "scene"))
    query = str(scene.get("broll_query") or SCENE_QUERIES.get(scene_id) or "modern city skyline night").strip()
    cache_key = hashlib.sha1(f"{episode_id}:{scene_id}:{query}".encode("utf-8")).hexdigest()[:12]
    public_broll_dir.mkdir(parents=True, exist_ok=True)
    final_name = f"{scene_id}_{cache_key}.mp4"
    final_path = public_broll_dir / final_name

    # 1. Manual hero clip drop-in (e.g., Seedance / Wan 2.2 clip)
    manual_candidates = [
        MANUAL_CLIPS_DIR / f"{episode_id}_{scene_id}.mp4",
        MANUAL_CLIPS_DIR / f"{scene_id}.mp4",
    ]
    for mc in manual_candidates:
        if mc.exists() and mc.stat().st_size > 50_000:
            if _transcode_vertical_loop(mc, final_path):
                print(f"BROLL_OK source=manual scene={scene_id} file={final_name}", flush=True)
                return f"broll/{final_name}"

    if final_path.exists() and final_path.stat().st_size > 20_000:
        return f"broll/{final_name}"

    raw_mp4 = CACHE_DIR / f"raw_{cache_key}.mp4"
    agnes_key = os.getenv("AGNES_API_KEY", "").strip()
    agnes_base = os.getenv("AGNES_API_BASE", "https://api.agnes-ai.com/v1").strip()
    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    pixabay_key = os.getenv("PIXABAY_API_KEY", "").strip()

    # 2. Optional promo-tier Agnes Video 2.5 Flash
    if agnes_key and _fetch_agnes_video(query, agnes_key, agnes_base, raw_mp4):
        if _transcode_vertical_loop(raw_mp4, final_path):
            raw_mp4.unlink(missing_ok=True)
            print(f"BROLL_OK source=agnes scene={scene_id} file={final_name}", flush=True)
            return f"broll/{final_name}"

    # 3. Pexels free HD vertical stock video
    if pexels_key and _fetch_pexels_video(query, pexels_key, raw_mp4):
        if _transcode_vertical_loop(raw_mp4, final_path):
            raw_mp4.unlink(missing_ok=True)
            print(f"BROLL_OK source=pexels scene={scene_id} file={final_name}", flush=True)
            return f"broll/{final_name}"

    # 4. Pixabay free HD stock video
    if pixabay_key and _fetch_pixabay_video(query, pixabay_key, raw_mp4):
        if _transcode_vertical_loop(raw_mp4, final_path):
            raw_mp4.unlink(missing_ok=True)
            print(f"BROLL_OK source=pixabay scene={scene_id} file={final_name}", flush=True)
            return f"broll/{final_name}"

    raw_mp4.unlink(missing_ok=True)
    return None
