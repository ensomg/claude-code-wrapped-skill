"""Synthesises the bundled background track (assets/audio/bed.mp3) with numpy only.

Not needed at runtime: the rendered track ships with the skill. Run this only if you
want to re-compose it:  python scripts/build_music.py   (inside the skill's .venv for mp3 encoding)
"""
import math
import wave
from pathlib import Path

import numpy as np

SR = 44100
BPM = 96
BEAT = 60 / BPM
DUR = 24.2
N = int(SR * DUR)
OUT = Path(__file__).resolve().parent.parent / "assets" / "audio" / "bed.wav"

# Am - F - C - G, two bars each over ~20s
PROG = [("A", 57), ("F", 53), ("C", 48), ("G", 55)]
CHORDS = {
    "A": [57, 60, 64, 69],   # A3 C4 E4 A4
    "F": [53, 57, 60, 65],
    "C": [48, 55, 60, 64],
    "G": [55, 59, 62, 67],
}
mtof = lambda m: 440.0 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(11)


def add(buf, start_s, sig, gain=1.0):
    i = int(start_s * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def lowpass(x, k):
    kern = np.ones(k) / k
    return np.convolve(x, kern, mode="same")


def pad(freq, length):
    t = np.arange(int(length * SR)) / SR
    s = np.zeros_like(t)
    for det in (-0.006, 0.0, 0.006):
        f = freq * (1 + det)
        for h, g in ((1, 1.0), (2, 0.4), (3, 0.18)):
            s += g * np.sin(2 * np.pi * f * h * t + det * 40)
    env = np.minimum(1, t / 0.6) * np.minimum(1, (length - t) / 0.8)
    return s * env


def pluck(freq, length=0.55):
    t = np.arange(int(length * SR)) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(4 * np.pi * freq * t) * np.exp(-t * 9) + 0.2 * np.sin(6 * np.pi * freq * t) * np.exp(-t * 14)
    return s * np.exp(-t * 6.5) * np.minimum(1, t / 0.004)


def kick():
    t = np.arange(int(0.32 * SR)) / SR
    f = 120 * np.exp(-t * 22) + 42
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)


def hat():
    n = rng.normal(0, 1, int(0.07 * SR))
    n = n - lowpass(n, 8)  # crude high-pass
    return n * np.exp(-np.arange(len(n)) / (0.018 * SR))


def riser(length):
    n = rng.normal(0, 1, int(length * SR))
    n = lowpass(n, 40)
    return n * (np.linspace(0, 1, len(n)) ** 2.2)


mix = np.zeros(N)
bar = BEAT * 4
n_bars = int(DUR / bar) + 1
for b in range(n_bars):
    name, root = PROG[(b // 2) % len(PROG)]
    notes = CHORDS[name]
    t0 = b * bar
    # pad
    for m in notes:
        add(mix, t0, pad(mtof(m), bar + 0.4), 0.075)
    # sub bass
    t = np.arange(int(bar * SR)) / SR
    bass = np.sin(2 * np.pi * mtof(root - 12) * t) * np.minimum(1, t / 0.02) * np.minimum(1, (bar - t) / 0.1)
    add(mix, t0, bass, 0.30)
    # 8th-note arpeggio (starts from bar 1 for a gentle intro)
    if b >= 1:
        seq = [0, 2, 1, 3, 2, 3, 1, 2]
        for k, ix in enumerate(seq):
            add(mix, t0 + k * BEAT / 2, pluck(mtof(notes[ix] + 12)), 0.13)
    # drums from bar 2
    if b >= 2:
        for beat in range(4):
            if beat in (0, 2):
                add(mix, t0 + beat * BEAT, kick(), 0.55)
            add(mix, t0 + beat * BEAT + BEAT / 2, hat(), 0.09)

# risers into each scene change (video timeline in render.py)
for s in (3.7, 6.8, 9.3, 11.4, 14.3, 18.0, 21.0):
    rs = riser(0.9)
    add(mix, s - 0.9, rs, 0.10)
    t = np.arange(int(0.5 * SR)) / SR
    add(mix, s, np.sin(2 * np.pi * 52 * t) * np.exp(-t * 7), 0.5)

env = np.minimum(1, np.arange(N) / (SR * 0.8)) * np.minimum(1, (N - np.arange(N)) / (SR * 1.6))
mix *= env
mix = np.tanh(mix * 1.4)
mix = mix / np.abs(mix).max() * 0.92
OUT.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(OUT), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
try:  # encode to the mp3 that ships with the skill (needs the skill venv: imageio-ffmpeg)
    import subprocess
    import imageio_ffmpeg
    mp3 = OUT.with_suffix(".mp3")
    subprocess.check_call([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(OUT),
                           "-c:a", "libmp3lame", "-b:a", "160k", str(mp3)])
    OUT.unlink()
    print("wrote", mp3)
except ImportError:
    print("wrote", OUT, "(install imageio-ffmpeg to encode it to mp3)")
