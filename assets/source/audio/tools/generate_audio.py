#!/usr/bin/env python3
"""Deterministic generator for the original Redoubt sound bank (Keel Wave 2).

Python 3 standard library only. Every sound is procedurally synthesised from
scratch for Keel (CC0-1.0); this script is MIT OR Apache-2.0. The output WAV
files are canonical 44-byte-header mono 16-bit PCM at 22050 Hz as required by
docs/FORMATS.md section 6.1.

Usage:
    python3 -B assets/source/audio/tools/generate_audio.py --write
    python3 -B assets/source/audio/tools/generate_audio.py --check
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
from pathlib import Path

RATE = 22050
BITS = 16
CHANNELS = 1
ROOT = Path(__file__).resolve().parent.parent
GENERATOR_REL = "assets/source/audio/tools/generate_audio.py"
LICENSE_AUDIO = "CC0-1.0"
LICENSE_TOOL = "MIT OR Apache-2.0"

TWO_PI = 2.0 * math.pi


# ---------------------------------------------------------------------------
# DSP primitives (pure Python, deterministic)
# ---------------------------------------------------------------------------

class Noise:
    """Deterministic 32-bit LCG noise source (no host randomness)."""

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFF

    def next(self) -> float:
        self.state = (1664525 * self.state + 1013904223) & 0xFFFFFFFF
        return (self.state / 2147483648.0) - 1.0


def _envelope(i: int, n: int, attack: float, release: float) -> float:
    t = i / RATE
    dur = n / RATE
    if attack > 0.0 and t < attack:
        return t / attack
    if release > 0.0 and t > dur - release:
        v = (dur - t) / release
        return v if v > 0.0 else 0.0
    return 1.0


def add_tone(
    out: list[float],
    start: float,
    dur: float,
    f0: float,
    f1: float,
    amp: float,
    wave: str = "sine",
    attack: float = 0.004,
    release: float = 0.03,
    curve: float = 1.0,
    vibrato_hz: float = 0.0,
    vibrato_depth: float = 0.0,
    decay: float = 0.0,
) -> None:
    i0 = int(round(start * RATE))
    n = int(round(dur * RATE))
    if n <= 0:
        return
    phase = 0.0
    for i in range(n):
        idx = i0 + i
        if idx < 0 or idx >= len(out):
            continue
        u = i / (n - 1) if n > 1 else 0.0
        f = f0 + (f1 - f0) * (u ** curve) if curve != 1.0 else f0 + (f1 - f0) * u
        if vibrato_hz > 0.0 and vibrato_depth > 0.0:
            f *= 1.0 + vibrato_depth * math.sin(TWO_PI * vibrato_hz * i / RATE)
        phase = (phase + f / RATE) % 1.0
        if wave == "sine":
            s = math.sin(TWO_PI * phase)
        elif wave == "square":
            s = 1.0 if phase < 0.5 else -1.0
        elif wave == "saw":
            s = 2.0 * phase - 1.0
        elif wave == "tri":
            s = 1.0 - 4.0 * abs(phase - 0.5)
        else:
            s = math.sin(TWO_PI * phase)
        env = _envelope(i, n, attack, release)
        if decay > 0.0:
            env *= math.exp(-decay * i / RATE)
        out[idx] += s * amp * env


def add_noise(
    out: list[float],
    start: float,
    dur: float,
    amp: float,
    seed: int,
    attack: float = 0.002,
    release: float = 0.03,
    decay: float = 0.0,
    lowpass: float = 0.0,
    highpass: float = 0.0,
) -> None:
    i0 = int(round(start * RATE))
    n = int(round(dur * RATE))
    if n <= 0:
        return
    rng = Noise(seed)
    lp = 0.0
    hp_prev_in = 0.0
    hp_prev_out = 0.0
    for i in range(n):
        idx = i0 + i
        raw = rng.next()
        if idx < 0 or idx >= len(out):
            continue
        s = raw
        if lowpass > 0.0:
            lp += lowpass * (s - lp)
            s = lp
        if highpass > 0.0:
            hp = highpass * (hp_prev_out + s - hp_prev_in)
            hp_prev_in = s
            hp_prev_out = hp
            s = hp
        env = _envelope(i, n, attack, release)
        if decay > 0.0:
            env *= math.exp(-decay * i / RATE)
        out[idx] += s * amp * env


def add_click(out: list[float], t: float, amp: float, freq: float, seed: int) -> None:
    add_noise(out, t, 0.012, amp, seed, attack=0.0005, release=0.008, highpass=0.55)
    add_tone(out, t, 0.018, freq, freq * 0.7, amp * 0.55, wave="square",
             attack=0.0005, release=0.012)


def add_pluck(out: list[float], t: float, freq: float, amp: float,
              dur: float = 0.22, wave: str = "tri") -> None:
    add_tone(out, t, dur, freq, freq, amp, wave=wave, attack=0.004, release=0.06,
             decay=7.0)
    add_tone(out, t, dur * 0.7, freq * 2.0, freq * 2.0, amp * 0.25, wave="sine",
             attack=0.003, release=0.05, decay=10.0)


def finish(samples: list[float], gain: float = 1.0) -> list[int]:
    out: list[int] = []
    for x in samples:
        y = x * gain
        y = y / (1.0 + abs(y) * 0.35)
        if y > 1.0:
            y = 1.0
        elif y < -1.0:
            y = -1.0
        out.append(int(round(y * 32767.0)))
    return out


def blank(dur: float) -> list[float]:
    return [0.0] * int(round(dur * RATE))


# ---------------------------------------------------------------------------
# Individual sound designs
# ---------------------------------------------------------------------------

def snd_shot_tidecaster() -> list[float]:
    out = blank(0.24)
    add_noise(out, 0.0, 0.09, 0.85, 101, attack=0.0005, release=0.05, decay=38.0,
              highpass=0.35)
    add_tone(out, 0.0, 0.16, 640.0, 135.0, 0.75, wave="saw", attack=0.001,
             release=0.04, curve=0.65, decay=12.0)
    add_tone(out, 0.0, 0.06, 1250.0, 260.0, 0.35, wave="square", attack=0.001,
             release=0.02, decay=20.0)
    add_tone(out, 0.01, 0.05, 180.0, 70.0, 0.45, wave="sine", attack=0.002,
             release=0.02, decay=16.0)
    return finish(out, 0.95)


def snd_shot_breacher() -> list[float]:
    out = blank(0.55)
    for t, seed, amp in ((0.0, 211, 0.95), (0.028, 223, 0.85)):
        add_noise(out, t, 0.16, amp, seed, attack=0.0005, release=0.10, decay=18.0,
                  lowpass=0.45)
        add_noise(out, t, 0.06, amp * 0.7, seed + 7, attack=0.0005, release=0.03,
                  highpass=0.5)
    add_tone(out, 0.0, 0.42, 210.0, 42.0, 0.95, wave="sine", attack=0.002,
             release=0.12, curve=0.6, decay=5.5)
    add_tone(out, 0.0, 0.22, 320.0, 85.0, 0.5, wave="saw", attack=0.002,
             release=0.06, curve=0.7, decay=9.0)
    add_noise(out, 0.08, 0.40, 0.28, 229, attack=0.02, release=0.25, decay=5.0,
              lowpass=0.18)
    return finish(out, 1.05)


def snd_empty_click() -> list[float]:
    out = blank(0.10)
    add_click(out, 0.0, 0.8, 1500.0, 301)
    add_click(out, 0.032, 0.45, 1050.0, 307)
    return finish(out, 0.9)


def snd_weapon_switch() -> list[float]:
    out = blank(0.20)
    add_click(out, 0.0, 0.55, 760.0, 311)
    add_noise(out, 0.02, 0.12, 0.35, 313, attack=0.01, release=0.05, lowpass=0.3)
    add_tone(out, 0.02, 0.10, 380.0, 620.0, 0.22, wave="tri", attack=0.01,
             release=0.03)
    add_click(out, 0.11, 0.6, 980.0, 317)
    return finish(out, 0.85)


def snd_door_open() -> list[float]:
    out = blank(0.85)
    add_tone(out, 0.0, 0.72, 78.0, 165.0, 0.42, wave="saw", attack=0.05,
             release=0.15, vibrato_hz=11.0, vibrato_depth=0.06)
    add_tone(out, 0.0, 0.72, 156.0, 330.0, 0.18, wave="tri", attack=0.06,
             release=0.18)
    for k in range(7):
        add_click(out, 0.04 + k * 0.085, 0.38, 520.0 + k * 35.0, 401 + k)
    add_noise(out, 0.0, 0.72, 0.12, 431, attack=0.05, release=0.2, lowpass=0.12)
    add_click(out, 0.74, 0.7, 300.0, 433)
    return finish(out, 0.9)


def snd_door_close() -> list[float]:
    out = blank(0.78)
    add_tone(out, 0.0, 0.50, 175.0, 62.0, 0.42, wave="saw", attack=0.02,
             release=0.1, vibrato_hz=13.0, vibrato_depth=0.05)
    for k in range(5):
        add_click(out, 0.03 + k * 0.07, 0.34, 640.0 - k * 40.0, 501 + k)
    add_tone(out, 0.48, 0.24, 110.0, 42.0, 0.8, wave="sine", attack=0.003,
             release=0.08, decay=9.0)
    add_noise(out, 0.48, 0.20, 0.55, 511, attack=0.002, release=0.1, decay=16.0,
              lowpass=0.22)
    add_click(out, 0.56, 0.55, 420.0, 517)
    return finish(out, 0.95)


def snd_door_locked() -> list[float]:
    out = blank(0.28)
    for t, f, seed in ((0.0, 190.0, 521), (0.075, 165.0, 523), (0.14, 150.0, 541)):
        add_tone(out, t, 0.06, f, f * 0.8, 0.55, wave="square", attack=0.001,
                 release=0.03, decay=18.0)
        add_noise(out, t, 0.04, 0.35, seed, attack=0.001, release=0.02,
                  highpass=0.4)
    return finish(out, 0.85)


def snd_pickup_medkit() -> list[float]:
    out = blank(0.36)
    add_pluck(out, 0.0, 392.0, 0.5, dur=0.28, wave="sine")
    add_pluck(out, 0.09, 523.25, 0.55, dur=0.26, wave="sine")
    add_tone(out, 0.0, 0.10, 260.0, 330.0, 0.18, wave="tri", attack=0.01,
             release=0.04)
    return finish(out, 0.85)


def snd_pickup_ammo() -> list[float]:
    out = blank(0.28)
    for t, f, seed in ((0.0, 880.0, 601), (0.055, 1175.0, 607), (0.11, 990.0, 613)):
        add_noise(out, t, 0.03, 0.45, seed, attack=0.0005, release=0.02,
                  highpass=0.6)
        add_tone(out, t, 0.07, f, f * 0.95, 0.32, wave="tri", attack=0.001,
                 release=0.04, decay=16.0)
    return finish(out, 0.85)


def snd_pickup_key() -> list[float]:
    out = blank(0.46)
    notes = (659.25, 880.0, 1318.5)
    for i, f in enumerate(notes):
        add_pluck(out, i * 0.075, f, 0.48, dur=0.30, wave="tri")
    add_noise(out, 0.0, 0.20, 0.10, 617, attack=0.01, release=0.08, highpass=0.5)
    return finish(out, 0.85)


def snd_pickup_treasure() -> list[float]:
    out = blank(0.70)
    notes = (523.25, 659.25, 783.99, 1046.5, 1318.5, 1568.0)
    for i, f in enumerate(notes):
        add_pluck(out, i * 0.068, f, 0.42, dur=0.36, wave="tri")
        add_pluck(out, i * 0.068 + 0.012, f * 2.0, 0.10, dur=0.20, wave="sine")
    add_tone(out, 0.36, 0.30, 1046.5, 1046.5, 0.20, wave="sine", attack=0.01,
             release=0.15, vibrato_hz=7.0, vibrato_depth=0.01)
    add_noise(out, 0.0, 0.40, 0.08, 619, attack=0.02, release=0.2, highpass=0.6)
    return finish(out, 0.85)


def snd_pickup_weapon() -> list[float]:
    out = blank(0.48)
    add_noise(out, 0.0, 0.10, 0.5, 631, attack=0.001, release=0.04, highpass=0.45)
    add_click(out, 0.0, 0.6, 520.0, 633)
    add_click(out, 0.09, 0.55, 760.0, 641)
    for f in (220.0, 329.63, 440.0):
        add_tone(out, 0.14, 0.30, f, f, 0.30, wave="tri", attack=0.015,
                 release=0.12, decay=3.0)
    add_pluck(out, 0.18, 880.0, 0.25, dur=0.22, wave="sine")
    return finish(out, 0.85)


def snd_sentinel_alert() -> list[float]:
    out = blank(0.66)
    add_tone(out, 0.0, 0.24, 520.0, 660.0, 0.42, wave="square", attack=0.008,
             release=0.04, vibrato_hz=24.0, vibrato_depth=0.02)
    add_tone(out, 0.26, 0.34, 660.0, 880.0, 0.45, wave="saw", attack=0.008,
             release=0.08, vibrato_hz=28.0, vibrato_depth=0.02)
    add_tone(out, 0.0, 0.58, 130.0, 165.0, 0.22, wave="square", attack=0.01,
             release=0.1)
    add_noise(out, 0.0, 0.25, 0.12, 701, attack=0.01, release=0.1, highpass=0.5)
    return finish(out, 0.85)


def snd_sentinel_attack() -> list[float]:
    out = blank(0.36)
    add_tone(out, 0.0, 0.26, 1400.0, 240.0, 0.55, wave="saw", attack=0.001,
             release=0.05, curve=0.6, decay=7.0)
    add_tone(out, 0.0, 0.12, 2100.0, 600.0, 0.30, wave="square", attack=0.001,
             release=0.03, decay=14.0)
    add_noise(out, 0.0, 0.14, 0.42, 709, attack=0.001, release=0.06, decay=18.0,
              highpass=0.45)
    add_tone(out, 0.02, 0.20, 180.0, 90.0, 0.35, wave="sine", attack=0.003,
             release=0.08, decay=8.0)
    return finish(out, 0.9)


def snd_sentinel_death() -> list[float]:
    out = blank(1.0)
    add_noise(out, 0.0, 0.35, 0.65, 719, attack=0.001, release=0.2, decay=9.0,
              lowpass=0.35)
    add_tone(out, 0.0, 0.70, 520.0, 70.0, 0.42, wave="saw", attack=0.002,
             release=0.25, curve=0.55, decay=3.5)
    add_tone(out, 0.04, 0.32, 900.0, 320.0, 0.22, wave="square", attack=0.004,
             release=0.1, decay=6.0, vibrato_hz=17.0, vibrato_depth=0.08)
    for t, seed in ((0.16, 727), (0.28, 733), (0.41, 739), (0.55, 743)):
        add_noise(out, t, 0.06, 0.35, seed, attack=0.0005, release=0.03,
                  highpass=0.55, decay=20.0)
        add_tone(out, t, 0.09, 1500.0 - seed, 500.0, 0.16, wave="sine",
                 attack=0.001, release=0.04, decay=18.0)
    add_tone(out, 0.72, 0.26, 95.0, 38.0, 0.7, wave="sine", attack=0.002,
             release=0.1, decay=8.0)
    add_noise(out, 0.72, 0.22, 0.5, 751, attack=0.002, release=0.12, decay=13.0,
              lowpass=0.25)
    return finish(out, 0.95)


def snd_hound_alert() -> list[float]:
    out = blank(0.58)
    add_tone(out, 0.0, 0.24, 92.0, 138.0, 0.5, wave="saw", attack=0.02,
             release=0.06, vibrato_hz=26.0, vibrato_depth=0.1)
    add_tone(out, 0.0, 0.24, 184.0, 276.0, 0.22, wave="square", attack=0.02,
             release=0.06, vibrato_hz=26.0, vibrato_depth=0.1)
    add_noise(out, 0.0, 0.26, 0.28, 811, attack=0.01, release=0.08, lowpass=0.35)
    add_noise(out, 0.24, 0.20, 0.75, 821, attack=0.004, release=0.10, decay=8.0,
              lowpass=0.5)
    add_tone(out, 0.24, 0.18, 300.0, 120.0, 0.38, wave="saw", attack=0.004,
             release=0.08, decay=7.0, vibrato_hz=31.0, vibrato_depth=0.07)
    return finish(out, 0.9)


def snd_hound_attack() -> list[float]:
    out = blank(0.32)
    add_noise(out, 0.0, 0.16, 0.85, 827, attack=0.002, release=0.07, decay=12.0,
              lowpass=0.55)
    add_tone(out, 0.0, 0.18, 150.0, 95.0, 0.55, wave="saw", attack=0.003,
             release=0.06, decay=8.0, vibrato_hz=34.0, vibrato_depth=0.12)
    add_tone(out, 0.07, 0.10, 620.0, 180.0, 0.35, wave="square", attack=0.002,
             release=0.04, decay=14.0)
    add_noise(out, 0.10, 0.08, 0.45, 829, attack=0.001, release=0.04,
              highpass=0.55, decay=16.0)
    return finish(out, 0.95)


def snd_hound_death() -> list[float]:
    out = blank(0.72)
    add_tone(out, 0.0, 0.48, 540.0, 150.0, 0.48, wave="sine", attack=0.01,
             release=0.12, vibrato_hz=14.0, vibrato_depth=0.05, decay=3.0)
    add_tone(out, 0.0, 0.44, 270.0, 80.0, 0.28, wave="saw", attack=0.01,
             release=0.12, vibrato_hz=14.0, vibrato_depth=0.05, decay=4.0)
    add_noise(out, 0.0, 0.30, 0.30, 839, attack=0.02, release=0.12, lowpass=0.4)
    add_tone(out, 0.50, 0.20, 105.0, 45.0, 0.65, wave="sine", attack=0.002,
             release=0.08, decay=10.0)
    add_noise(out, 0.50, 0.16, 0.42, 853, attack=0.002, release=0.08, decay=16.0,
              lowpass=0.25)
    return finish(out, 0.9)


def snd_player_hurt() -> list[float]:
    out = blank(0.36)
    add_noise(out, 0.0, 0.18, 0.62, 907, attack=0.001, release=0.08, decay=13.0,
              lowpass=0.4)
    add_tone(out, 0.0, 0.24, 185.0, 72.0, 0.65, wave="sine", attack=0.002,
             release=0.08, decay=9.0)
    add_tone(out, 0.02, 0.18, 245.0, 205.0, 0.30, wave="saw", attack=0.004,
             release=0.06, decay=10.0)
    return finish(out, 0.95)


def snd_player_death() -> list[float]:
    out = blank(1.1)
    add_tone(out, 0.0, 0.85, 310.0, 55.0, 0.6, wave="saw", attack=0.005,
             release=0.3, curve=0.7, decay=2.2, vibrato_hz=5.0,
             vibrato_depth=0.03)
    add_tone(out, 0.0, 0.50, 155.0, 40.0, 0.55, wave="sine", attack=0.005,
             release=0.2, decay=2.5)
    add_noise(out, 0.0, 0.25, 0.45, 911, attack=0.001, release=0.1, decay=12.0,
              lowpass=0.35)
    add_tone(out, 0.55, 0.28, 95.0, 42.0, 0.7, wave="sine", attack=0.003,
             release=0.1, decay=8.0)
    add_noise(out, 0.55, 0.24, 0.45, 919, attack=0.003, release=0.12, decay=12.0,
              lowpass=0.22)
    return finish(out, 1.0)


def snd_menu_move() -> list[float]:
    out = blank(0.075)
    add_tone(out, 0.0, 0.05, 880.0, 880.0, 0.42, wave="sine", attack=0.002,
             release=0.025, decay=14.0)
    add_noise(out, 0.0, 0.012, 0.20, 1001, attack=0.0005, release=0.008,
              highpass=0.6)
    return finish(out, 0.75)


def snd_menu_confirm() -> list[float]:
    out = blank(0.22)
    add_pluck(out, 0.0, 659.25, 0.46, dur=0.16, wave="tri")
    add_pluck(out, 0.075, 987.77, 0.5, dur=0.14, wave="tri")
    add_noise(out, 0.0, 0.05, 0.15, 1009, attack=0.001, release=0.02,
              highpass=0.55)
    return finish(out, 0.8)


def snd_exit() -> list[float]:
    out = blank(0.95)
    notes = (392.0, 523.25, 659.25, 783.99)
    for i, f in enumerate(notes):
        add_pluck(out, i * 0.09, f, 0.42, dur=0.42, wave="tri")
    for f, amp in ((392.0, 0.24), (523.25, 0.22), (659.25, 0.20), (783.99, 0.18)):
        add_tone(out, 0.36, 0.52, f, f, amp, wave="sine", attack=0.04,
                 release=0.22, vibrato_hz=6.0, vibrato_depth=0.004)
    add_noise(out, 0.36, 0.45, 0.10, 1013, attack=0.05, release=0.2, highpass=0.6)
    add_tone(out, 0.36, 0.45, 130.81, 130.81, 0.30, wave="tri", attack=0.03,
             release=0.18)
    return finish(out, 0.8)


def snd_music_loop() -> list[float]:
    """8 s seamless loop, 120 bpm, D minor; all voices zero at the boundaries."""
    dur = 8.0
    out = blank(dur)

    # Continuous drones: every frequency is an exact multiple of 1/8 Hz so an
    # integer number of cycles fits in the 8 s loop; the LFO is periodic too.
    for f, amp in ((73.375, 0.20), (110.0, 0.13), (146.875, 0.07)):
        add_tone(out, 0.0, dur, f, f, amp, wave="sine", attack=0.0, release=0.0)
    mod_n = int(round(dur * RATE))
    for i in range(mod_n):
        lfo = 0.5 + 0.5 * math.sin(TWO_PI * 0.25 * i / RATE)
        out[i] *= 0.72 + 0.28 * lfo

    # Soft pad chords, one per 2 s bar (each note starts and ends at zero).
    chords = (
        (146.875, 174.625, 220.0),      # D minor
        (116.625, 146.875, 174.625),    # Bb major
        (174.625, 220.0, 261.625),      # F major
        (130.75, 164.875, 196.0),       # C major / C sus flavour
    )
    for bar, chord in enumerate(chords):
        for f in chord:
            add_tone(out, bar * 2.0, 2.0, f, f, 0.085, wave="tri", attack=0.35,
                     release=0.45)
            add_tone(out, bar * 2.0, 2.0, f * 2.0, f * 2.0, 0.03, wave="sine",
                     attack=0.5, release=0.5)

    # Bass pulse on each beat (0.5 s): a simple D-A-Bb-F root pattern.
    bass_roots = (73.375, 73.375, 110.0, 73.375, 116.625, 116.625, 110.0, 73.375,
                  73.375, 73.375, 110.0, 73.375, 87.375, 110.0, 130.75, 73.375)
    for beat, root in enumerate(bass_roots):
        add_tone(out, beat * 0.5, 0.42, root, root, 0.30, wave="sine",
                 attack=0.01, release=0.10, decay=2.5)
        add_tone(out, beat * 0.5, 0.28, root * 2.0, root * 2.0, 0.10,
                 wave="tri", attack=0.01, release=0.08, decay=4.0)

    # Sparse arpeggio in D minor pentatonic, eighth notes (0.25 s).
    arp = (293.75, 349.25, 440.0, 349.25, 293.75, 261.625, 220.0, 261.625,
           293.75, 392.0, 440.0, 392.0, 349.25, 293.75, 261.625, 220.0,
           233.25, 293.75, 349.25, 440.0, 523.25, 440.0, 349.25, 293.75,
           261.625, 220.0, 261.625, 293.75, 349.25, 293.75, 261.625, 220.0)
    for i, f in enumerate(arp):
        add_tone(out, i * 0.25, 0.22, f, f, 0.14, wave="tri", attack=0.005,
                 release=0.08, decay=5.5)
        add_tone(out, i * 0.25, 0.16, f * 2.0, f * 2.0, 0.035, wave="sine",
                 attack=0.004, release=0.06, decay=8.0)

    # Quiet ticking pulse every beat and a soft noise swell mid-bar.
    for beat in range(16):
        add_noise(out, beat * 0.5, 0.035, 0.055, 2003 + beat, attack=0.001,
                  release=0.02, highpass=0.6)
        if beat % 4 == 2:
            add_noise(out, beat * 0.5 + 0.25, 0.5, 0.045, 2103 + beat,
                      attack=0.15, release=0.25, lowpass=0.12, highpass=0.05)
    return finish(out, 0.78)



def snd_shot_arclance() -> list[float]:
    out = blank(0.35)
    add_noise(out, 0.0, 0.10, 0.75, 401, attack=0.0005, release=0.06, decay=26.0,
              highpass=0.55)
    add_tone(out, 0.0, 0.28, 1900.0, 240.0, 0.55, wave="square", attack=0.001,
             release=0.10, curve=0.55, decay=9.0)
    add_tone(out, 0.01, 0.22, 420.0, 110.0, 0.45, wave="saw", attack=0.001,
             release=0.08, decay=10.0)
    add_tone(out, 0.10, 0.18, 2600.0, 900.0, 0.18, wave="tri", attack=0.005,
             release=0.10, decay=16.0)
    return finish(out, 0.92)


def snd_shot_flenser() -> list[float]:
    out = blank(0.30)
    for i, t in enumerate((0.0, 0.018, 0.036, 0.054, 0.072)):
        add_noise(out, t, 0.055, 0.55, 411 + i * 13, attack=0.0005, release=0.03,
                  decay=30.0, highpass=0.4)
        add_tone(out, t, 0.06, 900.0 + i * 140.0, 320.0, 0.28, wave="saw",
                 attack=0.001, release=0.03, decay=20.0)
    add_tone(out, 0.0, 0.20, 140.0, 55.0, 0.45, wave="sine", attack=0.003,
             release=0.08, decay=8.0)
    return finish(out, 0.95)


def snd_shot_hailcaster() -> list[float]:
    out = blank(0.45)
    add_tone(out, 0.0, 0.36, 120.0, 48.0, 0.85, wave="sine", attack=0.002,
             release=0.12, decay=6.0)
    add_noise(out, 0.0, 0.14, 0.55, 421, attack=0.0005, release=0.08, lowpass=0.35)
    add_tone(out, 0.05, 0.34, 420.0, 1250.0, 0.22, wave="tri", attack=0.03,
             release=0.12, curve=0.7)
    return finish(out, 0.98)


def snd_explosion() -> list[float]:
    out = blank(0.70)
    add_noise(out, 0.0, 0.55, 0.95, 431, attack=0.001, release=0.35, decay=6.0,
              lowpass=0.32)
    add_noise(out, 0.0, 0.10, 0.65, 433, attack=0.0005, release=0.06,
              highpass=0.5)
    add_tone(out, 0.0, 0.55, 150.0, 34.0, 0.9, wave="sine", attack=0.002,
             release=0.20, decay=4.5)
    add_tone(out, 0.0, 0.25, 260.0, 70.0, 0.42, wave="saw", attack=0.002,
             release=0.10, decay=9.0)
    return finish(out, 1.08)


def snd_emplacement_alert() -> list[float]:
    out = blank(0.45)
    add_tone(out, 0.0, 0.20, 420.0, 620.0, 0.42, wave="square", attack=0.008,
             release=0.04)
    add_tone(out, 0.20, 0.22, 620.0, 880.0, 0.40, wave="square", attack=0.008,
             release=0.06)
    return finish(out, 0.85)


def snd_emplacement_attack() -> list[float]:
    out = blank(0.35)
    for t, seed in ((0.0, 441), (0.09, 443)):
        add_noise(out, t, 0.07, 0.7, seed, attack=0.0005, release=0.04,
                  decay=24.0, highpass=0.35)
        add_tone(out, t, 0.08, 520.0, 180.0, 0.5, wave="square", attack=0.001,
                 release=0.04, decay=14.0)
    return finish(out, 0.92)


def snd_emplacement_death() -> list[float]:
    out = blank(0.90)
    add_noise(out, 0.0, 0.35, 0.65, 447, attack=0.002, release=0.20, decay=8.0,
              lowpass=0.4)
    add_tone(out, 0.0, 0.80, 340.0, 60.0, 0.55, wave="saw", attack=0.004,
             release=0.30, curve=0.6, decay=4.0)
    add_tone(out, 0.25, 0.55, 180.0, 45.0, 0.45, wave="sine", attack=0.005,
             release=0.25, decay=5.0)
    return finish(out, 0.95)


def snd_striker_alert() -> list[float]:
    out = blank(0.40)
    add_tone(out, 0.0, 0.12, 880.0, 1320.0, 0.40, wave="saw", attack=0.004,
             release=0.04)
    add_tone(out, 0.13, 0.16, 1320.0, 760.0, 0.36, wave="saw", attack=0.004,
             release=0.05)
    return finish(out, 0.82)


def snd_striker_attack() -> list[float]:
    out = blank(0.30)
    for i in range(3):
        add_noise(out, i * 0.055, 0.04, 0.6, 451 + i * 3, attack=0.0005,
                  release=0.02, highpass=0.45)
        add_tone(out, i * 0.055, 0.05, 760.0 - i * 110.0, 300.0, 0.42,
                 wave="square", attack=0.001, release=0.02, decay=18.0)
    return finish(out, 0.9)


def snd_striker_death() -> list[float]:
    out = blank(0.70)
    add_tone(out, 0.0, 0.60, 460.0, 90.0, 0.6, wave="saw", attack=0.003,
             release=0.25, curve=0.7, decay=5.0)
    add_noise(out, 0.0, 0.30, 0.5, 457, attack=0.002, release=0.18, decay=9.0,
              lowpass=0.35)
    add_click(out, 0.35, 0.5, 900.0, 459)
    return finish(out, 0.9)


def snd_mortar_alert() -> list[float]:
    out = blank(0.60)
    add_tone(out, 0.0, 0.52, 110.0, 330.0, 0.5, wave="tri", attack=0.05,
             release=0.18, curve=0.8)
    add_tone(out, 0.0, 0.52, 55.0, 165.0, 0.35, wave="sine", attack=0.06,
             release=0.2)
    return finish(out, 0.88)


def snd_mortar_attack() -> list[float]:
    out = blank(0.50)
    add_tone(out, 0.0, 0.28, 170.0, 60.0, 0.7, wave="sine", attack=0.002,
             release=0.10, decay=7.0)
    add_noise(out, 0.0, 0.12, 0.5, 461, attack=0.001, release=0.06, lowpass=0.3)
    add_tone(out, 0.08, 0.38, 760.0, 1500.0, 0.2, wave="tri", attack=0.05,
             release=0.14)
    return finish(out, 0.95)


def snd_mortar_death() -> list[float]:
    out = blank(0.80)
    add_click(out, 0.0, 0.8, 260.0, 463)
    add_noise(out, 0.02, 0.45, 0.55, 467, attack=0.004, release=0.25, decay=7.0,
              lowpass=0.25)
    add_tone(out, 0.05, 0.62, 210.0, 42.0, 0.5, wave="saw", attack=0.01,
             release=0.28, decay=4.0)
    return finish(out, 0.9)


def snd_switch_on() -> list[float]:
    out = blank(0.25)
    add_click(out, 0.0, 0.75, 620.0, 471)
    add_tone(out, 0.02, 0.18, 330.0, 660.0, 0.32, wave="tri", attack=0.01,
             release=0.08)
    return finish(out, 0.85)


def snd_plate_press() -> list[float]:
    out = blank(0.20)
    add_click(out, 0.0, 0.8, 420.0, 473)
    add_noise(out, 0.0, 0.10, 0.45, 479, attack=0.001, release=0.06, lowpass=0.2)
    add_tone(out, 0.0, 0.14, 190.0, 90.0, 0.4, wave="sine", attack=0.002,
             release=0.06, decay=12.0)
    return finish(out, 0.88)


def snd_gate_move() -> list[float]:
    out = blank(0.70)
    add_tone(out, 0.0, 0.62, 92.0, 128.0, 0.42, wave="saw", attack=0.04,
             release=0.18, vibrato_hz=17.0, vibrato_depth=0.08)
    add_noise(out, 0.0, 0.62, 0.35, 481, attack=0.05, release=0.2, decay=1.5,
              lowpass=0.3)
    add_click(out, 0.60, 0.5, 700.0, 483)
    return finish(out, 0.85)


def snd_alarm() -> list[float]:
    out = blank(0.80)
    for i, t in enumerate((0.0, 0.24, 0.48)):
        add_tone(out, t, 0.22, 620.0 if i % 2 == 0 else 460.0,
                 660.0 if i % 2 == 0 else 420.0, 0.5, wave="square",
                 attack=0.01, release=0.05)
    return finish(out, 0.82)


def snd_steam_vent() -> list[float]:
    out = blank(0.80)
    add_noise(out, 0.0, 0.72, 0.6, 491, attack=0.06, release=0.32, highpass=0.35,
              lowpass=0.7)
    add_tone(out, 0.0, 0.68, 1400.0, 900.0, 0.12, wave="tri", attack=0.08,
             release=0.25)
    return finish(out, 0.82)


def snd_steam_warn() -> list[float]:
    out = blank(0.30)
    add_tone(out, 0.0, 0.24, 1650.0, 2100.0, 0.34, wave="tri", attack=0.01,
             release=0.10, vibrato_hz=23.0, vibrato_depth=0.05)
    return finish(out, 0.78)


def snd_keg_explode() -> list[float]:
    out = blank(0.70)
    add_noise(out, 0.0, 0.45, 0.95, 497, attack=0.001, release=0.28, decay=7.0)
    add_noise(out, 0.0, 0.12, 0.75, 499, attack=0.0005, release=0.08,
              highpass=0.45)
    add_tone(out, 0.0, 0.50, 180.0, 38.0, 0.95, wave="sine", attack=0.002,
             release=0.22, decay=4.8)
    add_tone(out, 0.0, 0.22, 420.0, 90.0, 0.4, wave="saw", attack=0.002,
             release=0.08, decay=11.0)
    return finish(out, 1.08)


def snd_warmup() -> list[float]:
    out = blank(1.20)
    add_tone(out, 0.0, 1.12, 110.0, 440.0, 0.45, wave="tri", attack=0.12,
             release=0.2, curve=1.4)
    add_tone(out, 0.0, 1.12, 55.0, 220.0, 0.35, wave="sine", attack=0.15,
             release=0.25, curve=1.4)
    add_noise(out, 0.2, 0.90, 0.25, 503, attack=0.2, release=0.25, lowpass=0.25)
    return finish(out, 0.85)


def snd_objective() -> list[float]:
    out = blank(0.36)
    add_tone(out, 0.0, 0.16, 660.0, 660.0, 0.42, wave="tri", attack=0.005,
             release=0.06, decay=4.0)
    add_tone(out, 0.15, 0.20, 880.0, 880.0, 0.42, wave="tri", attack=0.005,
             release=0.10, decay=3.5)
    return finish(out, 0.82)


def snd_pickup_cell() -> list[float]:
    out = blank(0.35)
    add_click(out, 0.0, 0.6, 1400.0, 509)
    add_tone(out, 0.02, 0.26, 760.0, 1520.0, 0.34, wave="square", attack=0.004,
             release=0.10, curve=0.8)
    add_tone(out, 0.10, 0.20, 1140.0, 1900.0, 0.18, wave="sine", attack=0.01,
             release=0.10)
    return finish(out, 0.82)


def snd_pickup_charge() -> list[float]:
    out = blank(0.36)
    add_click(out, 0.0, 0.7, 520.0, 511)
    add_tone(out, 0.02, 0.28, 190.0, 380.0, 0.42, wave="sine", attack=0.004,
             release=0.12, decay=5.0)
    add_tone(out, 0.16, 0.18, 660.0, 660.0, 0.24, wave="tri", attack=0.006,
             release=0.08, decay=6.0)
    return finish(out, 0.85)


def snd_menu_chapter() -> list[float]:
    out = blank(0.20)
    add_noise(out, 0.0, 0.14, 0.35, 517, attack=0.01, release=0.08, highpass=0.3)
    add_tone(out, 0.02, 0.14, 520.0, 780.0, 0.26, wave="tri", attack=0.008,
             release=0.05)
    return finish(out, 0.78)


def snd_warden_alert() -> list[float]:
    out = blank(0.90)
    add_tone(out, 0.0, 0.82, 92.0, 108.0, 0.7, wave="saw", attack=0.06,
             release=0.25, vibrato_hz=5.0, vibrato_depth=0.03)
    add_tone(out, 0.0, 0.82, 138.0, 162.0, 0.4, wave="square", attack=0.08,
             release=0.28)
    add_noise(out, 0.0, 0.70, 0.25, 523, attack=0.1, release=0.3, lowpass=0.15)
    return finish(out, 0.98)


def snd_warden_attack() -> list[float]:
    out = blank(0.50)
    add_noise(out, 0.0, 0.24, 0.85, 527, attack=0.0008, release=0.14, decay=12.0,
              lowpass=0.45)
    add_tone(out, 0.0, 0.40, 220.0, 46.0, 0.9, wave="saw", attack=0.002,
             release=0.16, curve=0.6, decay=5.0)
    return finish(out, 1.02)


def snd_warden_phase() -> list[float]:
    out = blank(1.00)
    for i, f in enumerate((146.83, 220.0, 293.66, 440.0)):
        add_tone(out, 0.0, 0.95, f, f, 0.34 if i == 0 else 0.2, wave="saw",
                 attack=0.01, release=0.40, decay=2.4 + i * 0.8)
    add_noise(out, 0.0, 0.5, 0.4, 529, attack=0.01, release=0.3, lowpass=0.2)
    return finish(out, 0.92)


def snd_warden_death() -> list[float]:
    out = blank(1.40)
    add_noise(out, 0.0, 0.95, 0.8, 541, attack=0.005, release=0.5, decay=3.8,
              lowpass=0.28)
    add_tone(out, 0.0, 1.30, 150.0, 28.0, 0.85, wave="saw", attack=0.01,
             release=0.55, curve=0.6, decay=2.6)
    add_tone(out, 0.45, 0.85, 440.0, 110.0, 0.3, wave="tri", attack=0.02,
             release=0.4, decay=3.0)
    return finish(out, 1.02)


def snd_secret_reveal() -> list[float]:
    out = blank(0.60)
    for i, f in enumerate((440.0, 554.37, 659.25, 880.0)):
        add_pluck(out, i * 0.09, f, 0.30, dur=0.28)
    return finish(out, 0.85)


def snd_music_undercroft() -> list[float]:
    """4 s seamless loop, 120 bpm, E minor: subterranean canal pulse."""
    dur = 4.0
    out = blank(dur)
    for f, amp in ((82.42, 0.20), (110.0, 0.12), (164.83, 0.06)):
        add_tone(out, 0.0, dur, f, f, amp, wave="sine", attack=0.0, release=0.0)
    mod_n = int(round(dur * RATE))
    for i in range(mod_n):
        lfo = 0.5 + 0.5 * math.sin(TWO_PI * 0.25 * i / RATE)
        out[i] *= 0.76 + 0.24 * lfo
    chords = ((164.83, 196.0, 246.92), (123.5, 164.83, 196.0))
    for bar, chord in enumerate(chords):
        for f in chord:
            add_tone(out, bar * 2.0, 2.0, f, f, 0.08, wave="tri", attack=0.3,
                     release=0.4)
    bass = (82.42, 82.42, 82.42, 110.0, 123.5, 123.5, 110.0, 82.42)
    for beat, root in enumerate(bass):
        add_tone(out, beat * 0.5, 0.42, root, root, 0.30, wave="sine",
                 attack=0.01, release=0.1, decay=2.6)
    drops = (329.66, 392.0, 493.88, 392.0, 349.25, 293.66, 246.92, 293.66)
    for i, f in enumerate(drops):
        add_tone(out, i * 0.5, 0.20, f, f, 0.13, wave="tri", attack=0.005,
                 release=0.08, decay=6.0)
    for beat in range(8):
        add_noise(out, beat * 0.5, 0.04, 0.05, 3001 + beat, attack=0.001,
                  release=0.02, highpass=0.55)
    return finish(out, 0.75)


def snd_music_spire() -> list[float]:
    """4 s seamless loop, 128 bpm, A minor: urgent Spire/boss drive."""
    dur = 4.0
    out = blank(dur)
    for f, amp in ((55.0, 0.20), (110.0, 0.10), (220.0, 0.05)):
        add_tone(out, 0.0, dur, f, f, amp, wave="saw", attack=0.0, release=0.0)
    chords = ((220.0, 261.63, 329.63), (196.0, 246.94, 293.66),
              (174.61, 220.0, 261.63), (164.81, 207.65, 246.94))
    for bar, chord in enumerate(chords):
        for f in chord:
            add_tone(out, bar * 1.0, 1.0, f, f, 0.075, wave="tri", attack=0.12,
                     release=0.2)
            add_tone(out, bar * 1.0, 1.0, f * 2.0, f * 2.0, 0.025, wave="sine",
                     attack=0.15, release=0.25)
    roots = (55.0, 55.0, 82.41, 55.0, 49.0, 49.0, 82.41, 61.74)
    for beat, root in enumerate(roots):
        add_tone(out, beat * 0.5, 0.34, root, root, 0.34, wave="saw",
                 attack=0.01, release=0.08, decay=3.5)
        add_tone(out, beat * 0.5, 0.14, root * 4.0, root * 4.0, 0.07,
                 wave="square", attack=0.004, release=0.04, decay=9.0)
    arp = (440.0, 523.25, 659.25, 523.25, 493.88, 440.0, 392.0, 440.0,
           349.25, 440.0, 523.25, 659.25, 587.33, 523.25, 493.88, 440.0)
    for i, f in enumerate(arp):
        add_tone(out, i * 0.25, 0.18, f, f, 0.11, wave="tri", attack=0.004,
                 release=0.06, decay=7.0)
    for beat in range(8):
        add_noise(out, beat * 0.5, 0.05, 0.07, 3101 + beat, attack=0.001,
                  release=0.03, highpass=0.6)
        add_noise(out, beat * 0.5 + 0.25, 0.03, 0.04, 3201 + beat,
                  attack=0.001, release=0.02, highpass=0.5)
    return finish(out, 0.76)


# ---------------------------------------------------------------------------
# Sound bank specification
# ---------------------------------------------------------------------------

SOUNDS = [
    # id, dir, kind, gain, generator, description
    ("shot_tidecaster", "sfx", "sfx", 85, snd_shot_tidecaster,
     "Tidecaster rivet carbine single shot"),
    ("shot_breacher", "sfx", "sfx", 90, snd_shot_breacher,
     "Breacher twin-bore scatter shot"),
    ("empty_click", "sfx", "sfx", 70, snd_empty_click,
     "Dry-fire click for an empty weapon"),
    ("weapon_switch", "sfx", "sfx", 70, snd_weapon_switch,
     "Weapon swap rack and latch"),
    ("door_open", "sfx", "sfx", 78, snd_door_open,
     "Mechanical door opening with rising servo"),
    ("door_close", "sfx", "sfx", 78, snd_door_close,
     "Mechanical door closing with latch thud"),
    ("door_locked", "sfx", "sfx", 75, snd_door_locked,
     "Locked door rattle"),
    ("pickup_medkit", "sfx", "sfx", 82, snd_pickup_medkit,
     "Medkit pickup chime"),
    ("pickup_ammo", "sfx", "sfx", 80, snd_pickup_ammo,
     "Ammo tin clink pickup"),
    ("pickup_key", "sfx", "sfx", 82, snd_pickup_key,
     "Key pickup arpeggio"),
    ("pickup_treasure", "sfx", "sfx", 84, snd_pickup_treasure,
     "Treasure seizure shimmer"),
    ("pickup_weapon", "sfx", "sfx", 84, snd_pickup_weapon,
     "Weapon acquisition rack and chord"),
    ("sentinel_alert", "sfx", "sfx", 88, snd_sentinel_alert,
     "Tidewarden Sentinel alert chirp"),
    ("sentinel_attack", "sfx", "sfx", 88, snd_sentinel_attack,
     "Tidewarden Sentinel rivet bolt discharge"),
    ("sentinel_death", "sfx", "sfx", 90, snd_sentinel_death,
     "Tidewarden Sentinel collapse and sparks"),
    ("hound_alert", "sfx", "sfx", 88, snd_hound_alert,
     "Hollow Hound growl and bark"),
    ("hound_attack", "sfx", "sfx", 90, snd_hound_attack,
     "Hollow Hound snarl and bite"),
    ("hound_death", "sfx", "sfx", 88, snd_hound_death,
     "Hollow Hound yelp and collapse"),
    ("player_hurt", "sfx", "sfx", 88, snd_player_hurt,
     "Player damage thud"),
    ("player_death", "sfx", "sfx", 90, snd_player_death,
     "Player death fall and chime"),
    ("menu_move", "sfx", "sfx", 65, snd_menu_move,
     "Menu selection tick"),
    ("menu_confirm", "sfx", "sfx", 72, snd_menu_confirm,
     "Menu confirm two-note"),
    ("exit", "sfx", "sfx", 85, snd_exit,
     "Level exit ascent and chord"),
    ("music_loop", "music", "music", 45, snd_music_loop,
     "Seamless 8 s looping D-minor ambient bed (120 bpm)"),
    ("shot_arclance", "sfx", "sfx", 90, snd_shot_arclance,
     "Arc Lance precision coil shot"),
    ("shot_flenser", "sfx", "sfx", 90, snd_shot_flenser,
     "Flenser five-prong close cone burst"),
    ("shot_hailcaster", "sfx", "sfx", 90, snd_shot_hailcaster,
     "Hailcaster charge mortar thump"),
    ("explosion", "sfx", "sfx", 95, snd_explosion,
     "Hailcaster charge detonation"),
    ("emplacement_alert", "sfx", "sfx", 88, snd_emplacement_alert,
     "Emplacement turret target lock chirp"),
    ("emplacement_attack", "sfx", "sfx", 90, snd_emplacement_attack,
     "Emplacement turret twin burst"),
    ("emplacement_death", "sfx", "sfx", 90, snd_emplacement_death,
     "Emplacement turret collapse"),
    ("striker_alert", "sfx", "sfx", 88, snd_striker_alert,
     "Striker flanker alert bark"),
    ("striker_attack", "sfx", "sfx", 90, snd_striker_attack,
     "Striker carbine triple tick"),
    ("striker_death", "sfx", "sfx", 88, snd_striker_death,
     "Striker collapse and clatter"),
    ("mortar_alert", "sfx", "sfx", 88, snd_mortar_alert,
     "Mortar launcher rising alert"),
    ("mortar_attack", "sfx", "sfx", 90, snd_mortar_attack,
     "Mortar launch and shell whistle"),
    ("mortar_death", "sfx", "sfx", 88, snd_mortar_death,
     "Mortar tripod collapse"),
    ("switch_on", "sfx", "sfx", 78, snd_switch_on,
     "Lever switch clunk and rise"),
    ("plate_press", "sfx", "sfx", 78, snd_plate_press,
     "Pressure plate depress thud"),
    ("gate_move", "sfx", "sfx", 78, snd_gate_move,
     "Switch-gated portcullis servo"),
    ("alarm", "sfx", "sfx", 86, snd_alarm,
     "Alarm pylon two-tone siren"),
    ("steam_vent", "sfx", "sfx", 80, snd_steam_vent,
     "Steam vent burst hiss"),
    ("steam_warn", "sfx", "sfx", 76, snd_steam_warn,
     "Steam vent telegraph whistle"),
    ("keg_explode", "sfx", "sfx", 95, snd_keg_explode,
     "Powder keg blast"),
    ("warmup", "sfx", "sfx", 82, snd_warmup,
     "Beacon core warm-up hum"),
    ("objective", "sfx", "sfx", 78, snd_objective,
     "Objective update two-note cue"),
    ("pickup_cell", "sfx", "sfx", 82, snd_pickup_cell,
     "Arc cell pickup crackle chime"),
    ("pickup_charge", "sfx", "sfx", 82, snd_pickup_charge,
     "Charge shell pickup clunk chime"),
    ("menu_chapter", "sfx", "sfx", 68, snd_menu_chapter,
     "Chapter select row move swish"),
    ("warden_alert", "sfx", "sfx", 92, snd_warden_alert,
     "Warden boss horn alert"),
    ("warden_attack", "sfx", "sfx", 94, snd_warden_attack,
     "Warden heavy cannon blast"),
    ("warden_phase", "sfx", "sfx", 92, snd_warden_phase,
     "Warden phase transition swell"),
    ("warden_death", "sfx", "sfx", 94, snd_warden_death,
     "Warden boss collapse"),
    ("secret_reveal", "sfx", "sfx", 82, snd_secret_reveal,
     "Secret cache reveal arpeggio"),
    ("music_undercroft", "music", "music", 45, snd_music_undercroft,
     "Seamless 4 s looping E-minor Undercroft theme (120 bpm)"),
    ("music_spire", "music", "music", 48, snd_music_spire,
     "Seamless 4 s looping A-minor Spire and boss theme (128 bpm)"),
]


def wav_bytes(samples: list[int], rate: int = RATE, bits: int = BITS) -> bytes:
    """Canonical 44-byte RIFF/WAVE header + mono PCM data (docs/FORMATS.md 6.1)."""
    if bits == 16:
        data = b"".join(struct.pack("<h", s) for s in samples)
    elif bits == 8:
        data = bytes(max(0, min(255, (s >> 8) + 128)) for s in samples)
    else:
        raise ValueError("bits must be 8 or 16")
    block_align = bits // 8
    byte_rate = rate * block_align
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + len(data),
        b"WAVE",
        b"fmt ",
        16,
        1,
        CHANNELS,
        rate,
        byte_rate,
        block_align,
        bits,
        b"data",
        len(data),
    )
    assert len(header) == 44
    return header + data


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def render_sound(spec) -> tuple[bytes, dict]:
    sid, subdir, kind, gain, fn, desc = spec
    samples = fn()
    raw = wav_bytes(samples)
    data_bytes = len(raw) - 44
    duration = data_bytes / (RATE * (BITS // 8))
    meta = {
        "id": sid,
        "path": f"{subdir}/{sid}.wav",
        "kind": kind,
        "gain": gain,
        "description": desc,
        "sample_rate": RATE,
        "bits": BITS,
        "channels": CHANNELS,
        "duration_s": round(duration, 4),
        "bytes": len(raw),
        "sha256": sha256_hex(raw),
        "provenance": "original procedural synthesis for Keel",
        "license": LICENSE_AUDIO,
    }
    return raw, meta


def bank_text() -> str:
    lines = [
        "kiln-soundbank 1",
        "; Original Redoubt sound bank (Keel Wave 2), generated by",
        f"; {GENERATOR_REL}. All sounds are original procedural",
        "; synthesis dedicated CC0-1.0; this manifest is MIT OR Apache-2.0.",
    ]
    for sid, subdir, kind, gain, _fn, desc in SOUNDS:
        lines.append(f"sound {sid} {subdir}/{sid}.wav {kind} gain={gain}")
    return "\n".join(lines) + "\n"


def readme_text(metas: list[dict]) -> str:
    rows = []
    for m in metas:
        rows.append(
            "| `{path}` | `{id}` | {kind} | {gain} | {duration_s:.3f} | {bytes} | "
            "`{sha256}` | original procedural synthesis |".format(**m)
        )
    total = sum(m["bytes"] for m in metas)
    return f"""# Redoubt original audio source bank

