"""Uploads an approved 9:16 MP4 as a YouTube Short via YouTube Data API v3.

Each language channel (en / hi / ta) uses its own isolated refresh token secret
so videos NEVER cross-post to the wrong language channel.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "channels.json"


def _probe_duration_sec(video_path: Path) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            text=True,
        ).strip()
        return float(out)
    except Exception:
        return 0.0


def upload_short(episode_path: Path, lang: str, video_path: Path, privacy: str = "public") -> dict:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["channels"][lang]
    env_keys = cfg["env"]

    client_id = os.getenv(env_keys["yt_client_id"], "").strip()
    client_secret = os.getenv(env_keys["yt_client_secret"], "").strip()
    refresh_token = os.getenv(env_keys["yt_refresh_token"], "").strip()

    if not (client_id and client_secret and refresh_token):
        print(
            f"YT_SKIP [{lang}]: Missing one of {env_keys['yt_client_id']}, "
            f"{env_keys['yt_client_secret']}, {env_keys['yt_refresh_token']}.",
            flush=True,
        )
        return {"status": "skipped_missing_secrets", "lang": lang}

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    ep_lang = episode["languages"][lang]
    dur_sec = _probe_duration_sec(video_path)
    is_short = dur_sec <= 180.0

    title = ep_lang["title"].strip()
    if is_short and "#shorts" not in title.lower() and len(title) <= 91:
        title = f"{title} #Shorts"
    title = title[:100]

    description = ep_lang["description"].strip()
    if is_short and "#Shorts" not in description and "#shorts" not in description:
        description = f"{description}\n\n#Shorts"

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=[
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly",
        ],
    )
    creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)

    # HARD channel-ID isolation guard: refuse to upload if refresh token maps to wrong language channel!
    expected_cid = cfg.get("youtube_channel_id", "").strip()
    if expected_cid:
        mine = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
        actual_cid = mine[0]["id"] if mine else ""
        if actual_cid != expected_cid:
            raise RuntimeError(
                f"YT_CHANNEL_MISMATCH [{lang}]: token belongs to '{actual_cid}', expected '{expected_cid}'. "
                "Refusing upload to prevent cross-language posting!"
            )

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": ep_lang.get("tags", [])[:15],
            "categoryId": cfg.get("youtube_category_id", "27"),
            "defaultLanguage": lang,
            "defaultAudioLanguage": lang,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()

    vid_id = resp.get("id", "")
    url = f"https://youtube.com/shorts/{vid_id}"
    print(f"YT_UPLOAD_OK [{lang}] id={vid_id} url={url}", flush=True)
    return {"status": "uploaded", "lang": lang, "video_id": vid_id, "url": url}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=Path, required=True)
    ap.add_argument("--lang", choices=["en", "hi", "ta"], required=True)
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default="public")
    args = ap.parse_args()
    res = upload_short(args.episode, args.lang, args.video, privacy=args.privacy)
    print(json.dumps(res, indent=2), flush=True)


if __name__ == "__main__":
    main()
