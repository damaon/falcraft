"""Narrator lines for story shorts: ElevenLabs via OpenRouter (same model and voice as
`audio::TTS_MODEL` / `TTS_VOICE` in the renderer), saved trimmed as WAV next to the script so
the script can be timed to the real speech. Cached by text: re-running costs nothing.

Emotion tags like `[excited]` / `[whispers]` are spoken as direction, never shown in captions.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

MODEL = "elevenlabs/eleven-v4"
VOICE = "will"
RATE = 48000


def clean(text: str) -> str:
    """Caption text: no emotion tags, single spaces."""
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", text)).strip()


def line(text: str, out_dir: Path, draft: bool = False) -> tuple[Path, float]:
    """WAV of `text` spoken by the narrator (leading/trailing silence trimmed) and its length (s).
    `draft`: macOS `say` instead of the real narrator, free, for timing shots while iterating."""
    engine = "say" if draft else f"{MODEL}\0{VOICE}"
    h = hashlib.sha1(f"{engine}\0{text}".encode()).hexdigest()[:16]
    out_dir.mkdir(parents=True, exist_ok=True)
    wav = out_dir / f"{h}.wav"
    if not wav.exists():
        mp3 = out_dir / f"{h}.mp3"
        if draft:
            aiff = out_dir / f"{h}.aiff"
            subprocess.run(["say", "-r", "185", "-o", str(aiff), clean(text)], check=True)
            mp3 = aiff
        if not mp3.exists():
            key = os.environ.get("OPENROUTER_API_KEY")
            if not key:
                raise SystemExit("set OPENROUTER_API_KEY for the narrator (or use --draft-voice)")
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/audio/speech",
                data=json.dumps({"model": MODEL, "voice": VOICE, "input": text, "response_format": "mp3"}).encode(),
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=120) as r:
                mp3.write_bytes(r.read())
            print(f"  spoke: {clean(text)}")
        trim = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                "silenceremove=start_periods=1:start_threshold=-45dB,areverse")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-af", trim, "-ac", "1", "-ar", str(RATE), str(wav)], check=True)
        mp3.unlink()
    secs = (wav.stat().st_size - 44) / (2 * RATE)
    return wav, secs


def chunks(text: str, t0: float, secs: float, max_words: int = 4) -> list[tuple[float, float, str]]:
    """Split a spoken line into short caption chunks timed by their share of the letters
    (punctuation counts as a little pause), like the word-by-word captions of story shorts."""
    words = clean(text).split()
    groups, cur = [], []
    for w in words:
        cur.append(w)
        # break after punctuation or at the word limit
        if len(cur) >= max_words or re.search(r"[.,!?…:;]$", w):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    # a lone short word sticks to the group before it ("...a whole birthday cake." stays whole)
    weight = lambda g: sum(len(w) + 1 for w in g) + sum(4 for w in g if re.search(r"[.,!?…:;]$", w))
    total = sum(weight(g) for g in groups) or 1
    out, t = [], t0
    for g in groups:
        d = secs * weight(g) / total
        out.append((t, t + d, " ".join(g)))
        t += d
    return out
