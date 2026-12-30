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

try:
    import edge_tts
except ImportError:
    edge_tts = None
import numpy as np
import requests

from fetch_broll import fetch_scene_broll

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
RENDERER_PUBLIC = ROOT / "renderer" / "public"
POSE_SRC_DIR = ROOT / "assets" / "character" / "poses"
BACKDROPS_SRC_DIR = ROOT / "assets" / "backdrops"
BRANDING_SRC_DIR = ROOT / "assets" / "branding"
BRAND_LOGOS_SRC_DIR = ROOT / "assets" / "brand_logos"
CHANNEL_LOGO_FILES = {
    "en": "koshvyuh-global-en-logo.png",
    "hi": "koshvyuh-hindi-hi-logo.png",
    "ta": "koshvyuh-tamil-ta-logo.png",
}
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
    style: str = "",
) -> tuple[bool, str]:
    """Call Gemini Native Expressive TTS (3.8 Flash -> 3.1 Flash -> 2.5 Flash).

    IMPORTANT:
    - Send ONLY raw verbatim narration inside `text` — Gemini 3.8 TTS reads inline
      stage directions aloud if placed inside `text`!
    - For Gemini 3.8 / 3.1, pass accent/pace/tone via `parts[].speechMetadata.style`
      (top-level `systemInstruction` returns HTTP 400 on TTS models).
    - If a model rejects `speechMetadata` with HTTP 400, retry that same model cleanly
      without `speechMetadata`.
    """
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    for model in GEMINI_TTS_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        use_meta_options = [True, False] if (style and "2.5" not in model) else [False]
        for use_meta in use_meta_options:
            part: dict[str, Any] = {"text": text.strip()}
            if use_meta:
                part["speechMetadata"] = {"style": style.strip()}
            payload = {
                "contents": [{"role": "user", "parts": [part]}],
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
            for attempt in range(2):
                try:
                    resp = requests.post(url, headers=headers, json=payload, timeout=180)
                    if resp.status_code == 429 and attempt == 0:
                        print(f"GEMINI_TTS_429_RETRY model={model} waiting 15s...", flush=True)
                        import time
                        time.sleep(15)
                        continue
                    if resp.status_code == 400 and use_meta:
                        print(f"GEMINI_TTS_META_UNSUPPORTED model={model} body={resp.text[:200]} -> retrying without speechMetadata", flush=True)
                        break
                    if resp.status_code >= 400:
                        print(f"GEMINI_TTS_FALLBACK model={model} status={resp.status_code} body={resp.text[:220]}", flush=True)
                        use_meta_options = []
                        break
                    data = resp.json()
                    parts = data["candidates"][0]["content"]["parts"]
                    inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
                    if not inline or not inline.get("data"):
                        print(f"GEMINI_TTS_FALLBACK model={model} missing inlineData", flush=True)
                        break
                    audio_bytes = base64.b64decode(inline["data"])
                    if len(audio_bytes) < 4000:
                        print(f"GEMINI_TTS_FALLBACK model={model} audio too short", flush=True)
                        break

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
                    print(
                        f"GEMINI_TTS_OK model={model} voice={voice_name} style_meta={use_meta} mime={mime} bytes={len(audio_bytes)}",
                        flush=True,
                    )
                    return True, f"gemini:{voice_name}"
                except Exception as exc:
                    print(f"GEMINI_TTS_FALLBACK model={model} err={exc}", flush=True)
                    break
            if not use_meta_options:
                break
    return False, ""


async def synth_clause_edge_tts(
    text: str,
    preferred_voice: str,
    fallback_voices: list[str],
    rate: str,
    pitch: str,
    out_mp3: Path,
) -> tuple[list[dict[str, Any]], str]:
    if edge_tts is None:
        raise RuntimeError("edge_tts is not installed")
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
    weights = [_spoken_char_weight(t) for t in tokens]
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
    """Create a 100% original, copyright-free cinematic fintech documentary soundtrack.

    Includes: warm dark pad, 96 BPM muted sub-bass pulse, ticking precision accent,
    sub-bass booms on hook/intro/data reveals, filtered noise whooshes on every cut,
    rising tension swell before the biggest reveal, and crisp UI chimes.
    """
    n_samples = int(total_dur * sr) + sr
    t = np.arange(n_samples, dtype=np.float32) / float(sr)
    buf = np.zeros(n_samples, dtype=np.float32)

    # 1. Master fade in/out envelope
    env = np.clip(t / 0.6, 0.0, 1.0) * np.clip((total_dur - t) / 1.1, 0.0, 1.0)

    # 2. Dark analog-style documentary drone pad (D2 - A2 - F3 subtle tension)
    lfo = 0.80 + 0.20 * np.sin(2.0 * np.pi * 0.14 * t)
    pad = (
        np.sin(2.0 * np.pi * 73.42 * t) * 0.42
        + np.sin(2.0 * np.pi * 110.00 * t) * 0.26
        + np.sin(2.0 * np.pi * 146.83 * t) * 0.14
        + np.sin(2.0 * np.pi * 174.61 * t + 0.3 * np.sin(2.0 * np.pi * 0.22 * t)) * 0.10
    )
    buf += pad * 0.075 * env * lfo

    # 3. 96 BPM muted documentary heartbeat sub-bass pulse (every 0.625s)
    beat_sec = 60.0 / 96.0
    beat_idx = 0
    while beat_idx * beat_sec < total_dur:
        b0 = int(beat_idx * beat_sec * sr)
        blen = min(int(0.24 * sr), n_samples - b0)
        if blen > 0:
            tb = np.arange(blen, dtype=np.float32) / float(sr)
            pitch_env = 46.0 + 42.0 * np.exp(-tb * 28.0)
            phase = 2.0 * np.pi * np.cumsum(pitch_env) / float(sr)
            amp = np.exp(-tb * 14.0) * np.clip(tb / 0.006, 0.0, 1.0)
            accent = 1.0 if beat_idx % 2 == 0 else 0.62
            buf[b0 : b0 + blen] += np.sin(phase) * 0.115 * amp * accent
        # Subtle crisp clock-tick on off-beats (Vox / Think School momentum)
        t0 = b0 + int(beat_sec * 0.5 * sr)
        tlen = min(int(0.032 * sr), n_samples - t0)
        if tlen > 0 and beat_idx >= 1:
            tt = np.arange(tlen, dtype=np.float32) / float(sr)
            tick = np.sin(2.0 * np.pi * 2400.0 * tt) * np.exp(-tt * 150.0)
            buf[t0 : t0 + tlen] += tick * 0.022
        beat_idx += 1

    # 4. Deterministic white noise generator for smooth whoosh transitions
    rng = np.random.default_rng(42)

    def add_boom(at_sec: float, gain: float = 0.34) -> None:
        idx0 = max(0, int(at_sec * sr))
        blen = min(int(0.95 * sr), n_samples - idx0)
        if blen <= 0:
            return
        tb = np.arange(blen, dtype=np.float32) / float(sr)
        freq = 36.0 + 95.0 * np.exp(-tb * 9.5)
        phase = 2.0 * np.pi * np.cumsum(freq) / float(sr)
        boom = np.sin(phase) * np.exp(-tb * 3.8) * np.clip(tb / 0.008, 0.0, 1.0)
        buf[idx0 : idx0 + blen] += boom * gain

    def add_whoosh(at_sec: float, gain: float = 0.16) -> None:
        idx0 = max(0, int((at_sec - 0.18) * sr))
        wlen = min(int(0.46 * sr), n_samples - idx0)
        if wlen <= 0:
            return
        tw = np.arange(wlen, dtype=np.float32) / float(sr)
        noise = rng.standard_normal(wlen).astype(np.float32)
        # Moving-average smoothing with bell envelope for warm cinematic air sweep
        kernel = np.ones(18, dtype=np.float32) / 18.0
        soft = np.convolve(noise, kernel, mode="same")
        w_env = np.sin(np.pi * np.clip(tw / 0.46, 0.0, 1.0)) ** 2
        buf[idx0 : idx0 + wlen] += soft * w_env * gain

    def add_riser(end_sec: float, dur_sec: float = 1.4, gain: float = 0.14) -> None:
        idx0 = max(0, int((end_sec - dur_sec) * sr))
        rlen = min(int(dur_sec * sr), n_samples - idx0)
        if rlen <= 0:
            return
        tr = np.arange(rlen, dtype=np.float32) / float(sr)
        u = tr / max(0.01, dur_sec)
        freq = 160.0 + 520.0 * (u ** 2)
        phase = 2.0 * np.pi * np.cumsum(freq) / float(sr)
        buf[idx0 : idx0 + rlen] += np.sin(phase) * (u ** 2.2) * gain * 0.55
        noise = np.convolve(rng.standard_normal(rlen).astype(np.float32), np.ones(12) / 12.0, mode="same")
        buf[idx0 : idx0 + rlen] += noise * (u ** 2.6) * gain * 0.45

    def add_chime(at_sec: float, gain: float = 0.085) -> None:
        idx0 = max(0, int(at_sec * sr))
        clen = min(int(0.42 * sr), n_samples - idx0)
        if clen <= 0:
            return
        tc = np.arange(clen, dtype=np.float32) / float(sr)
        chime = (
            np.sin(2.0 * np.pi * 587.33 * tc) * 0.62
            + np.sin(2.0 * np.pi * 880.0 * tc) * 0.38
        ) * np.exp(-tc * 9.5) * np.clip(tc / 0.006, 0.0, 1.0)
        buf[idx0 : idx0 + clen] += chime * gain

    # Hook impact boom
    add_boom(0.02, gain=0.36)
    add_chime(0.05, gain=0.065)

    # Transitions & tension architecture across scenes
    for s_idx, s_time in enumerate(scene_starts[1:], start=1):
        add_whoosh(s_time, gain=0.18)
        if s_idx == 1:
            # Intro logo reveal warmth
            add_boom(s_time, gain=0.20)
            add_chime(s_time + 0.04, gain=0.09)
        elif s_idx == len(scene_starts) - 3:
            # Data/twist reveal: dramatic riser + heavy bass impact!
            add_riser(s_time, dur_sec=1.35, gain=0.15)
            add_boom(s_time, gain=0.34)
        else:
            add_chime(s_time + 0.03, gain=0.07)

    # Soft final resolve chord
    if len(scene_starts) >= 1:
        end_t = scene_starts[-1]
        add_chime(end_t + 0.05, gain=0.09)

    buf = np.clip(buf * 0.85, -0.96, 0.96)
    pcm16 = (buf * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())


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


def _load_rms_frames(wav_path: Path, frame_ms: int = 20) -> tuple[np.ndarray, float, float]:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    total_dur = len(samples) / float(sr)
    hop = max(1, int(sr * frame_ms / 1000.0))
    n_frames = max(1, len(samples) // hop)
    trimmed = samples[: n_frames * hop].reshape(n_frames, hop)
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1))
    return rms, frame_ms / 1000.0, total_dur


