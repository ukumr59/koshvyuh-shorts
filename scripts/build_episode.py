"""Synthesizes expressive human-style male narration per scene for Kuber.

Engine priority:
1. Gemini 2.5 Flash Native Expressive TTS (when GEMINI_API_KEY secret is set —
   free tier 500 RPD, true human acting/prosody in EN, HI, and TA!).
2. Prosody-modulated Edge-TTS fallback (zero API key required):
   - Pose-driven dynamic pitch & pace (hook_point / think / explain / shocked / win)
   - Natural clause splitting with human dramatic micro-pauses after ?, !, ., —, ।
   - Broadcast podcast vocal warmth EQ + gentle compression
   - Strict male-only voice locking across all scenes

Also computes a real 30fps RMS audio-energy lip-sync envelope (`mouthOpen`) and
writes a Remotion-ready EpisodeManifest JSON.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import math
import os
import re
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
RENDERER_PUBLIC = ROOT / "renderer" / "public"
POSE_SRC_DIR = ROOT / "assets" / "character" / "poses"
PAUSE_BETWEEN_SCENES_SEC = 0.20
FPS = 30

# Pose-driven human delivery profiles for expressive narration
POSE_ACTING: dict[str, dict[str, Any]] = {
    "hook_point": {
        "rate_delta": 4,
        "pitch_hz": 6,
        "direction": "Speak like a charismatic young Indian business strategist opening a viral breakdown. Curious, energetic hook, natural emphasis and slight intrigue before the key number.",
    },
    "think": {
        "rate_delta": -5,
        "pitch_hz": -4,
        "direction": "Speak thoughtfully and conversationally, slightly slower as if revealing a hidden backstory to a smart friend. Natural pauses, warm grounded tone.",
    },
    "explain": {
        "rate_delta": 0,
        "pitch_hz": 0,
        "direction": "Speak clearly, warmly, and authoritatively like a top strategy consultant simplifying a complex idea. Vary intonation naturally so it never sounds flat.",
    },
    "shocked": {
        "rate_delta": 2,
        "pitch_hz": 8,
        "direction": "Speak with genuine surprise and amazed energy while landing the big numbers and twist. Expressive vocal lift, crisp pacing, authentic human warmth.",
    },
    "win": {
        "rate_delta": 1,
        "pitch_hz": 4,
        "direction": "Speak with a warm, confident, friendly smile in your voice. Clear inspiring close and natural call to action.",
    },
}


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


def parse_base_rate(rate_str: str) -> int:
    m = re.match(r"([+-]?\d+)", rate_str.strip())
    return int(m.group(1)) if m else 6


def split_into_natural_clauses(text: str) -> list[tuple[str, float]]:
    """Split narration on sentence/clause boundaries without breaking decimal numbers (e.g., 2.3)."""
    text = text.strip()
    parts = re.split(r"((?<!\d)\.(?!\d)|[?!।—]+)", text)
    clauses: list[tuple[str, float]] = []
    i = 0
    while i < len(parts):
        seg = parts[i].strip()
        punct = parts[i + 1].strip() if i + 1 < len(parts) else ""
        i += 2
        if not seg:
            continue
        piece = f"{seg}{punct}" if punct and punct != "—" else seg
        if "?" in punct or "!" in punct:
            pause = 0.28
        elif "—" in punct:
            pause = 0.22
        else:
            pause = 0.16
        clauses.append((piece, pause))
    return clauses or [(text, 0.0)]


GEMINI_TTS_MODELS = [
    "gemini-3.8-flash-tts",
    "gemini-3.1-flash-tts-preview",
    "gemini-2.5-flash-preview-tts",
]


def synth_scene_gemini_tts(
    text: str,
    pose: str,
    lang: str,
    voice_name: str,
    api_key: str,
    out_wav: Path,
) -> tuple[bool, str]:
    """Call Gemini Native Expressive TTS (3.8 Flash -> 3.1 Flash -> 2.5 Flash)."""
    lang_label = {"en": "natural Indian English", "hi": "natural spoken Hindi", "ta": "natural spoken Tamil"}[lang]
    direction = POSE_ACTING.get(pose, POSE_ACTING["explain"])["direction"]
    prompt = (
        f"Acting direction ({lang_label}): {direction} "
        f"Do NOT read the direction aloud. Speak ONLY the narration below naturally like a real human host:\n\n{text}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice_name,
                    }
                }
            },
        },
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    for model in GEMINI_TTS_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
            if resp.status_code >= 400:
                print(f"GEMINI_TTS_FALLBACK model={model} status={resp.status_code} body={resp.text[:220]}", flush=True)
                continue
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
            if not inline or not inline.get("data"):
                print(f"GEMINI_TTS_FALLBACK model={model} missing inlineData", flush=True)
                continue
            audio_bytes = base64.b64decode(inline["data"])
            if len(audio_bytes) < 4000:
                print(f"GEMINI_TTS_FALLBACK model={model} audio too short", flush=True)
                continue

            mime = str(inline.get("mimeType", "")).lower()
            pcm_wav = out_wav.with_suffix(".src.wav")
            if "wav" in mime or audio_bytes[:4] == b"RIFF":
                pcm_wav.write_bytes(audio_bytes)
            else:
                sr_match = re.search(r"rate=(\d+)", mime)
                sr = int(sr_match.group(1)) if sr_match else 24000
                with wave.open(str(pcm_wav), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sr)
                    wf.writeframes(audio_bytes)
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(pcm_wav), "-ar", "44100", "-ac", "1", str(out_wav)],
                check=True,
            )
            pcm_wav.unlink(missing_ok=True)
            print(f"GEMINI_TTS_OK model={model} voice={voice_name} mime={mime} bytes={len(audio_bytes)}", flush=True)
            return True, f"gemini:{voice_name}"
        except Exception as exc:
            print(f"GEMINI_TTS_FALLBACK model={model} err={exc}", flush=True)
    return False, ""


async def synth_clause_edge_tts(
    text: str,
    preferred_voice: str,
    fallback_voices: list[str],
    rate: str,
    pitch: str,
    out_mp3: Path,
) -> tuple[list[dict[str, Any]], str]:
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
                if len(audio_chunks) < 600:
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
    with wave.open(str(voice_wav), "rb") as wf:
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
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

    ref = float(np.percentile(active, 75))
    thresh = max(0.022, ref * 0.42)
    out = (rms_vals >= thresh).astype(np.int32)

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


def make_silence_wav(path: Path, dur_sec: float) -> None:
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
            f"{dur_sec:.3f}",
            str(path),
        ],
        check=True,
    )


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

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_voice = ch.get("gemini_voice", "Orus")
    use_gemini = bool(gemini_key)

    base_rate = parse_base_rate(ch.get("tts_rate", "+8%"))
    locked_edge_voice = ch["tts_voice"]
    fallback_voices = list(ch.get("tts_fallback_voices", []))

    rendered_scenes: list[dict[str, Any]] = []
    concat_inputs: list[Path] = []
    scene_starts: list[float] = []
    voices_seen: list[str] = []
    cursor_sec = 0.0

    scene_silence = tmp_audio_dir / "scene_silence.wav"
    make_silence_wav(scene_silence, PAUSE_BETWEEN_SCENES_SEC)

    for idx, scene in enumerate(ep_lang["scenes"]):
        pose = scene.get("pose", "explain")
        acting = POSE_ACTING.get(pose, POSE_ACTING["explain"])
        scene_wav = tmp_audio_dir / f"scene_{idx:02d}.wav"
        print(f"SYNTH [{lang}] scene {idx + 1}/{len(ep_lang['scenes'])} ({scene['id']}, pose={pose})...", flush=True)

        scene_words: list[dict[str, Any]] = []
        used_voice = ""
        gemini_ok = False

        if use_gemini:
            gemini_ok, used_voice = synth_scene_gemini_tts(
                text=scene["narration"],
                pose=pose,
                lang=lang,
                voice_name=gemini_voice,
                api_key=gemini_key,
                out_wav=scene_wav,
            )
            if not gemini_ok and idx == 0:
                print("GEMINI_TTS_DISABLED_FOR_EPISODE -> falling back to prosody Edge-TTS", flush=True)
                use_gemini = False
            elif not gemini_ok:
                # Never mix Gemini & Edge mid-episode; fail cleanly so retry stays consistent
                raise RuntimeError(f"GEMINI_TTS_FAILED_MID_EPISODE at scene {idx + 1}")

        if gemini_ok:
            dur = ffprobe_duration(scene_wav)
            scene_words = fallback_distribute_words(scene["narration"], dur)
            voices_seen.append(used_voice)
        else:
            # Prosody-modulated Edge-TTS split by natural clauses with human breath pauses
            rate_val = max(-10, min(22, base_rate + acting["rate_delta"]))
            rate_str = f"{rate_val:+d}%"
            pitch_str = f"{acting['pitch_hz']:+d}Hz"
            clauses = split_into_natural_clauses(scene["narration"])
            clause_files: list[Path] = []
            local_cursor = 0.0
            for ci, (clause_text, pause_sec) in enumerate(clauses):
                c_mp3 = tmp_audio_dir / f"scene_{idx:02d}_c{ci:02d}.mp3"
                c_wav = tmp_audio_dir / f"scene_{idx:02d}_c{ci:02d}.wav"
                c_words, used_voice = asyncio.run(
                    synth_clause_edge_tts(
                        text=clause_text,
                        preferred_voice=locked_edge_voice,
                        fallback_voices=fallback_voices if (idx == 0 and ci == 0) else [],
                        rate=rate_str,
                        pitch=pitch_str,
                        out_mp3=c_mp3,
                    )
                )
                if idx == 0 and ci == 0:
                    locked_edge_voice = used_voice
                voices_seen.append(used_voice)

                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", str(c_mp3), "-ar", "44100", "-ac", "1", str(c_wav)],
                    check=True,
                )
                c_dur = ffprobe_duration(c_wav)
                if not c_words:
                    c_words = fallback_distribute_words(clause_text, c_dur)
                for w in c_words:
                    scene_words.append(
                        {
                            "word": w["word"],
                            "startSec": round(local_cursor + w["startSec"], 3),
                            "endSec": round(local_cursor + w["endSec"], 3),
                        }
                    )
                clause_files.append(c_wav)
                local_cursor += c_dur
                if ci < len(clauses) - 1:
                    p_wav = tmp_audio_dir / f"scene_{idx:02d}_p{ci:02d}.wav"
                    make_silence_wav(p_wav, pause_sec)
                    clause_files.append(p_wav)
                    local_cursor += pause_sec

            c_list = tmp_audio_dir / f"scene_{idx:02d}_concat.txt"
            c_list.write_text(
                "\n".join(f"file '{p.resolve().as_posix()}'" for p in clause_files) + "\n",
                encoding="utf-8",
            )
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(c_list), "-ar", "44100", "-ac", "1", str(scene_wav)],
                check=True,
            )
            dur = ffprobe_duration(scene_wav)

        scene_starts.append(cursor_sec)
        shifted_words = [
            {
                "word": w["word"],
                "startSec": round(cursor_sec + w["startSec"], 3),
                "endSec": round(cursor_sec + w["endSec"], 3),
            }
            for w in scene_words
        ]
        tail = 0.55 if idx == len(ep_lang["scenes"]) - 1 else PAUSE_BETWEEN_SCENES_SEC
        scene_end = cursor_sec + dur + tail
        rendered_scenes.append(
            {
                "id": scene["id"],
                "pose": pose,
                "kicker": scene["kicker"],
                "headline": scene["headline"],
                "narration": scene["narration"],
                "visual": scene["visual"],
                "startSec": round(cursor_sec, 3),
                "endSec": round(scene_end, 3),
                "words": shifted_words,
            }
        )
        concat_inputs.append(scene_wav)
        if idx < len(ep_lang["scenes"]) - 1:
            concat_inputs.append(scene_silence)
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

    # Warm podcast vocal EQ + gentle compression + subtle ambient mix + -14 LUFS loudness normalization
    final_mp3 = work_dir / "audio.mp3"
    target_lufs = channels["audio"]["target_lufs"]
    true_peak = channels["audio"]["true_peak_db"]
    vocal_fx = (
        "highpass=f=75,"
        "equalizer=f=160:t=q:w=1.2:g=2.5,"
        "equalizer=f=3200:t=q:w=1.5:g=2.8,"
        "acompressor=threshold=-20dB:ratio=2.8:attack=10:release=120"
    )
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
            f"[0:a]{vocal_fx}[vfx];"
            f"[vfx][1:a]amix=inputs=2:duration=first:dropout_transition=0:weights='1 0.85'[mix];"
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
        "voiceUsed": unique_voices[0] if unique_voices else locked_edge_voice,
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
