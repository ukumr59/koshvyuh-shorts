"""HARD Monetization-Safety & Technical QA Gate.

Blocks any Short/Reel before upload if it violates:
- Finance/YMYL compliance (scam/hype phrases, missing disclaimer/sources)
- Editorial richness (scene count, visual diversity, word count bounds)
- Technical specs (1080x1920, H.264/AAC, yuv420p, duration, bitrate, non-silence)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "config" / "monetization_policy.json"


def run_cmd(cmd: list[str]) -> str:
    p = subprocess.run(cmd, text=True, capture_output=True)
    return (p.stdout or "") + (p.stderr or "")


def probe_media(video_path: Path) -> dict:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,bit_rate,size:stream=index,codec_type,codec_name,width,height,pix_fmt",
            "-of",
            "json",
            str(video_path),
        ],
        text=True,
    )
    return json.loads(out)


def check_mean_volume_db(video_path: Path) -> float | None:
    out = run_cmd(
        [
            "ffmpeg",
            "-i",
            str(video_path),
            "-af",
            "volumedetect",
            "-vn",
            "-f",
            "null",
            "-",
        ]
    )
    m = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", out)
    return float(m.group(1)) if m else None


def check_lufs(video_path: Path) -> float | None:
    out = run_cmd(
        [
            "ffmpeg",
            "-i",
            str(video_path),
            "-af",
            "ebur128=framelog=verbose",
            "-vn",
            "-f",
            "null",
            "-",
        ]
    )
    matches = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", out)
    return float(matches[-1]) if matches else None


def validate_episode_and_video(
    episode_path: Path, lang: str, video_path: Path, manifest_path: Path | None = None
) -> dict:
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    channels_cfg = json.loads((ROOT / "config" / "channels.json").read_text(encoding="utf-8"))["channels"][lang]
    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    ep_lang = episode["languages"][lang]

    checks: list[dict] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    # 0. Strict male-voice lock & lip-sync activity checks (when manifest is provided)
    if manifest_path is not None and manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        allowed = set(channels_cfg.get("tts_allowed_voices", [channels_cfg["tts_voice"]]))
        used = manifest.get("voicesUsed") or ([manifest["voiceUsed"]] if manifest.get("voiceUsed") else [])
        voice_ok = bool(used) and len(set(used)) == 1 and set(used).issubset(allowed)
        record("consistent_male_voice", voice_ok, f"used={used} allowed={sorted(allowed)}")

        mouth = manifest.get("mouthOpen") or []
        transitions = sum(1 for a, b in zip(mouth, mouth[1:]) if a != b)
        open_ratio = (sum(mouth) / len(mouth)) if mouth else 0.0
        lip_ok = len(mouth) >= 100 and transitions >= 25 and 0.10 <= open_ratio <= 0.78
        record(
            "lipsync_envelope_active",
            lip_ok,
            f"frames={len(mouth)} open_ratio={open_ratio:.2f} transitions={transitions}",
        )

    # 1. Policy & Monetization Safety checks
    combined_text = " ".join(
        [
            ep_lang.get("title", ""),
            ep_lang.get("description", ""),
            *[s.get("headline", "") for s in ep_lang.get("scenes", [])],
            *[s.get("narration", "") for s in ep_lang.get("scenes", [])],
        ]
    ).lower()
    hit_banned = [p for p in policy["banned_phrases"] if p.lower() in combined_text]
    record("no_banned_finance_claims", not hit_banned, f"hits={hit_banned}")

    record(
        "disclaimer_enabled",
        bool(episode.get("requires_disclaimer", False)),
        f"requires_disclaimer={episode.get('requires_disclaimer')}",
    )
    sources = episode.get("sources", [])
    record("editorial_sources_present", len(sources) >= 1, f"sources_count={len(sources)}")

    scenes = ep_lang.get("scenes", [])
    record("min_scenes", len(scenes) >= policy["min_scenes"], f"scenes={len(scenes)}")
    visual_types = {s.get("visual", {}).get("type") for s in scenes if s.get("visual")}
    record(
        "visual_diversity",
        len(visual_types) >= policy["min_visual_types"],
        f"visual_types={sorted(v for v in visual_types if v)}",
    )

    total_words = sum(len(s.get("narration", "").split()) for s in scenes)
    min_w = policy["min_words_by_lang"][lang]
    max_w = policy["max_words_by_lang"][lang]
    record("word_count_range", min_w <= total_words <= max_w, f"words={total_words} allowed=[{min_w},{max_w}]")

    # 1b. Hard narration-to-graphic number sync guard (never show unspoken stats on screen!)
    spoken_all = " ".join(s.get("narration", "") for s in scenes).lower()
    # Allow spelled-out English/Hindi/Tamil equivalents of 1/2/3/24 etc.
    spoken_nums = set(re.findall(r"\d+(?:\.\d+)?", spoken_all))
    ignore_nums = {"0", "1", "2", "3", "01", "02", "03", "001", "002", "003", "1999", "24"}
    unspoken: list[str] = []
    for s in scenes:
        vis = s.get("visual", {})
        graphic_text = " ".join(
            [
                s.get("headline", ""),
                str(vis.get("badge", "")),
                str(vis.get("value", "")),
                str(vis.get("label", "")),
                str(vis.get("hero_ratio", "")),
                str(vis.get("route_badge", "")),
                " ".join(str(i.get("display", "")) for i in vis.get("items", []) if isinstance(i, dict)),
            ]
        )
        for num in re.findall(r"\d+(?:\.\d+)?", graphic_text):
            norm = num.lstrip("0") or "0"
            if num in ignore_nums or norm in ignore_nums:
                continue
            if num not in spoken_nums and norm not in spoken_nums:
                tag = f"{s.get('id')}:{num}"
                if tag not in unspoken:
                    unspoken.append(tag)
    record("numbers_match_narration", not unspoken, f"unspoken={unspoken}")

    # 2. Technical Video checks
    if not video_path.exists() or video_path.stat().st_size == 0:
        record("video_file_exists", False, f"missing={video_path}")
    else:
        meta = probe_media(video_path)
        fmt = meta.get("format", {})
        streams = meta.get("streams", [])
        v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

        dur = float(fmt.get("duration", 0.0))
        record(
            "duration_sweet_spot",
            policy["min_duration_sec"] <= dur <= policy["max_duration_sec"],
            f"duration={dur:.2f}s allowed=[{policy['min_duration_sec']},{policy['max_duration_sec']}]",
        )

        bitrate_kbps = float(fmt.get("bit_rate", 0.0)) / 1000.0
        min_br = policy["required_editorial_signals"]["require_min_video_bitrate_kbps"]
        record("video_bitrate", bitrate_kbps >= min_br, f"bitrate={bitrate_kbps:.0f}kbps min={min_br}")

        req_w, req_h = policy["required_editorial_signals"]["require_resolution"]
        if v_stream:
            vw, vh = int(v_stream.get("width", 0)), int(v_stream.get("height", 0))
            record("resolution_9x16", (vw, vh) == (req_w, req_h), f"{vw}x{vh}")
            record("video_codec_h264", v_stream.get("codec_name") == "h264", str(v_stream.get("codec_name")))
            record("pixel_format_yuv420p", v_stream.get("pix_fmt") == "yuv420p", str(v_stream.get("pix_fmt")))
        else:
            record("video_stream_present", False, "no video stream")

        if a_stream:
            record("audio_codec_aac", a_stream.get("codec_name") == "aac", str(a_stream.get("codec_name")))
        else:
            record("audio_stream_present", False, "no audio stream")

        mean_db = check_mean_volume_db(video_path)
        record("audio_not_silent", mean_db is not None and mean_db > -40.0, f"mean_volume={mean_db}dB")

        lufs = check_lufs(video_path)
        lo_lufs, hi_lufs = policy["required_editorial_signals"]["require_audio_lufs_range"]
        record("audio_lufs_ok", lufs is not None and lo_lufs <= lufs <= hi_lufs, f"lufs={lufs} range=[{lo_lufs},{hi_lufs}]")

    passed = all(c["pass"] for c in checks)
    return {
        "episode_id": episode["id"],
        "language": lang,
        "video": str(video_path),
        "PASS": passed,
        "checks": checks,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=Path, required=True)
    ap.add_argument("--lang", choices=["en", "hi", "ta"], required=True)
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, default=None)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    result = validate_episode_and_video(args.episode, args.lang, args.video, args.manifest)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    if not result["PASS"]:
        raise SystemExit("QA_GATE_FAILED: Video blocked from upload for safety/quality.")


if __name__ == "__main__":
    main()