def _spoken_char_weight(token: str) -> float:
    """Estimate realistic spoken duration weight when falling back without acoustic timestamps."""
    raw = token.strip()
    if not raw:
        return 1.0
    digits = sum(1 for c in raw if c.isdigit())
    letters = sum(1 for c in raw if c.isalpha())
    # Digits take much longer to pronounce than their glyph count (e.g. '1999' -> 'nineteen ninety-nine')
    extra = 0.0
    if "%" in raw:
        extra += 7.0
    if "$" in raw or "£" in raw or "₹" in raw:
        extra += 6.0
    return max(1.5, letters * 1.0 + digits * 4.5 + extra)


def _norm_align_tok(token: str) -> str:
    """Normalize a word for SequenceMatcher alignment across EN/HI/TA without stripping Indic combining marks."""
    t = token.strip().lower()
    t = re.sub(r"[\"'“”‘’.,!?;:()\[\]{}—–\-।/\\]+", "", t)
    return t


def _snap_boundary_to_silence(
    rms: np.ndarray,
    dt: float,
    prev_end: float,
    next_start: float,
) -> float:
    """Snap a scene cut to the quietest 40ms frame between prev scene's last word and next scene's first word."""
    lo_t = max(0.0, min(prev_end, next_start - 0.08))
    hi_t = max(lo_t + 0.02, max(next_start, prev_end + 0.02))
    # Search window centered strictly inside the inter-scene pause (with small slack if Whisper overlapped slightly)
    if next_start - prev_end >= 0.08:
        lo_t = prev_end
        hi_t = next_start
    else:
        lo_t = max(0.0, next_start - 0.45)
        hi_t = max(lo_t + 0.04, next_start + 0.05)
    a = max(0, int(lo_t / dt))
    b = min(len(rms) - 1, max(a, int(hi_t / dt)))
    if b <= a:
        return round(0.5 * (prev_end + next_start), 3)
    best_i = a + int(np.argmin(rms[a : b + 1]))
    return round(best_i * dt, 3)


