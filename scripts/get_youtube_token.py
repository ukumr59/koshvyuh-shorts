"""One-time LOCAL helper to generate a channel-verified YouTube OAuth refresh token.

Usage (on your own PC — never commit client_secret.json!):
    pip install google-auth-oauthlib google-api-python-client
    python scripts/get_youtube_token.py --client-secret client_secret.json --lang en
    python scripts/get_youtube_token.py --client-secret client_secret.json --lang hi
    python scripts/get_youtube_token.py --client-secret client_secret.json --lang ta

Checks that the channel you selected in Google's consent screen matches the exact
locked `youtube_channel_id` in config/channels.json before printing the secret name & token.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "channels.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--client-secret", type=Path, required=True)
    ap.add_argument("--lang", choices=["en", "hi", "ta"], required=True)
    ap.add_argument(
        "--save-to-gh",
        action="store_true",
        help="Automatically save the verified refresh token into GitHub Actions Secrets via gh CLI",
    )
    args = ap.parse_args()

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["channels"][args.lang]
    expected_cid = cfg["youtube_channel_id"]
    secret_name = cfg["env"]["yt_refresh_token"]

    print(f"\n=== Authenticating [{args.lang.upper()}] -> {cfg['label']} ({cfg['handle']}) ===")
    print(f"Expected Channel ID: {expected_cid}")
    print("Select THAT exact Brand Channel in the browser window that opens...\n")

    flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secret), SCOPES)
    creds = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="select_account consent",
    )

    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
    if not items:
        raise SystemExit("ERROR: No YouTube channel returned by OAuth login.")
    actual_cid = items[0]["id"]
    actual_title = items[0]["snippet"]["title"]

    if actual_cid != expected_cid:
        raise SystemExit(
            f"\nMISMATCH! You selected '{actual_title}' ({actual_cid}), "
            f"NOT {cfg['label']} ({expected_cid}).\n"
            f"Re-run and, after clicking your Gmail account, choose '{cfg['label']}' "
            f"(not your personal channel). If Google still skips the channel picker, "
            f"switch your active channel at https://www.youtube.com/channel_switcher first."
        )

    print(f"\nVERIFIED MATCH: {actual_title} ({actual_cid})")
    if args.save_to_gh:
        subprocess.run(
            ["gh", "secret", "set", secret_name, "-R", "ukumr59/koshvyuh-shorts"],
            input=creds.refresh_token,
            text=True,
            check=True,
        )
        print(f"SAVED TO GITHUB ACTIONS SECRET: {secret_name} (no copy-paste needed!)\n")
        return

    print(f"\nAdd this GitHub Actions secret at:")
    print("  https://github.com/ukumr59/koshvyuh-shorts/settings/secrets/actions")
    print(f"\n  Secret Name : {secret_name}")
    print(f"  Secret Value: {creds.refresh_token}\n")


if __name__ == "__main__":
    main()
