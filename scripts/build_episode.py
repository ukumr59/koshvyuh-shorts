"""Synthesizes free male-locked neural TTS (edge-tts) per scene, collects exact
word-level timestamps, computes a real 30fps audio-energy lip-sync envelope for
Kuber's mouth animation, mixes subtle copyright-free procedural SFX/ambient bed,
normalizes audio to -14 LUFS, and writes a Remotion-ready EpisodeManifest JSON.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
RENDERER_PUBLIC = ROOT / "renderer" / "public"
POSE_SRC_DIR = ROOT / "assets" / "character" / "poses"
PAUSE_BETWEEN_SCENES_SEC = 0.14
FPS = 30


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


async def synth_scene_with_words(
    text: str,
    preferred_voice: str,
    fallback_voices: list[str],
    rate: str,
    pitch: str,
    out_mp3: Path,
) -> tuple[list[dict[str, Any]], str]:
    """Retry the preferred male voice aggressively before trying male backups."""
    candidates = [preferred_voice] + [v for v in fallback_voices if v != preferred_voice]
    last_err: Exception | None = None
    for idx, v in enumerate(candidates):
        max_attempts = 8 if idx == 0 else 4
        for attempt in range(max_attempts):
            try:
                words: list[dict[str, Any]] = []
                comm = edge_tts.Communicate(text=text, voice=v, rate=rate, pitch=pitch)
                audio_chunks = bytearray()
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        audio_chunks.extend(chunk["data"])
                    elif ctype == "WordBoundary":
                        offset_sec = float(chunk["offset"]) / 10_000_000.0
                        dur_sec = float(chunk["duration"]) / 10_000_000.0
                        words.append(
                            {
                                "word": str(chunk["text"]).strip(),
                                "startSec": round(offset_sec, 3),
                                "endSec": round(offset_sec + max(0.08, dur_sec), 3),
                            }
                        )
                if len(audio_chunks) < 1000:
                    raise RuntimeError(f"Empty audio returned for voice={v}")
                out_mp3.write_bytes(bytes(audio_chunks))
                return words, v
            except Exception as exc:
                last_err = exc
                print(f"TTS_RETRY voice={v} attempt={attempt + 1}/{max_attempts} err={exc}", flush=True)
                await asyncio.sleep(min(8.0, 1.4 * (attempt + 1)))
    raise RuntimeError(f"ALL_MALE_TTS_VOICES_FAILED: {last_err}")


def fallback_distribute_words(text: str, duration_sec: float) -> list[dict[str, Any]]:
    tokens = [t for t in text.split() if t.strip()]
    if not tokens:
        return []
    weights = [max(1, len(t)) for t in tokens]
    total_w = sum(weights)
    cursor = 0.05
    usable = max(0.4, duration_sec - 0.15)
    out = []
    for tok, w in zip(tokens, weights):
        span = usable * (w / total_w)
        out.append({"word": tok, "startSec": round(cursor, 3), "endSec": round(cursor + span, 3)})
        cursor += span
    return out


def compute_mouth_open_envelope(voice_wav: Path, total_dur: float, fps: int = FPS) -> list[int]:
    """Compute a crisp, natural 30fps binary lip-sync track (0=closed, 1=open) from vocal RMS energy."""
    with wave.open(str(voice_wav), "rb") as wf:
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    total_vid_frames = max(1, int(math.ceil(total_dur * fps)))
    hop = max(1, int(sr / fps))

    rms_vals = np.zeros(total_vid_frames, dtype=np.float32)
    for i in range(total_vid_frames):
        a = i * hop
        b = min(len(samples), a + hop)
        if b > a:
            seg = samples[a:b]
            rms_vals[i] = float(np.sqrt(np.mean(seg * seg)))

    active = rms_vals[rms_vals > 0.015]
    if active.size == 0:
        return [0] * total_vid_frames

    # Adaptive threshold tied to the voice's real energy distribution
    ref = float(np.percentile(active, 75))
    thresh = max(0.022, ref * 0.42)
    raw_open = (rms_vals >= thresh).astype(np.int32)

    # Also enforce brief syllabic dips during very long continuous vowels (>8 frames open)
    # and smooth 1-frame blips so Kuber's lips look natural and articulate.
    out = raw_open.copy()
    for i in range(1, total_vid_frames - 1):
        if out[i - 1] == out[i + 1] and out[i] != out[i - 1]:
            out[i] = out[i - 1]

    run_len = 0
    for i in range(total_vid_frames):
        if out[i] == 1:
            run_len += 1
            if run_len >= 8:
                out[i] = 0
                if i + 1 < total_vid_frames:
                    out[i + 1] = 0
                run_len = 0
        else:
            run_len = 0

    return [int(x) for x in out]


def generate_sfx_bed(
    total_dur: float,
    scene_starts: list[float],
    out_wav: Path,
    sr: int = 44100,
) -> None:
    """Create a 100% original, copyright-free subtle ambient pad + soft chime on scene cuts."""
    n_samples = int(total_dur * sr) + sr
    buf = [0.0] * n_samples

    freqs = (73.42, 110.0, 185.0)
    for i in range(n_samples):
        t = i / sr
        env = min(1.0, t / 0.8) * min(1.0, max(0.0, (total_dur - t) / 1.0))
        mod = 0.82 + 0.18 * math.sin(2.0 * math.pi * 0.22 * t)
        val = (
            math.sin(2.0 * math.pi * freqs[0] * t) * 0.45
            + math.sin(2.0 * math.pi * freqs[1] * t) * 0.30
            + math.sin(2.0 * math.pi * freqs[2] * t) * 0.10
        )
        buf[i] = val * 0.032 * env * mod

    for s_time in scene_starts[1:]:
        idx0 = int(s_time * sr)
        ping_len = int(0.32 * sr)
        for j in range(ping_len):
            k = idx0 + j
            if k >= n_samples:
                break
            tj = j / sr
            decay = math.exp(-tj * 11.0)
            attack = min(1.0, tj / 0.008)
            chime = (
                math.sin(2.0 * math.pi * 587.33 * tj) * 0.65
                + math.sin(2.0 * math.pi * 880.0 * tj) * 0.35
            )
            buf[k] += chime * 0.095 * decay * attack

    intro_len = int(0.18 * sr)
    for j in range(intro_len):
        tj = j / sr
        buf[j] += math.sin(2.0 * math.pi * 440.0 * tj) * math.exp(-tj * 18.0) * 0.08

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for sample in buf:
            clamped = max(-0.98, min(0.98, sample))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def build_episode(episode_path: Path, lang: str, work_dir: Path) -> Path:
    channels = json.loads((CONFIG_DIR / "channels.json").read_text(encoding="utf-8"))
    if lang not in channels["channels"]:
        raise RuntimeError(f"Unsupported language code: {lang}")
    ch = channels["channels"][lang]

    episode = json.loads(episode_path.read_text(encoding="utf-8"))
    if lang not in episode["languages"]:
        raise RuntimeError(f"Episode {episode['id']} missing language '{lang}'")
    ep_lang = episode["languages"][lang]

    work_dir.mkdir(parents=True, exist_ok=True)
    tmp_audio_dir = work_dir / "tts"
    tmp_audio_dir.mkdir(parents=True, exist_ok=True)

    rendered_scenes: list[dict[str, Any]] = []
    concat_inputs: list[Path] = []
    scene_starts: list[float] = []
    voices_seen: list[str] = []
    cursor_sec = 0.0

    silence_wav = tmp_audio_dir / "silence.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=mono",
            "-t",
            str(PAUSE_BETWEEN_SCENES_SEC),
            str(silence_wav),
        ],
        check=True,
    )

    locked_voice = ch["tts_voice"]
    fallback_voices = list(ch.get("tts_fallback_voices", []))

    for idx, scene in enumerate(ep_lang["scenes"]):
        mp3_path = tmp_audio_dir / f"scene_{idx:02d}.mp3"
        wav_path = tmp_audio_dir / f"scene_{idx:02d}.wav"
        print(f"SYNTH [{lang}] scene {idx + 1}/{len(ep_lang['scenes'])} ({scene['id']})...", flush=True)
        # Once scene 0 succeeds, prefer that exact voice for every remaining scene so Kuber never changes voice mid-video.
        words, used_voice = asyncio.run(
            synth_scene_with_words(
                text=scene["narration"],
                preferred_voice=locked_voice,
                fallback_voices=fallback_voices if idx == 0 else [],
                rate=ch.get("tts_rate", "+12%"),
                pitch=ch.get("tts_pitch", "+0Hz"),
                out_mp3=mp3_path,
            )
        )
        if idx == 0:
            locked_voice = used_voice
        voices_seen.append(used_voice)

        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(mp3_path), "-ar", "44100", "-ac", "1", str(wav_path)],
            check=True,
        )
        dur = ffprobe_duration(wav_path)
        if not words:
            words = fallback_distribute_words(scene["narration"], dur)

        scene_starts.append(cursor_sec)
        shifted_words = [
            {
                "word": w["word"],
                "startSec": round(cursor_sec + w["startSec"], 3),
                "endSec": round(cursor_sec + w["endSec"], 3),
            }
            for w in words
        ]
        tail = 0.55 if idx == len(ep_lang["scenes"]) - 1 else PAUSE_BETWEEN_SCENES_SEC
        scene_end = cursor_sec + dur + tail
        rendered_scenes.append(
            {
                "id": scene["id"],
                "pose": scene["pose"],
                "kicker": scene["kicker"],
                "headline": scene["headline"],
                "narration": scene["narration"],
                "visual": scene["visual"],
                "startSec": round(cursor_sec, 3),
                "endSec": round(scene_end, 3),
                "words": shifted_words,
            }
        )
        concat_inputs.append(wav_path)
        if idx < len(ep_lang["scenes"]) - 1:
            concat_inputs.append(silence_wav)
        cursor_sec = scene_end

    concat_txt = tmp_audio_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in concat_inputs) + "\n",
        encoding="utf-8",
    )
    voice_raw_wav = tmp_audio_dir / "voice_raw.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-ar",
            "44100",
            "-ac",
            "1",
            "-af",
            "apad=pad_dur=0.55",
            str(voice_raw_wav),
        ],
        check=True,
    )

    total_dur = max(cursor_sec, ffprobe_duration(voice_raw_wav))
    mouth_open = compute_mouth_open_envelope(voice_raw_wav, total_dur, fps=FPS)
    transitions = sum(1 for a, b in zip(mouth_open, mouth_open[1:]) if a != b)
    open_pct = 100.0 * sum(mouth_open) / max(1, len(mouth_open))
    print(f"LIPSYNC_ENVELOPE frames={len(mouth_open)} open_pct={open_pct:.1f}% transitions={transitions}", flush=True)

    bed_wav = tmp_audio_dir / "sfx_bed.wav"
    generate_sfx_bed(total_dur, scene_starts, bed_wav)

    final_mp3 = work_dir / "audio.mp3"
    target_lufs = channels["audio"]["target_lufs"]
    true_peak = channels["audio"]["true_peak_db"]
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(voice_raw_wav),
            "-i",
            str(bed_wav),
            "-filter_complex",
            f"[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=0:weights='1 0.85'[mix];"
            f"[mix]loudnorm=I={target_lufs}:TP={true_peak}:LRA=7[out]",
            "-map",
            "[out]",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            str(final_mp3),
        ],
        check=True,
    )

    ep_public_rel = f"episodes/{episode['id']}-{lang}"
    ep_public_dir = RENDERER_PUBLIC / ep_public_rel
    ep_public_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(final_mp3, ep_public_dir / "audio.mp3")

    char_public_dir = RENDERER_PUBLIC / "character"
    char_public_dir.mkdir(parents=True, exist_ok=True)
    for png in POSE_SRC_DIR.glob("*.png"):
        shutil.copy2(png, char_public_dir / png.name)

    unique_voices = sorted(set(voices_seen))
    manifest = {
        "episodeId": episode["id"],
        "category": episode["category"],
        "language": lang,
        "title": ep_lang["title"],
        "durationSec": round(total_dur, 3),
        "fps": FPS,
        "audioFile": f"{ep_public_rel}/audio.mp3",
        "voiceUsed": locked_voice,
        "voicesUsed": unique_voices,
        "mouthOpen": mouth_open,
        "channel": {
            "code": ch["code"],
            "label": ch["label"],
            "handle": ch["handle"],
            "language_name": ch["language_name"],
            "font_family": ch["font_family"],
            "accent_primary": ch["accent_primary"],
            "accent_secondary": ch["accent_secondary"],
            "bg_glow": ch["bg_glow"],
            "disclaimer": ch["disclaimer"],
            "cta_badge": ch["cta_badge"],
        },
        "scenes": rendered_scenes,
        "sources": episode.get("sources", []),
        "requiresDisclaimer": bool(episode.get("requires_disclaimer", True)),
    }

    manifest_path = work_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"MANIFEST_READY={manifest_path} duration={total_dur:.2f}s voices={unique_voices}", flush=True)
    return manifest_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=Path, required=True)
    ap.add_argument("--lang", choices=["en", "hi", "ta"], required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    build_episode(args.episode, args.lang, args.out_dir)


if __name__ == "__main__":
    main()