def align_script_with_whisper(
    full_wav: Path,
    scene_texts: list[str],
    lang: str,
) -> tuple[list[float], list[list[dict[str, Any]]]] | None:
    """Force-align canonical script tokens onto real acoustic word timestamps via faster-whisper (CPU INT8, $0).

    Returns (scene_bounds, per_scene_words) or None if faster-whisper is unavailable or match ratio is too low.
    """
    try:
        from faster_whisper import WhisperModel
    except Exception as exc:
        print(f"WHISPER_ALIGN_SKIP unavailable err={exc}", flush=True)
        return None

    import difflib

    model_size = "base" if lang == "en" else "small"
    print(f"WHISPER_ALIGN_START lang={lang} model={model_size}", flush=True)
    try:
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segments, _ = model.transcribe(
            str(full_wav),
            language=lang,
            word_timestamps=True,
            vad_filter=False,
            beam_size=1,
            condition_on_previous_text=True,
        )
        hyp_words: list[dict[str, Any]] = []
        for seg in segments:
            for w in getattr(seg, "words", None) or []:
                wn = _norm_align_tok(w.word)
                if not wn:
                    continue
                hyp_words.append(
                    {
                        "raw": w.word.strip(),
                        "norm": wn,
                        "start": float(w.start),
                        "end": max(float(w.start) + 0.04, float(w.end)),
                    }
                )
    except Exception as exc:
        print(f"WHISPER_ALIGN_FAIL err={exc}", flush=True)
        return None

    if len(hyp_words) < 10:
        print(f"WHISPER_ALIGN_SKIP too few hypothesis words ({len(hyp_words)})", flush=True)
        return None

    rms, dt, total_dur = _load_rms_frames(full_wav, frame_ms=20)

    # Flatten canonical script words across all scenes
    canon: list[tuple[int, int, str, str]] = []  # (scene_idx, word_idx, raw, norm)
    scene_word_counts: list[int] = []
    for si, txt in enumerate(scene_texts):
        toks = [t for t in txt.split() if t.strip()]
        scene_word_counts.append(len(toks))
        for wi, tok in enumerate(toks):
            canon.append((si, wi, tok, _norm_align_tok(tok)))

    if not canon:
        return None

    ref_norms = [c[3] for c in canon]
    hyp_norms = [h["norm"] for h in hyp_words]

    sm = difflib.SequenceMatcher(None, ref_norms, hyp_norms, autojunk=False)
    anchors: list[tuple[float, float] | None] = [None] * len(canon)
    matched = 0
    for block in sm.get_matching_blocks():
        for k in range(block.size):
            ri = block.a + k
            hi = block.b + k
            anchors[ri] = (hyp_words[hi]["start"], hyp_words[hi]["end"])
            matched += 1

    match_ratio = matched / max(1, len(canon))
    print(f"WHISPER_ALIGN_MATCH lang={lang} matched={matched}/{len(canon)} ({match_ratio*100:.1f}%) hyp={len(hyp_words)}", flush=True)
    if match_ratio < 0.30:
        print("WHISPER_ALIGN_SKIP match ratio too low -> falling back to DP silence alignment", flush=True)
        return None

    # Interpolate unmatched tokens strictly between neighboring acoustic anchors
    timed: list[tuple[float, float]] = [(0.0, 0.0)] * len(canon)
    idx = 0
    n_c = len(canon)
    while idx < n_c:
        if anchors[idx] is not None:
            timed[idx] = anchors[idx]  # type: ignore[assignment]
            idx += 1
            continue
        run_start = idx
        while idx < n_c and anchors[idx] is None:
            idx += 1
        run_end = idx  # exclusive
        left_t = anchors[run_start - 1][1] if run_start > 0 and anchors[run_start - 1] is not None else max(0.0, hyp_words[0]["start"] - 0.15)
        right_t = anchors[run_end][0] if run_end < n_c and anchors[run_end] is not None else total_dur
        if right_t <= left_t:
            right_t = left_t + 0.10 * (run_end - run_start)
        weights = [_spoken_char_weight(canon[r][2]) for r in range(run_start, run_end)]
        tw = sum(weights)
        cur = left_t
        for r, wgt in zip(range(run_start, run_end), weights):
            span = (right_t - left_t) * (wgt / tw)
            timed[r] = (cur, cur + max(0.05, span))
            cur += span

    # Compute exact scene boundaries directly from scene start/end acoustic word timestamps
    scene_ranges: list[tuple[int, int]] = []
    pos = 0
    for cnt in scene_word_counts:
        scene_ranges.append((pos, pos + cnt))
        pos += cnt

    bounds: list[float] = [0.0]
    for si in range(1, len(scene_texts)):
        p_a, p_b = scene_ranges[si - 1]
        c_a, _ = scene_ranges[si]
        prev_end = timed[p_b - 1][1] if p_b > p_a else bounds[-1]
        next_start = timed[c_a][0] if c_a < n_c else total_dur
        b_sec = _snap_boundary_to_silence(rms, dt, prev_end, next_start)
        b_sec = max(bounds[-1] + 0.5, min(total_dur - 0.5, b_sec))
        bounds.append(round(b_sec, 3))
    bounds.append(round(total_dur, 3))

    per_scene_words: list[list[dict[str, Any]]] = []
    for si, (a_i, b_i) in enumerate(scene_ranges):
        s_lo = bounds[si]
        s_hi = bounds[si + 1]
        words_out: list[dict[str, Any]] = []
        last_end = s_lo
        for ci in range(a_i, b_i):
            ws, we = timed[ci]
            ws = max(last_end, min(s_hi - 0.04, ws))
            we = max(ws + 0.05, min(s_hi, we))
            words_out.append(
                {
                    "word": canon[ci][2],
                    "startSec": round(ws, 3),
                    "endSec": round(we, 3),
                }
            )
            last_end = ws + 0.02
        per_scene_words.append(words_out)

    # Diagnostic summary so we can verify every cut aligns to the exact opening words!
    preview = [
        f"s{si}@{bounds[si]:.2f}s:'{' '.join(w['word'] for w in per_scene_words[si][:3])}'"
        for si in range(len(scene_texts))
    ]
    print(f"WHISPER_ALIGN_OK boundaries={bounds}", flush=True)
    print("WHISPER_SCENE_HEADS " + " | ".join(preview), flush=True)
    return bounds, per_scene_words