Original procedural sound bank for Keel's first demo, **Redoubt** (Wave 2).
Everything under `assets/source/audio/sfx/`, `assets/source/audio/music/`,
`bank.ksnd`, `manifest.json` and this README is generated by the committed
Python 3.12 standard-library generator; no third-party samples, recordings,
synth engines or codecs are used. The generator script is MIT OR Apache-2.0;
the generated WAV files and data are dedicated **CC0-1.0** (`LICENSE-CC0`).

## Canonical format

Every WAV is a canonical 44-byte-header RIFF/WAVE file per `docs/FORMATS.md`
section 6.1: PCM format 1, mono, 16-bit signed little-endian, {RATE} Hz,
positive data size, duration over 0 s and at most 60 s, exact file size
`44 + data_bytes`. `bank.ksnd` is the version 1 sound bank manifest for this
source root (paths `sfx/...` and `music/...`). `content/redoubt/tools/import_assets.py`
copies the WAVs byte-for-byte into `content/redoubt/audio/sfx|music/` and
writes the pack-root-relative pack bank at `content/redoubt/audio/bank.ksnd`
with `audio/` prefixed to each WAV path (per `docs/FORMATS.md` section 6.2,
bank paths are relative to the pack root, not the bank file).

## Regenerate and verify

Deterministic: re-running `--write` produces byte-identical WAVs, `bank.ksnd`,
`manifest.json` and this README.

