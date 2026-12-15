"""Lyrics voice: one clip per line so caption timing is exact.

Primary: edge-tts (free Microsoft neural voices, no key).
Fallback: espeak-ng (offline, robotic but always works).
"""
import asyncio
import shutil
import subprocess
import wave

import numpy as np

SR = 44100
VOICES = ["en-US-AnaNeural", "en-GB-MaisieNeural", "en-US-JennyNeural", "en-IN-NeerjaNeural", "en-US-AriaNeural"]


def _to_wav(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(SR), dst], check=True)


def read_wav(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a


async def _edge(text, voice, out, rate, pitch):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(out)


def say(text, out_wav, voice, tmp, rate="-12%", pitch="+8Hz"):
    """Write one line to out_wav. Returns the engine used."""
    mp3 = f"{tmp}/line.mp3"
    try:
        asyncio.run(asyncio.wait_for(_edge(text, voice, mp3, rate, pitch), 60))
        _to_wav(mp3, out_wav)
        return "edge-tts"
    except Exception as e:  # network or service change
        if not shutil.which("espeak-ng"):
            raise RuntimeError(f"edge-tts failed ({e}) and espeak-ng is not installed") from e
        subprocess.run(["espeak-ng", "-v", "en-us+f3", "-s", "135", "-p", "65", "-w", f"{tmp}/e.wav", text], check=True)
        _to_wav(f"{tmp}/e.wav", out_wav)
        return "espeak-ng"


def build_vocal(lines, voice, tmp, gap=0.45, lead=1.2, tail=1.5):
    """Speak every line; return (audio array, [(start, end), ...], engine)."""
    parts, times, t, engine = [np.zeros(int(lead * SR), np.float32)], [], lead, None
    cache = {}
    for i, line in enumerate(lines):
        if line not in cache:  # repeated rounds reuse the same recording
            p = f"{tmp}/l{len(cache)}.wav"
            engine = say(line, p, voice, tmp)
            cache[line] = _trim(read_wav(p))
        a = cache[line]
        times.append((t, t + len(a) / SR))
        parts += [a, np.zeros(int(gap * SR), np.float32)]
        t += len(a) / SR + gap
    parts.append(np.zeros(int(tail * SR), np.float32))
    return np.concatenate(parts), times, engine


def _trim(a, thr=0.01):
    idx = np.where(np.abs(a) > thr)[0]
    return a[max(idx[0] - 800, 0): idx[-1] + 1600] if len(idx) else a