def split_full_wav_by_dp(full_wav: Path, scene_texts: list[str]) -> list[float]:
    """Align N scene boundaries to real silence gaps using dynamic programming."""
    n = len(scene_texts)
    rms, dt, total_dur = _load_rms_frames(full_wav, frame_ms=20)
    if n <= 1:
        return [0.0, total_dur]

    char_lens = [
        max(1.0, sum(_spoken_char_weight(tok) for tok in t.split()))
        for t in scene_texts
    ]
    total_chars = float(sum(char_lens))
    expected_ratios: list[float] = []
    acc = 0.0
    for cl in char_lens[:-1]:
        acc += cl
        expected_ratios.append(acc / total_chars)

    active = rms[rms > 0.012]
    thresh = max(0.010, float(np.percentile(active, 70)) * 0.14) if active.size else 0.012
    is_sil = rms < thresh

    gaps: list[tuple[float, float]] = []  # (midpoint_sec, dur_sec)
    i = 0
    while i < len(is_sil):
        if not is_sil[i]:
            i += 1
            continue
        j = i
        while j < len(is_sil) and is_sil[j]:
            j += 1
        dur = (j - i) * dt
        mid = ((i + j) * 0.5) * dt
        if dur >= 0.22 and 0.8 < mid < total_dur - 0.8:
            gaps.append((mid, dur))
        i = j

    k = n - 1
    if len(gaps) < k:
        # Rare fallback if audio has almost no pauses
        return [0.0] + [round(r * total_dur, 3) for r in expected_ratios] + [round(total_dur, 3)]

    m = len(gaps)
    inf = 1e18
    dp = [[inf] * m for _ in range(k)]
    parent = [[-1] * m for _ in range(k)]

    def gap_cost(bi: int, gi: int) -> float:
        mid, dur = gaps[gi]
        ratio = mid / max(0.1, total_dur)
        dist = abs(ratio - expected_ratios[bi])
        # Strongly reward genuine paragraph breaks (~0.8s-1.2s) near expected character proportion
        return (dist * 75.0) ** 2 - min(1.3, dur) * 28.0

    for gi in range(m - (k - 1)):
        dp[0][gi] = gap_cost(0, gi)

    for bi in range(1, k):
        for gi in range(bi, m - (k - 1 - bi)):
            best_val = inf
            best_p = -1
            for pj in range(bi - 1, gi):
                if dp[bi - 1][pj] < best_val:
                    best_val = dp[bi - 1][pj]
                    best_p = pj
            if best_p != -1:
                dp[bi][gi] = best_val + gap_cost(bi, gi)
                parent[bi][gi] = best_p

    last_gi = min(range(k - 1, m), key=lambda g: dp[k - 1][g])
    picked: list[int] = [0] * k
    cur = last_gi
    for bi in range(k - 1, -1, -1):
        picked[bi] = cur
        cur = parent[bi][cur]

    bounds = [0.0] + [round(gaps[g][0], 3) for g in picked] + [round(total_dur, 3)]
    return bounds