```bash
python3 -B assets/source/audio/tools/generate_audio.py --write
python3 -B assets/source/audio/tools/generate_audio.py --check
```

`--check` re-synthesises every output in memory and fails on any missing,
changed or stale file.

## Coverage (plan section 4.1)

- weapon shots: `shot_tidecaster`, `shot_breacher`; dry fire `empty_click`;
  swap `weapon_switch`;
- doors: `door_open`, `door_close`, `door_locked`;
- pickups: `pickup_medkit`, `pickup_ammo`, `pickup_key` (key),
  `pickup_treasure` (treasure), `pickup_weapon`;
- enemy archetypes Tidewarden Sentinel and Hollow Hound, each with
  alert/attack/death: `sentinel_alert`, `sentinel_attack`, `sentinel_death`,
  `hound_alert`, `hound_attack`, `hound_death`;
- player: `player_hurt`, `player_death`;
- menu and exit: `menu_move`, `menu_confirm`, `exit`;
- looping music: `music_loop` (`music` kind, seamless 8 s loop).

## Per-file provenance

All files: original procedural synthesis authored for Keel in this repository,
CC0-1.0, generated by `{GENERATOR_REL}` (command above). Total {len(metas)}
files, {total} bytes. SHA-256 is over the complete WAV file bytes.

