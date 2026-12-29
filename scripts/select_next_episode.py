"""Selects the next unpublished episode from content/episodes/ deterministically."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EPISODES_DIR = ROOT / "content" / "episodes"
STATE_PATH = ROOT / "state" / "published.json"


def list_episodes() -> list[Path]:
    return sorted(p for p in EPISODES_DIR.glob("*.json") if p.is_file())


def select_next(explicit_id: str | None = None) -> Path:
    episodes = list_episodes()
    if not episodes:
        raise RuntimeError("No episode files found in content/episodes/")

    if explicit_id:
        for p in episodes:
            if p.stem == explicit_id or json.loads(p.read_text(encoding="utf-8"))["id"] == explicit_id:
                return p
        raise RuntimeError(f"Episode ID not found: {explicit_id}")

    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {"published_episodes": []}
    published = set(state.get("published_episodes", []))
    for p in episodes:
        ep_id = json.loads(p.read_text(encoding="utf-8"))["id"]
        if ep_id not in published:
            return p

    raise RuntimeError(
        "ALL_CURATED_EPISODES_PUBLISHED: Add new JSON episodes to content/episodes/ "
        "or configure GEMINI_API_KEY / GROQ_API_KEY for auto-generation."
    )


def mark_published(ep_id: str, results: dict) -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {"published_episodes": [], "history": []}
    if ep_id not in state["published_episodes"]:
        state["published_episodes"].append(ep_id)
    state.setdefault("history", []).append(
        {
            "episode_id": ep_id,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "results": results,
        }
    )
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode-id", default=None)
    ap.add_argument("--mark-published", default=None)
    ap.add_argument("--results-json", default="{}")
    args = ap.parse_args()

    if args.mark_published:
        mark_published(args.mark_published, json.loads(args.results_json))
        print(f"MARKED_PUBLISHED={args.mark_published}")
        return

    chosen = select_next(args.episode_id)
    print(chosen.as_posix())


if __name__ == "__main__":
    main()
