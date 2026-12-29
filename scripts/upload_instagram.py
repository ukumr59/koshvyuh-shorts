"""Uploads an approved 9:16 MP4 as an Instagram Reel via Meta Graph API.

Meta requires a publicly reachable HTTPS video URL (e.g., GitHub Release asset URL).
Each language account (en / hi / ta) uses its own isolated IG_USER_ID_* secret.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import requests

from seo_optimizer import optimize_instagram_caption

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "channels.json"
GRAPH_VERSION = "v21.0"


def upload_reel(episode_path: Path, lang: str, video_url: str) -> dict:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["channels"][lang]
    env_keys = cfg["env"]

    ig_user_id = os.getenv(env_keys["ig_user_id"], "").strip()
    token = (
        os.getenv(env_keys["ig_access_token"], "").strip()
        or os.getenv(env_keys["ig_fallback_token"], "").strip()
    )

    if not (ig_user_id and token):
        print(
            f"IG_SKIP [{lang}]: Missing {env_keys['ig_user_id']} or access token.",
            flush=True,
        )
        return {"status": "skipped_missing_secrets", "lang": lang}

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    ep_lang = episode["languages"][lang]
    caption = optimize_instagram_caption(ep_lang, lang, cfg)

    base = f"https://graph.facebook.com/{GRAPH_VERSION}"

    # Step 1: Create REELS container
    create_resp = requests.post(
        f"{base}/{ig_user_id}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
        },
        timeout=60,
    )
    if create_resp.status_code >= 400:
        raise RuntimeError(f"IG_CREATE_FAILED [{lang}]: {create_resp.text}")
    creation_id = create_resp.json()["id"]
    print(f"IG_CONTAINER_CREATED [{lang}] id={creation_id}", flush=True)

    # Step 2: Poll until container status is FINISHED
    deadline = time.time() + 300
    status_code = "IN_PROGRESS"
    while time.time() < deadline:
        st_resp = requests.get(
            f"{base}/{creation_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=30,
        )
        data = st_resp.json()
        status_code = data.get("status_code", "")
        print(f"IG_CONTAINER_STATUS [{lang}] {status_code}", flush=True)
        if status_code == "FINISHED":
            break
        if status_code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"IG_CONTAINER_ERROR [{lang}]: {data}")
        time.sleep(10)

    if status_code != "FINISHED":
        raise TimeoutError(f"IG_CONTAINER_TIMEOUT [{lang}] last={status_code}")

    # Step 3: Publish Reel
    pub_resp = requests.post(
        f"{base}/{ig_user_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=60,
    )
    if pub_resp.status_code >= 400:
        raise RuntimeError(f"IG_PUBLISH_FAILED [{lang}]: {pub_resp.text}")
    media_id = pub_resp.json().get("id", "")
    print(f"IG_PUBLISH_OK [{lang}] media_id={media_id}", flush=True)
    return {"status": "uploaded", "lang": lang, "media_id": media_id}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=Path, required=True)
    ap.add_argument("--lang", choices=["en", "hi", "ta"], required=True)
    ap.add_argument("--video-url", required=True)
    args = ap.parse_args()
    res = upload_reel(args.episode, args.lang, args.video_url)
    print(json.dumps(res, indent=2), flush=True)


if __name__ == "__main__":
    main()