def distribute_words_on_speech(
    text: str,
    full_wav: Path,
    start_sec: float,
    end_sec: float,
) -> list[dict[str, Any]]:
    """Distribute word timestamps proportionally over actual voiced frames inside [start_sec, end_sec]."""
    tokens = [t for t in text.split() if t.strip()]
    if not tokens:
        return []
    rms, dt, _ = _load_rms_frames(full_wav, frame_ms=20)
    a = max(0, int(start_sec / dt))
    b = min(len(rms), max(a + 1, int(end_sec / dt)))
    seg = rms[a:b]
    active = seg[seg > 0.012]
    thresh = max(0.010, float(np.percentile(active, 65)) * 0.16) if active.size else 0.012
    voiced_idx = np.where(seg >= thresh)[0]
    if voiced_idx.size < len(tokens):
        base = fallback_distribute_words(text, max(0.4, end_sec - start_sec))
        return [
            {"word": w["word"], "startSec": round(start_sec + w["startSec"], 3), "endSec": round(start_sec + w["endSec"], 3)}
            for w in base
        ]

    weights = [_spoken_char_weight(t) for t in tokens]
    total_w = float(sum(weights))
    cum = 0.0
    out: list[dict[str, Any]] = []
    nv = len(voiced_idx)
    for tok, w in zip(tokens, weights):
        f0 = int((cum / total_w) * nv)
        cum += w
        f1 = min(nv - 1, max(f0, int((cum / total_w) * nv) - 1))
        ws = start_sec + voiced_idx[f0] * dt
        we = start_sec + (voiced_idx[f1] + 1) * dt
        out.append({"word": tok, "startSec": round(ws, 3), "endSec": round(max(ws + 0.08, we), 3)})
    return out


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
    gemini_style = str(ch.get("gemini_style", "")).strip()
    use_gemini = bool(gemini_key)

    base_rate = parse_base_rate(ch.get("tts_rate", "+8%"))
    locked_edge_voice = ch["tts_voice"]
    fallback_voices = list(ch.get("tts_fallback_voices", []))

    rendered_scenes: list[dict[str, Any]] = []
    concat_inputs: list[Path] = []
    scene_starts: list[float] = []
    voices_seen: list[str] = []
    voice_raw_wav = tmp_audio_dir / "voice_raw.wav"
    cursor_sec = 0.0
    single_shot_ok = False

    # 1. PREFERRED: Single-call whole-episode Gemini TTS so narrator timbre is 100% IDENTICAL start-to-end!
    if use_gemini:
        full_text = "\n\n".join(s["narration"].strip() for s in ep_lang["scenes"])
        full_wav = tmp_audio_dir / "gemini_full_episode.wav"
        print(f"SYNTH [{lang}] SINGLE-CALL whole episode ({len(ep_lang['scenes'])} scenes, {len(full_text)} chars)...", flush=True)
        single_shot_ok, used_voice = synth_scene_gemini_tts(
            text=full_text,
            pose="explain",
            lang=lang,
            voice_name=gemini_voice,
            api_key=gemini_key,
            out_wav=full_wav,
            style=gemini_style,
        )
        if single_shot_ok:
            # Gentle pitch-preserving tempo guard ONLY when channel sets max_speech_wpm/max_speech_cps
            # and TTS still came back noticeably faster than the calm broadcast target.
            raw_dur = ffprobe_duration(full_wav)
            total_words = len(full_text.split())
            total_chars = len(re.sub(r"\s+", " ", full_text).strip())
            wpm = (total_words / max(1.0, raw_dur)) * 60.0
            cps = total_chars / max(1.0, raw_dur)
            tempo = 1.0
            if ch.get("max_speech_wpm") and wpm > float(ch["max_speech_wpm"]):
                target_wpm = float(ch.get("target_speech_wpm", ch["max_speech_wpm"]))
                tempo = max(0.84, min(1.0, target_wpm / wpm))
            elif ch.get("max_speech_cps") and cps > float(ch["max_speech_cps"]):
                target_cps = float(ch.get("target_speech_cps", ch["max_speech_cps"]))
                tempo = max(0.84, min(1.0, target_cps / cps))
            if tempo < 0.98:
                slowed_wav = tmp_audio_dir / "gemini_full_episode_paced.wav"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", str(full_wav), "-af", f"atempo={tempo:.3f}", "-ar", "44100", "-ac", "1", str(slowed_wav)],
                    check=True,
                )
                slowed_wav.replace(full_wav)
                new_dur = ffprobe_duration(full_wav)
                print(
                    f"PACE_GUARD [{lang}] applied atempo={tempo:.3f} (raw={raw_dur:.2f}s wpm={wpm:.1f} cps={cps:.2f} -> paced={new_dur:.2f}s)",
                    flush=True,
                )
            else:
                print(f"PACE_CHECK [{lang}] native pace OK (dur={raw_dur:.2f}s wpm={wpm:.1f} cps={cps:.2f})", flush=True)

            voices_seen.append(used_voice)
            scene_texts = [s["narration"] for s in ep_lang["scenes"]]
            aligned = align_script_with_whisper(full_wav, scene_texts, lang)
            if aligned is not None:
                bounds, aligned_words_per_scene = aligned
            else:
                bounds = split_full_wav_by_dp(full_wav, scene_texts)
                aligned_words_per_scene = [
                    distribute_words_on_speech(s["narration"], full_wav, bounds[i], bounds[i + 1])
                    for i, s in enumerate(ep_lang["scenes"])
                ]
                print(f"DP_SCENE_BOUNDARIES [{lang}]={bounds}", flush=True)
            for idx, scene in enumerate(ep_lang["scenes"]):
                s0 = bounds[idx]
                s1 = bounds[idx + 1]
                scene_starts.append(s0)
                words = aligned_words_per_scene[idx]
                rendered_scenes.append(
                    {
                        "id": scene["id"],
                        "pose": scene.get("pose", "explain"),
                        "kicker": scene["kicker"],
                        "headline": scene["headline"],
                        "narration": scene["narration"],
                        "visual": scene["visual"],
                        "backdrop": scene.get("backdrop"),
                        "backdropVideo": fetch_scene_broll(scene, episode["id"], RENDERER_PUBLIC / "broll"),
                        "logos": scene.get("logos", []),
                        "logoJoiner": scene.get("logoJoiner"),
                        "sourceNote": scene.get("sourceNote"),
                        "mood": scene.get("mood"),
                        "layout": scene.get("layout"),
                        "startSec": round(s0, 3),
                        "endSec": round(s1 + (0.55 if idx == len(ep_lang["scenes"]) - 1 else 0.0), 3),
                        "words": words,
                    }
                )
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(full_wav), "-ar", "44100", "-ac", "1", "-af", "apad=pad_dur=0.55", str(voice_raw_wav)],
                check=True,
            )
            cursor_sec = bounds[-1] + 0.55
        else:
            print("GEMINI_SINGLE_CALL_FAILED -> falling back to single-voice Edge-TTS", flush=True)

    # 2. FALLBACK: Single-voice locked Edge-TTS per scene
    if not single_shot_ok:
        scene_silence = tmp_audio_dir / "scene_silence.wav"
        make_silence_wav(scene_silence, PAUSE_BETWEEN_SCENES_SEC)
        for idx, scene in enumerate(ep_lang["scenes"]):
            pose = scene.get("pose", "explain")
            acting = POSE_ACTING.get(pose, POSE_ACTING["explain"])
            scene_wav = tmp_audio_dir / f"scene_{idx:02d}.wav"
            print(f"SYNTH_EDGE [{lang}] scene {idx + 1}/{len(ep_lang['scenes'])} ({scene['id']}, pose={pose})...", flush=True)
            scene_words: list[dict[str, Any]] = []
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
                    "backdrop": scene.get("backdrop"),
                    "backdropVideo": fetch_scene_broll(scene, episode["id"], RENDERER_PUBLIC / "broll"),
                    "logos": scene.get("logos", []),
                    "logoJoiner": scene.get("logoJoiner"),
                    "sourceNote": scene.get("sourceNote"),
                    "mood": scene.get("mood"),
                    "layout": scene.get("layout"),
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
            f"[0:a]{vocal_fx},asplit=2[vfx][vsc];"
            f"[1:a][vsc]sidechaincompress=threshold=0.025:ratio=5:attack=18:release=260:makeup=1[bed];"
            f"[vfx][bed]amix=inputs=2:duration=first:dropout_transition=0:weights='1 0.62'[mix];"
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

    if BACKDROPS_SRC_DIR.exists():
        bd_public_dir = RENDERER_PUBLIC / "backdrops"
        bd_public_dir.mkdir(parents=True, exist_ok=True)
        for img in BACKDROPS_SRC_DIR.glob("*.jpg"):
            shutil.copy2(img, bd_public_dir / img.name)

    logo_rel = ""
    logo_name = CHANNEL_LOGO_FILES.get(lang, "")
    if logo_name and (BRANDING_SRC_DIR / logo_name).exists():
        brand_public_dir = RENDERER_PUBLIC / "branding"
        brand_public_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(BRANDING_SRC_DIR / logo_name, brand_public_dir / "channel_logo.png")
        logo_rel = "branding/channel_logo.png"

    if BRAND_LOGOS_SRC_DIR.exists():
        comp_public_dir = RENDERER_PUBLIC / "brand_logos"
        comp_public_dir.mkdir(parents=True, exist_ok=True)
        for svg in BRAND_LOGOS_SRC_DIR.glob("*.svg"):
            shutil.copy2(svg, comp_public_dir / svg.name)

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
            "brand_display": ch.get("brand_display", "KoshVyuh"),
            "category_label": ch.get("category_label", episode["category"].upper()),
            "logoFile": logo_rel,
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