| File | Sound id | Kind | Gain | Duration (s) | Bytes | SHA-256 | Provenance |
|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}

`manifest.json` records the same metadata in machine-readable form
(`schema = keel.audio-manifest.v1`). `bank.ksnd` lists the same ids, paths,
kinds and gains in bank order. For Wave 3/4 `assets/CREDITS.md` merge, use the
per-file table above: every WAV is an original procedural work dedicated
CC0-1.0, and the generator is MIT OR Apache-2.0.
"""


def manifest_text(metas: list[dict]) -> str:
    doc = {
        "schema": "keel.audio-manifest.v1",
        "package": "Redoubt original sound bank (Keel Wave 2)",
        "version": 1,
        "generated_on": "2026-12-30",
        "generated_by": GENERATOR_REL,
        "generator_command": f"python3 -B {GENERATOR_REL} --write",
        "generator_license": LICENSE_TOOL,
        "license": LICENSE_AUDIO,
        "format": {
            "container": "canonical RIFF/WAVE 44-byte header",
            "codec": "PCM",
            "channels": CHANNELS,
            "bits": BITS,
            "sample_rate": RATE,
        },
        "sound_count": len(metas),
        "total_bytes": sum(m["bytes"] for m in metas),
        "sounds": metas,
    }
    return json.dumps(doc, indent=2, sort_keys=False) + "\n"


def expected_outputs() -> dict[str, bytes]:
    outputs: dict[str, bytes] = {}
    metas = []
    for spec in SOUNDS:
        raw, meta = render_sound(spec)
        outputs[meta["path"]] = raw
        metas.append(meta)
    outputs["bank.ksnd"] = bank_text().encode("utf-8")
    outputs["manifest.json"] = manifest_text(metas).encode("utf-8")
    outputs["README.md"] = readme_text(metas).encode("utf-8")
    return outputs


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("--write", "--check"):
        print(f"usage: {argv[0]} --write|--check", file=sys.stderr)
        return 2
    mode = argv[1]
    outputs = expected_outputs()
    if mode == "--write":
        for rel, data in outputs.items():
            path = ROOT / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        print(f"generate_audio: wrote {len(outputs)} files to {ROOT}")
        return 0
    errors = []
    for rel, data in sorted(outputs.items()):
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"missing: {rel}")
        elif path.read_bytes() != data:
            errors.append(f"changed/stale: {rel}")
    expected_wavs = {rel for rel in outputs if rel.endswith(".wav")}
    for path in sorted(ROOT.glob("*/*.wav")):
        rel = path.relative_to(ROOT).as_posix()
        if rel not in expected_wavs:
            errors.append(f"unexpected wav: {rel}")
    if errors:
        for err in errors:
            print(f"generate_audio: {err}", file=sys.stderr)
        return 1
    print(f"generate_audio: OK ({len(outputs)} files byte-identical)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
