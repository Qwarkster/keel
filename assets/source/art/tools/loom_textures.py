"""Loombright source textures: 12 wall textures and 4 gate/door textures.

Original, deterministic 64x64 indexed textures drawn from scratch for Keel
with the Loombright 256-colour palette (warm workshop / blueprint). Motifs are
original to Loombright: warp/weft grid, shuttle chevron, thread spindle,
clock gear, loom comb and lantern frame. No weapons, gore or third-party
marks.

Pure Python standard library; same inputs give byte-identical output.
"""

from __future__ import annotations

import math

from loom_artlib import Canvas, WHITE, INK, CREAM, CANDLE, ramp, hash2, BAYER4, clamp

T = 64


# ---------------------------------------------------------------------------
# Shared helpers (patterns wrap so wall textures tile)
# ---------------------------------------------------------------------------

def _rivet(cv, x, y, hi=None, lo=None):
    hi = ramp("brass", 13) if hi is None else hi
    lo = ramp("soot", 2) if lo is None else lo
    cv.px(x, y, hi)
    cv.px(x + 1, y + 1, lo)
    cv.px(x + 1, y, ramp("brass", 6))
    cv.px(x, y + 1, ramp("brass", 4))


def _brass_rivet(cv, x, y):
    cv.px(x, y, ramp("brass", 14))
    cv.px(x + 1, y, ramp("brass", 10))
    cv.px(x, y + 1, ramp("brass", 6))
    cv.px(x + 1, y + 1, ramp("brass", 3))


def _gear_ring(cv, cx, cy, r, teeth, ramp_name="brass", step=8, hole=None):
    """Draw a simple toothed gear outline and hub on a 64x64 texture."""
    for ang_deg in range(0, 360, 5):
        a = math.radians(ang_deg)
        x = cx + math.cos(a) * r
        y = cy + math.sin(a) * r
        tooth = (ang_deg // (360 // teeth)) % 2 == 0
        rr = r + (2 if tooth else 0)
        cv.px(round(cx + math.cos(a) * rr), round(cy + math.sin(a) * rr), ramp(ramp_name, step))
        cv.px(round(cx + math.cos(a) * (rr - 1)), round(cy + math.sin(a) * (rr - 1)), ramp(ramp_name, step - 3))
    cv.ellipse_outline(cx, cy, r - 3, r - 3, ramp(ramp_name, step - 2), thickness=1)
    cv.ellipse_outline(cx, cy, r - 6, r - 6, ramp(ramp_name, max(2, step - 5)), thickness=1)
    if hole is not None:
        cv.ellipse_fill(cx, cy, hole, hole, ramp("soot", 1))


def _glow_halo(cv, cx, cy, r, ramp_name="candle", peak=11):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            d = math.hypot(x - cx, y - cy)
            if d > r:
                continue
            t = 1.0 - d / r
            step = peak * t
            if step + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) > 1.6:
                cv.px(x, y, ramp(ramp_name, clamp(int(round(step)), 2, peak)))


def _board_grain(cv, x, y0, y1, ramp_name, base_step, seed):
    for y in range(y0, y1 + 1):
        n = hash2(x, y, seed)
        s = base_step
        if n < 34:
            s -= 1
        elif n > 224:
            s += 1
        if (y * 7 + x * 3) % 23 == 0:
            s -= 1
        cv.px(x, y % T, ramp(ramp_name, clamp(s, 1, 13)))


def _planks_vertical(cv, ramp_name, base_step, plank_w=16, seed=0, nail=True):
    for x in range(T):
        seam = x % plank_w == 0
        tone = (hash2(x // plank_w, 0, seed) % 3) - 1
        for y in range(T):
            if seam:
                cv.px(x, y, ramp("soot", 2))
            elif x % plank_w == 1:
                cv.px(x, y, ramp(ramp_name, clamp(base_step + tone + 2, 1, 13)))
            elif x % plank_w == plank_w - 1:
                cv.px(x, y, ramp(ramp_name, clamp(base_step + tone - 2, 1, 13)))
            else:
                n = hash2(x, y, seed + 5)
                s = base_step + tone
                if n < 40:
                    s -= 1
                elif n > 220:
                    s += 1
                if (x * 11 + y * 3) % 37 == 0:
                    s -= 1
                cv.px(x, y, ramp(ramp_name, clamp(s, 1, 13)))
            if nail and (y == 6 or y == 57) and x % plank_w == 6:
                _brass_rivet(cv, x, y)


def _brick_patch(cv, x0, y0, x1, y1, ramp_name="oak", base_step=5, seed=0):
    bw, bh = 12, 6
    for y in range(y0, y1):
        row = (y - y0) // bh
        for x in range(x0, x1):
            ox = (bw // 2) if row % 2 else 0
            lx = (x - x0 + ox) % bw
            ly = (y - y0) % bh
            if ly == 0 or lx == 0:
                cv.px(x, y, ramp("linen", 2))
            else:
                s = base_step + (hash2((x + ox) // bw, row, seed) % 3) - 1
                if hash2(x, y, seed + 3) < 30:
                    s -= 1
                cv.px(x, y, ramp(ramp_name, clamp(s, 1, 10)))


# ---------------------------------------------------------------------------
# Wall textures (12)
# ---------------------------------------------------------------------------

def tex_workshop_plaster():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            n = hash2(x, y, 701)
            s = 7 + (1 if n > 210 else (-1 if n < 44 else 0))
            if hash2(x // 2, y // 2, 703) < 22:
                s -= 1
            cv.px(x, y, ramp("linen", clamp(s, 3, 11)))
    # exposed plaster patch showing brickwork
    _brick_patch(cv, 38, 10, 60, 34, "oak", 5, 705)
    cv.outline(INK)
    for x in range(36, 62):
        cv.px(x, 8, ramp("loom_bone", 10))
        cv.px(x, 9, ramp("loom_bone", 4))
    # hairline cracks
    cv.line(8, 4, 14, 18, ramp("soot", 4))
    cv.line(14, 18, 11, 30, ramp("soot", 4))
    cv.line(14, 18, 21, 22, ramp("soot", 3))
    cv.line(50, 44, 57, 56, ramp("soot", 4))
    cv.line(48, 8, 46, 16, ramp("soot", 3))
    # damp stain dither bottom-left
    for y in range(44, 60):
        for x in range(4, 26):
            if hash2(x, y, 707) < (y - 42) * 5:
                cv.px(x, y, ramp("patina", 3))
    # timber skirting and peg rail at the top
    cv.rect(0, 58, 63, 63, ramp("oak", 3))
    cv.hline(0, 63, 58, ramp("oak", 7))
    cv.hline(0, 63, 59, ramp("oak", 5))
    cv.hline(0, 63, 57, ramp("soot", 2))
    for x in range(6, 64, 16):
        _brass_rivet(cv, x, 61)
    cv.rect(0, 0, 63, 2, ramp("oak", 4))
    cv.hline(0, 63, 2, ramp("oak", 2))
    for x in range(10, 64, 18):
        cv.rect(x, 3, x + 1, 6, ramp("brass", 7))
        cv.px(x, 3, ramp("brass", 12))
        cv.px(x + 1, 6, ramp("soot", 2))
    return cv


def tex_timber():
    cv = Canvas(T, T)
    _planks_vertical(cv, "oak", 6, plank_w=16, seed=711)
    # grain streaks and knots
    for i in range(9):
        x = 4 + i * 7
        y0 = (i * 13) % 40
        for y in range(y0, y0 + 16):
            xx = x + int(math.sin((y + i * 5) * 0.35) * 1.2)
            if 0 <= xx < T:
                cv.px(xx, y % T, ramp("oak", 3 if hash2(xx, y, 713) < 128 else 9))
    for kx, ky in ((10, 20), (37, 44), (53, 12)):
        cv.ellipse_fill(kx, ky, 2.4, 3.2, ramp("oak", 2))
        cv.ellipse_outline(kx, ky, 3.4, 4.2, ramp("oak", 8), thickness=1)
        cv.px(kx, ky, ramp("soot", 2))
    # heavy cross beam with iron strap
    cv.rect(0, 29, 63, 35, ramp("oak", 5))
    cv.hline(0, 63, 29, ramp("oak", 9))
    cv.hline(0, 63, 35, ramp("soot", 2))
    cv.rect(0, 30, 63, 31, ramp("oak", 7))
    cv.rect(26, 28, 38, 36, ramp("spindle", 4))
    cv.frame(26, 28, 38, 36, ramp("soot", 1))
    for bx in (27, 37):
        _rivet(cv, bx, 30)
        _rivet(cv, bx, 34)
    # saw marks near edges
    for y in range(T):
        if y % 9 == 0:
            cv.px(0, y, ramp("soot", 1))
            cv.px(63, y, ramp("soot", 1))
    return cv


def tex_brass_plate():
    cv = Canvas(T, T)
    cv.rect(0, 0, 63, 63, ramp("brass", 6))
    # brushed vertical highlights
    for x in range(T):
        t = 0.5 + 0.5 * math.sin((x + 4) * 0.22)
        for y in range(T):
            n = hash2(x, y, 721)
            s = 5 + int(t * 2.4) + (0 if 50 < n < 210 else (-1 if n <= 50 else 1))
            if (y + x // 8) % 17 == 0 and n > 120:
                s += 1
            cv.px(x, y, ramp("brass", clamp(s, 2, 11)))
    # four riveted plates
    for py in (0, 32):
        for px in (0, 32):
            cv.frame(px, py, px + 31, py + 31, ramp("brass", 2))
            cv.hline(px + 1, px + 30, py + 1, ramp("brass", 10))
            cv.vline(px + 1, py + 1, py + 30, ramp("brass", 9))
            for rx, ry in ((px + 4, py + 4), (px + 27, py + 4), (px + 4, py + 27), (px + 27, py + 27)):
                _brass_rivet(cv, rx, ry)
    # central stamped gear with warp chevrons
    _gear_ring(cv, 32, 32, 15, 10, "brass", 11, hole=3)
    cv.ellipse_fill(32, 32, 3, 3, ramp("soot", 2))
    cv.ellipse_outline(32, 32, 3, 3, ramp("brass", 13), thickness=1)
    for i in range(4):
        ang = math.radians(45 + i * 90)
        cv.line(32 + math.cos(ang) * 6, 32 + math.sin(ang) * 6,
                32 + math.cos(ang) * 12, 32 + math.sin(ang) * 12, ramp("brass", 13))
    # patina tarnish streaks and drips
    for i, x in enumerate((9, 18, 45, 54)):
        ln = 7 + (i * 5) % 9
        for k in range(ln):
            y = 20 + k + (i * 7) % 10
            if y < T:
                cv.px(x, y, ramp("patina", 5 if k % 3 else 6))
                if k % 2 == 0:
                    cv.px(x + 1, y, ramp("patina", 3))
    # edge bolts
    for y in (10, 22, 42, 54):
        _rivet(cv, 1, y)
        _rivet(cv, 61, y)
    return cv


def tex_loom_frame():
    cv = Canvas(T, T)
    cv.rect(0, 0, 63, 63, ramp("indigo", 2))
    # deep well behind the warp
    for y in range(8, 56):
        for x in range(T):
            if hash2(x, y, 731) < 40:
                cv.px(x, y, ramp("indigo", 1))
    # top and bottom oak beams with brass end caps
    for y in list(range(0, 8)) + list(range(56, 64)):
        for x in range(T):
            s = 5 if y in (1, 57) else (3 if y in (6, 62) else 4)
            if hash2(x, y, 733) < 30:
                s -= 1
            cv.px(x, y, ramp("oak", clamp(s, 1, 10)))
    cv.hline(0, 63, 0, ramp("oak", 8))
    cv.hline(0, 63, 7, ramp("soot", 2))
    cv.hline(0, 63, 56, ramp("oak", 9))
    cv.hline(0, 63, 63, ramp("soot", 2))
    for x in range(6, 64, 12):
        _brass_rivet(cv, x, 3)
        _brass_rivet(cv, x, 59)
    # warp threads with tension weights
    for i, x in enumerate(range(4, 64, 4)):
        base = "loom_bone" if i % 3 else "gold"
        for y in range(8, 56):
            sag = int(round(math.sin(y * 0.11 + i) * 0.8))
            cv.px(x + sag, y, ramp(base, 8 if y % 5 else 10))
            cv.px(x + sag + 1, y, ramp("indigo", 4))
    # heddle comb crossbar
    cv.rect(0, 25, 63, 29, ramp("brass", 5))
    cv.hline(0, 63, 25, ramp("brass", 10))
    cv.hline(0, 63, 29, ramp("soot", 2))
    for x in range(3, 64, 6):
        cv.px(x, 27, ramp("brass", 13))
        cv.px(x, 26, ramp("soot", 2))
    # hanging tension weights
    for x in range(8, 60, 14):
        cv.rect(x, 44, x + 4, 53, ramp("brass", 6))
        cv.vline(x, 44, 53, ramp("brass", 11))
        cv.vline(x + 4, 44, 53, ramp("soot", 2))
        cv.hline(x, x + 4, 53, ramp("soot", 2))
        cv.vline(x + 2, 39, 43, ramp("loom_bone", 7))
    return cv


def tex_axle():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            s = 2 + (hash2(x, y, 741) % 3)
            if (x + y) % 16 == 0:
                s += 1
            cv.px(x, y, ramp("indigo", clamp(s, 1, 6)))
    # oak mounting frame at left/right
    for x in list(range(0, 10)) + list(range(54, 64)):
        for y in range(T):
            s = 4 + (hash2(x, y, 743) % 3) - 1
            cv.px(x, y, ramp("oak", clamp(s, 1, 9)))
        cv.vline(x, 0, 63, ramp("oak", 2) if x in (0, 54) else ramp("oak", 5))
    # horizontal steel axle
    for y in range(29, 38):
        for x in range(T):
            t = (y - 29) / 8.0
            s = int(round(11 - abs(t - 0.32) * 13))
            if hash2(x, y, 745) < 26:
                s -= 1
            cv.px(x, y, ramp("spindle", clamp(s, 2, 14)))
    cv.hline(0, 63, 28, ramp("soot", 1))
    cv.hline(0, 63, 38, ramp("soot", 1))
    # bearing collars at both mounts
    for bx in (7, 50):
        cv.rect(bx, 26, bx + 7, 41, ramp("brass", 5))
        cv.frame(bx, 26, bx + 7, 41, ramp("brass", 2))
        cv.vline(bx + 1, 27, 40, ramp("brass", 10))
        _brass_rivet(cv, bx + 2, 28)
        _brass_rivet(cv, bx + 5, 28)
        _brass_rivet(cv, bx + 2, 39)
        _brass_rivet(cv, bx + 5, 39)
    # brass drive gear at the centre with warp-grid hub
    _gear_ring(cv, 32, 33, 13, 12, "brass", 9, hole=4)
    cv.ellipse_fill(32, 33, 4, 4, ramp("soot", 2))
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        cv.line(32 + math.cos(a) * 6, 33 + math.sin(a) * 6,
                32 + math.cos(a) * 10, 33 + math.sin(a) * 10, ramp("brass", 12))
    cv.rect(31, 32, 33, 34, ramp("brass", 13))
    # oil drips and grease sheen
    for x in (20, 26, 42):
        for k in range(6 + x % 5):
            cv.px(x, 40 + k, ramp("soot", 3 if k < 3 else 2))
    return cv


def tex_blueprint_panel():
    cv = Canvas(T, T)
    # oak frame with brass corner pins
    cv.rect(0, 0, 63, 63, ramp("oak", 3))
    cv.hline(0, 63, 0, ramp("oak", 7))
    cv.vline(0, 0, 63, ramp("oak", 7))
    cv.hline(0, 63, 63, ramp("oak", 1))
    cv.vline(63, 0, 63, ramp("oak", 1))
    for x, y in ((2, 2), (60, 2), (2, 60), (60, 60)):
        _brass_rivet(cv, x, y)
    # indigo blueprint field
    cv.rect(3, 3, 60, 60, ramp("indigo", 3))
    for y in range(3, 61):
        for x in range(3, 61):
            if x % 8 == 0 or y % 8 == 0:
                cv.px(x, y, ramp("indigo", 5))
            elif hash2(x, y, 751) < 24:
                cv.px(x, y, ramp("indigo", 2))
    # cream schematic: warp grid and clock gear
    line = ramp("loom_bone", 11)
    dim = ramp("loom_bone", 7)
    cv.frame(8, 8, 55, 55, dim)
    cv.line(8, 32, 55, 32, dim)
    cv.line(32, 8, 32, 55, dim)
    for i in range(4):
        for j in range(4):
            cv.frame(10 + i * 11, 10 + j * 11, 18 + i * 11, 18 + j * 11, dim if (i + j) % 2 else line)
    _gear_ring(cv, 32, 32, 11, 10, "loom_bone", 11, hole=2)
    cv.ellipse_outline(32, 32, 5, 5, line, thickness=1)
    # dimension marks and crosshair ticks
    for x in (8, 20, 44, 56):
        cv.px(x, 6, line)
        cv.px(x, 57, line)
    for y in (8, 20, 44, 56):
        cv.px(6, y, line)
        cv.px(57, y, line)
    cv.line(12, 48, 22, 48, line)
    cv.line(12, 46, 12, 50, line)
    cv.line(22, 46, 22, 50, line)
    cv.line(42, 14, 52, 14, line)
    cv.line(42, 12, 42, 16, line)
    cv.line(52, 12, 52, 16, line)
    # paper fold highlight
    cv.line(52, 3, 60, 14, ramp("indigo", 6))
    cv.line(3, 49, 14, 60, ramp("indigo", 6))
    return cv


def tex_gantry_grate():
    cv = Canvas(T, T)
    cv.rect(0, 0, 63, 63, ramp("soot", 1))
    # deep pit dither behind the grating
    for y in range(4, 60):
        for x in range(T):
            if hash2(x, y, 761) < 30:
                cv.px(x, y, ramp("indigo", 2))
    # diagonal mesh
    for y in range(4, 60):
        for x in range(T):
            if (x + y) % 8 == 0 or (x - y) % 8 == 0:
                cv.px(x, y, ramp("spindle", 4 if (x + y) % 8 == 0 else 3))
    # vertical load bars
    for x in range(4, 64, 10):
        cv.vline(x, 4, 59, ramp("spindle", 7))
        cv.vline(x + 1, 4, 59, ramp("spindle", 4))
        cv.px(x, 10, ramp("spindle", 12))
        cv.px(x + 1, 50, ramp("spindle", 9))
    # horizontal catwalk plates top and bottom
    for y in list(range(0, 6)) + list(range(58, 64)):
        for x in range(T):
            s = 5 if y in (0, 58) else 3
            if hash2(x, y, 763) < 32:
                s -= 1
            cv.px(x, y, ramp("spindle", clamp(s, 1, 11)))
    cv.hline(0, 63, 1, ramp("spindle", 10))
    cv.hline(0, 63, 5, ramp("soot", 2))
    cv.hline(0, 63, 59, ramp("spindle", 10))
    cv.hline(0, 63, 63, ramp("soot", 2))
    for x in range(5, 64, 11):
        cv.rect(x, 2, x + 1, 3, ramp("brass", 8))
        cv.rect(x, 60, x + 1, 61, ramp("brass", 8))
    # rust and oil wear
    for i in range(14):
        x = (i * 17 + 5) % T
        y = (i * 11 + 9) % 50 + 6
        cv.px(x, y, ramp("brass", 4))
        cv.px(x + 1, y, ramp("brass", 3))
    return cv


def tex_glass():
    cv = Canvas(T, T)
    # oak mullion frame
    cv.rect(0, 0, 63, 63, ramp("oak", 3))
    cv.frame(0, 0, 63, 63, ramp("oak", 1))
    cv.vline(1, 1, 62, ramp("oak", 7))
    cv.hline(1, 62, 1, ramp("oak", 7))
    panes_x = [(4, 18), (23, 40), (45, 59)]
    panes_y = [(4, 18), (23, 40), (45, 59)]
    for (x0, x1) in panes_x:
        for (y0, y1) in panes_y:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    u = (x - x0) / max(1, x1 - x0)
                    v = (y - y0) / max(1, y1 - y0)
                    base = 3 + int((1.0 - (u * 0.4 + v * 0.6)) * 4)
                    if hash2(x, y, 771) < 26:
                        base += 1
                    idx = ramp("indigo", clamp(base, 2, 8))
                    # diagonal reflected light streaks
                    if abs((x - x0) - (y - y0) * 1.4) < 1.6 or abs((x - x0) - (y - y0) * 1.4 - 6) < 1.0:
                        idx = ramp("mist", clamp(6 + int((1 - u) * 4), 3, 11))
                    cv.px(x, y, idx)
            cv.frame(x0 - 1, y0 - 1, x1 + 1, y1 + 1, ramp("oak", 2))
            cv.hline(x0, x1, y0 - 1, ramp("oak", 8))
    # candle glow in the centre pane
    _glow_halo(cv, 32, 32, 13, "candle", 12)
    for y in range(24, 40):
        for x in range(24, 40):
            d = math.hypot(x - 32, y - 32)
            if d < 7:
                if hash2(x, y, 773) < (7 - d) * 16:
                    cv.px(x, y, ramp("candle", clamp(int(12 - d * 0.8), 4, 13)))
    # dust and glints
    for i in range(12):
        x = (i * 13 + 7) % 58 + 3
        y = (i * 19 + 4) % 58 + 3
        cv.px(x, y, ramp("mist", 13 if i % 3 == 0 else 8))
    return cv


def tex_lamp_housing():
    cv = Canvas(T, T)
    # indigo panelled backing with oak rail
    for y in range(T):
        for x in range(T):
            s = 2 + (hash2(x, y, 781) % 2)
            if x % 16 == 0:
                s += 1
            cv.px(x, y, ramp("indigo", clamp(s, 1, 5)))
    cv.rect(0, 0, 63, 4, ramp("oak", 4))
    cv.hline(0, 63, 4, ramp("soot", 2))
    cv.rect(0, 58, 63, 63, ramp("oak", 3))
    cv.hline(0, 63, 58, ramp("oak", 7))
    # warm halo behind the lantern
    _glow_halo(cv, 32, 32, 28, "candle", 10)
    # brass wall bracket and cap
    cv.rect(28, 4, 36, 15, ramp("brass", 5))
    cv.vline(28, 4, 15, ramp("brass", 10))
    cv.vline(36, 4, 15, ramp("soot", 2))
    cv.rect(22, 13, 42, 17, ramp("brass", 7))
    cv.hline(22, 42, 13, ramp("brass", 12))
    cv.hline(22, 42, 17, ramp("brass", 2))
    # lantern housing body
    cv.rect(20, 18, 44, 48, ramp("brass", 5))
    cv.frame(20, 18, 44, 48, ramp("brass", 2))
    cv.hline(22, 42, 19, ramp("brass", 11))
    cv.vline(21, 20, 46, ramp("brass", 9))
    # amber glass panes with cage bars
    for (x0, x1) in ((23, 30), (33, 41)):
        for y in range(21, 45):
            for x in range(x0, x1 + 1):
                d = math.hypot(x - 32, y - 33)
                s = int(12 - d * 0.18)
                if hash2(x, y, 783) < 40:
                    s -= 1
                cv.px(x, y, ramp("candle", clamp(s, 5, 14)))
    for x in (32,):
        cv.vline(x, 20, 46, ramp("brass", 4))
        cv.vline(x + 1, 20, 46, ramp("brass", 8))
    for y in (27, 38):
        cv.hline(22, 42, y, ramp("brass", 4))
        cv.hline(22, 42, y + 1, ramp("brass", 10))
    # bright flame core
    cv.ellipse_fill(32, 32, 3, 5, ramp("candle", 14))
    cv.ellipse_fill(32, 33, 1.6, 3, WHITE)
    # base plate and vent slots
    cv.rect(18, 46, 46, 51, ramp("brass", 4))
    cv.hline(18, 46, 46, ramp("brass", 11))
    cv.hline(18, 46, 51, ramp("soot", 2))
    for x in range(22, 44, 4):
        cv.vline(x, 48, 50, ramp("soot", 2))
    for x, y in ((22, 22), (42, 22), (22, 44), (42, 44)):
        _brass_rivet(cv, x, y)
    return cv


def tex_curtain():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            # vertical drape folds
            fold = math.sin(x * (2 * math.pi / 16.0)) * 0.5 + 0.5
            fold2 = math.sin((x + 5) * (2 * math.pi / 8.0) + y * 0.08) * 0.5 + 0.5
            s = 3 + fold * 4.5 + fold2 * 1.2
            if y < 20 or y > 45:
                base = "indigo"
                s += 1
            else:
                base = "rose"
                s += 1.5
            n = hash2(x, y, 791)
            if n < 34:
                s -= 1
            elif n > 222:
                s += 1
            cv.px(x, y, ramp(base, clamp(int(round(s)), 1, 12)))
    # woven gold trim bands
    for y in (19, 20, 45, 46):
        for x in range(T):
            cv.px(x, y, ramp("gold", 8 if (x // 2) % 2 == 0 else 5))
    for y in (18, 47):
        cv.hline(0, 63, y, ramp("gold", 3))
    # tie-back rope across the middle
    for x in range(T):
        yy = int(round(32 + math.sin(x * 0.19) * 1.4))
        cv.px(x, yy, ramp("gold", 10))
        cv.px(x, yy + 1, ramp("gold", 6))
        cv.px(x, yy + 2, ramp("gold", 3))
        if x % 6 == 0:
            cv.px(x, yy, ramp("brass", 13))
    # hem shadow
    cv.rect(0, 60, 63, 63, ramp("indigo", 1))
    cv.hline(0, 63, 59, ramp("gold", 4))
    return cv


def tex_warp_thread():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            cv.px(x, y, ramp("indigo", 2 + (hash2(x, y, 801) % 2)))
    # top/bottom oak beams
    for y in list(range(0, 6)) + list(range(58, 64)):
        for x in range(T):
            s = 5 if y in (1, 59) else 3
            if hash2(x, y, 803) < 30:
                s -= 1
            cv.px(x, y, ramp("oak", clamp(s, 1, 9)))
    cv.hline(0, 63, 6, ramp("soot", 2))
    cv.hline(0, 63, 57, ramp("soot", 2))
    for x in range(6, 64, 12):
        _brass_rivet(cv, x, 2)
        _brass_rivet(cv, x, 61)
    # dense warp threads (alternating bone and gold) with rare violet tracer
    for i, x in enumerate(range(2, 64, 3)):
        base = ("loom_bone", "gold", "loom_bone", "rose")[i % 4]
        for y in range(6, 58):
            sway = int(round(math.sin(y * 0.17 + i * 1.3) * 0.7))
            if y % 13 == 0 and i % 5 == 0:
                continue
            cv.px(x + sway, y, ramp(base, 9 if (y + i) % 4 else 12))
            cv.px(x + sway + 1, y, ramp("indigo", 4))
    # brass heddle bar across the upper third
    cv.rect(0, 18, 63, 22, ramp("brass", 5))
    cv.hline(0, 63, 18, ramp("brass", 11))
    cv.hline(0, 63, 22, ramp("soot", 2))
    for x in range(2, 64, 3):
        cv.px(x, 20, ramp("soot", 2))
    # hanging weights
    for x in range(6, 60, 12):
        cv.rect(x, 46, x + 4, 55, ramp("spindle", 5))
        cv.vline(x, 46, 55, ramp("spindle", 10))
        cv.vline(x + 4, 46, 55, ramp("soot", 2))
        cv.hline(x + 1, x + 3, 47, ramp("brass", 9))
    return cv


def tex_weft_rack():
    cv = Canvas(T, T)
    # indigo back wall
    for y in range(T):
        for x in range(T):
            cv.px(x, y, ramp("indigo", 2 + (hash2(x, y, 811) % 2)))
    # oak side supports and shelves
    for x in list(range(0, 5)) + list(range(59, 64)):
        for y in range(T):
            s = 4 + (hash2(x, y, 813) % 2)
            cv.px(x, y, ramp("oak", clamp(s, 1, 9)))
        cv.vline(x, 0, 63, ramp("oak", 7) if x in (1, 60) else ramp("oak", 2))
    for sy in (22, 46):
        cv.rect(0, sy, 63, sy + 5, ramp("oak", 5))
        cv.hline(0, 63, sy, ramp("oak", 10))
        cv.hline(0, 63, sy + 1, ramp("oak", 7))
        cv.hline(0, 63, sy + 5, ramp("soot", 2))
        for x in range(7, 60, 13):
            _brass_rivet(cv, x, sy + 3)
    # spools resting on the shelves (two rows)
    spool_colors = ["indigo", "rose", "sage", "gold", "wool_red", "patina"]
    for row, shelf_y in enumerate((22, 46)):
        for i, x in enumerate(range(10, 58, 12)):
            rname = spool_colors[(i + row * 2) % len(spool_colors)]
            cx = x + 2
            cy = shelf_y - 7
            cv.shaded_ellipse(cx, cy, 5.0, 7.0, rname, smin=3, smax=12, light=(-0.5, -0.7, 0.5), dither=True)
            # thread bands
            for k in range(-4, 5, 2):
                cv.hline(cx - 4, cx + 4, cy + k, ramp(rname, 12 if k % 4 == 0 else 6))
            # brass end caps and spindle
            cv.rect(cx - 3, cy - 9, cx + 3, cy - 8, ramp("brass", 8))
            cv.rect(cx - 3, cy + 8, cx + 3, cy + 9, ramp("brass", 5))
            cv.vline(cx, cy - 10, cy + 10, ramp("oak", 4))
            cv.px(cx - 1, cy - 8, ramp("oak", 9))
            cv.px(cx - 2, cy - 5, ramp(rname, 14))
            # loose thread end to the shelf
            cv.line(cx + 4, cy + 4, cx + 5, shelf_y - 1, ramp(rname, 8))
    # cross rail near the top with hanging thread ends
    cv.rect(0, 4, 63, 8, ramp("oak", 4))
    cv.hline(0, 63, 4, ramp("oak", 9))
    cv.hline(0, 63, 8, ramp("soot", 2))
    for i, x in enumerate(range(8, 60, 10)):
        cv.vline(x, 9, 9 + (i % 3) * 3, ramp("loom_bone", 8))
    return cv


WALL_TEXTURES = {
    "wall_workshop_plaster.png": tex_workshop_plaster,
    "wall_timber.png": tex_timber,
    "wall_brass_plate.png": tex_brass_plate,
    "wall_loom_frame.png": tex_loom_frame,
    "wall_axle.png": tex_axle,
    "wall_blueprint_panel.png": tex_blueprint_panel,
    "wall_gantry_grate.png": tex_gantry_grate,
    "wall_glass.png": tex_glass,
    "wall_lamp_housing.png": tex_lamp_housing,
    "wall_curtain.png": tex_curtain,
    "wall_warp_thread.png": tex_warp_thread,
    "wall_weft_rack.png": tex_weft_rack,
}

WALL_DESC = {
    "wall_workshop_plaster": "Workshop lime-plaster wall: exposed brick patch, hairline cracks, damp patina stain, timber skirting and peg rail.",
    "wall_timber": "Vertical oak timber boards with grain, knots, iron cross beam and riveted strap.",
    "wall_brass_plate": "Riveted brass plates with a stamped gear-and-warp medallion, brushed highlights and patina drips.",
    "wall_loom_frame": "Oak loom frame with warp threads, brass heddle comb crossbar and hanging tension weights.",
    "wall_axle": "Line-shaft axle with steel shaft, brass bearing collars, central drive gear and oil drips.",
    "wall_blueprint_panel": "Indigo blueprint panel in an oak frame: cream warp-grid schematic, gear drawing and dimension marks.",
    "wall_gantry_grate": "Iron catwalk grating over a dark pit: diagonal mesh, load bars, riveted plates and brass pins.",
    "wall_glass": "Leaded mill window: indigo panes with mist reflections and a warm candle-lit centre pane.",
    "wall_lamp_housing": "Brass wall lantern with amber glass panes, caged bars, flame core and warm halo on an indigo wall.",
    "wall_curtain": "Heavy wool curtain with indigo and rose folds, woven gold trim bands and a braided tie-back.",
    "wall_warp_thread": "Loom warp wall variant: dense bone, gold and rose threads between oak beams with a brass heddle bar.",
    "wall_weft_rack": "Loom weft rack variant: oak shelves lined with dyed thread spools and brass end caps.",
}


# ---------------------------------------------------------------------------
# Gate / door textures (4)
# ---------------------------------------------------------------------------

def tex_door_gate_brass():
    cv = Canvas(64, 64)
    cv.rect(0, 0, 63, 63, ramp("brass", 5))
    # outer frame
    cv.frame(0, 0, 63, 63, ramp("soot", 2))
    cv.frame(1, 1, 62, 62, ramp("brass", 9))
    cv.frame(3, 3, 60, 60, ramp("brass", 3))
    # two sliding leaves with vertical slats
    for x in range(5, 59):
        for y in range(5, 59):
            s = 6 + int(1.5 * math.sin(x * 0.4))
            if x % 6 == 0:
                s -= 3
            elif x % 6 == 1:
                s += 2
            if hash2(x, y, 821) < 26:
                s -= 1
            cv.px(x, y, ramp("brass", clamp(s, 2, 11)))
    # centre seam with warp chevrons
    cv.vline(31, 5, 58, ramp("soot", 1))
    cv.vline(32, 5, 58, ramp("brass", 11))
    for cy in range(12, 56, 12):
        for k in range(4):
            cv.px(31 - k, cy + k, ramp("brass", 13))
            cv.px(32 + k, cy + k, ramp("brass", 13))
    # crest gear at the top centre
    _gear_ring(cv, 32, 16, 7, 8, "brass", 12, hole=2)
    # key escutcheon and slot
    cv.rect(27, 34, 37, 46, ramp("spindle", 5))
    cv.frame(27, 34, 37, 46, ramp("brass", 11))
    cv.rect(31, 38, 32, 43, ramp("soot", 1))
    cv.px(31, 37, ramp("spindle", 12))
    cv.px(32, 37, ramp("spindle", 12))
    # kick plate and rivets
    cv.rect(5, 51, 58, 58, ramp("brass", 3))
    cv.hline(5, 58, 51, ramp("brass", 9))
    for x in range(8, 58, 7):
        _brass_rivet(cv, x, 54)
    for x, y in ((5, 5), (58, 5), (5, 58), (58, 58)):
        _brass_rivet(cv, x, y)
    return cv


def tex_door_gate_iron():
    cv = Canvas(64, 64)
    # dark passage behind the bars
    for y in range(T):
        for x in range(T):
            s = 1 + (hash2(x, y, 831) % 3)
            if 18 < y < 46 and 18 < x < 46:
                s += 1
            cv.px(x, y, ramp("indigo", clamp(s, 1, 5)))
    # door frame
    cv.frame(0, 0, 63, 63, ramp("spindle", 2))
    cv.frame(1, 1, 62, 62, ramp("spindle", 7))
    cv.frame(4, 4, 59, 59, ramp("spindle", 3))
    # vertical bars with collars and spear tips
    for x in (10, 20, 31, 42, 52):
        cv.vline(x, 4, 58, ramp("spindle", 5))
        cv.vline(x + 1, 4, 58, ramp("spindle", 10))
        cv.vline(x + 2, 4, 58, ramp("spindle", 3))
        cv.vline(x + 3, 4, 58, ramp("soot", 1))
        for y in (8, 24, 40, 54):
            cv.rect(x - 1, y, x + 4, y + 2, ramp("brass", 6))
            cv.px(x + 1, y, ramp("brass", 12))
        # spear tip
        cv.px(x, 59, ramp("spindle", 9))
        cv.px(x + 1, 59, ramp("spindle", 12))
        cv.px(x + 2, 59, ramp("spindle", 8))
        cv.px(x + 1, 60, ramp("spindle", 10))
    # horizontal crossbars
    for y in (14, 34, 48):
        cv.rect(4, y, 59, y + 3, ramp("spindle", 4))
        cv.hline(4, 59, y, ramp("spindle", 9))
        cv.hline(4, 59, y + 3, ramp("soot", 1))
    # brass lock box on the centre crossbar
    cv.rect(25, 28, 38, 42, ramp("brass", 5))
    cv.frame(25, 28, 38, 42, ramp("brass", 11))
    cv.ellipse_fill(31.5, 33, 2.2, 2.2, ramp("soot", 1))
    cv.rect(31, 34, 32, 39, ramp("soot", 1))
    cv.px(26, 29, ramp("brass", 14))
    cv.px(37, 41, ramp("brass", 2))
    for x, y in ((6, 6), (56, 6), (6, 57), (56, 57)):
        _brass_rivet(cv, x, y)
    return cv


def tex_door_shutter_loom():
    cv = Canvas(64, 64)
    cv.rect(0, 0, 63, 63, ramp("oak", 4))
    cv.frame(0, 0, 63, 63, ramp("oak", 1))
    cv.frame(1, 1, 62, 62, ramp("oak", 8))
    # horizontal boards
    for y in range(4, 60):
        board = (y - 4) // 8
        ly = (y - 4) % 8
        if ly == 0:
            cv.hline(2, 61, y, ramp("soot", 2))
        elif ly == 1:
            cv.hline(2, 61, y, ramp("oak", 9))
        elif ly == 7:
            cv.hline(2, 61, y, ramp("oak", 2))
        else:
            for x in range(2, 62):
                s = 5 + (hash2(x, y, 841 + board) % 3) - 1
                if (x * 3 + y * 7) % 29 == 0:
                    s -= 1
                cv.px(x, y, ramp("oak", clamp(s, 2, 9)))
    # diagonal brass braces
    cv.line(6, 56, 56, 8, ramp("brass", 5), width=2)
    cv.line(8, 57, 58, 9, ramp("brass", 9))
    cv.line(8, 10, 56, 56, ramp("brass", 4), width=2)
    cv.line(9, 9, 57, 55, ramp("brass", 8))
    # round amber peek window at the top centre
    cv.ellipse_fill(32, 18, 8, 8, ramp("brass", 5))
    cv.ellipse_outline(32, 18, 9, 9, ramp("brass", 11), thickness=1)
    cv.ellipse_fill(32, 18, 5.5, 5.5, ramp("candle", 10))
    cv.ellipse_fill(32, 17, 3, 3.5, ramp("candle", 14))
    cv.px(30, 15, WHITE)
    cv.vline(32, 12, 24, ramp("brass", 4))
    cv.hline(26, 38, 18, ramp("brass", 4))
    # iron hinges and pull ring
    for hy in (12, 44):
        cv.rect(1, hy, 10, hy + 7, ramp("spindle", 4))
        cv.hline(1, 10, hy, ramp("spindle", 9))
        cv.hline(1, 10, hy + 7, ramp("soot", 1))
        for x in (3, 7):
            _rivet(cv, x, hy + 3)
    cv.ellipse_outline(49, 36, 4.5, 4.5, ramp("brass", 11), thickness=1)
    cv.ellipse_outline(49, 36, 2.5, 2.5, ramp("brass", 6), thickness=1)
    cv.rect(47, 30, 50, 32, ramp("brass", 8))
    # latch plate
    cv.rect(42, 30, 56, 42, ramp("spindle", 4))
    cv.frame(42, 30, 56, 42, ramp("spindle", 9))
    cv.rect(54, 34, 58, 37, ramp("brass", 10))
    return cv


def tex_door_exit_loom():
    cv = Canvas(64, 64)
    cv.rect(0, 0, 63, 63, ramp("oak", 4))
    cv.frame(0, 0, 63, 63, ramp("soot", 1))
    cv.frame(1, 1, 62, 62, ramp("brass", 9))
    cv.frame(3, 3, 60, 60, ramp("brass", 3))
    # double oak leaves
    for x in range(4, 60):
        for y in range(4, 60):
            s = 4 + (hash2(x // 2, y, 851) % 2)
            if x % 14 == 0:
                s -= 2
            if (x * 5 + y * 3) % 31 == 0:
                s -= 1
            cv.px(x, y, ramp("oak", clamp(s, 1, 9)))
    cv.vline(31, 4, 59, ramp("soot", 1))
    cv.vline(32, 4, 59, ramp("brass", 10))
    # big lantern window at the top
    _glow_halo(cv, 32, 19, 17, "candle", 11)
    cv.ellipse_fill(32, 19, 11, 11, ramp("brass", 5))
    cv.ellipse_outline(32, 19, 11, 11, ramp("brass", 12), thickness=1)
    cv.ellipse_fill(32, 19, 8, 8, ramp("candle", 11))
    cv.ellipse_fill(32, 19, 5, 5, ramp("candle", 14))
    cv.ellipse_fill(32, 20, 2.2, 3.4, WHITE)
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        cv.line(32 + math.cos(a) * 3, 19 + math.sin(a) * 3,
                32 + math.cos(a) * 10, 19 + math.sin(a) * 10, ramp("brass", 4))
    # golden warp/sunburst descending from the lantern
    for k in range(7):
        ang = math.radians(58 + k * 10.5)
        x0 = 32 + math.cos(ang) * 12
        y0 = 19 + math.sin(ang) * 12
        x1 = 32 + math.cos(ang) * 40
        y1 = 19 + math.sin(ang) * 40
        cv.line(x0, y0, min(57, x1), min(57, y1), ramp("gold", 8 + (k % 2) * 3))
        cv.line(min(57, x1) + 1, min(57, y1), min(57, x1) + 1, min(57, y1), ramp("gold", 4))
    # door rings
    for cx in (21, 43):
        cv.ellipse_outline(cx, 46, 4, 4, ramp("brass", 12), thickness=1)
        cv.ellipse_outline(cx, 46, 2, 2, ramp("brass", 6), thickness=1)
        cv.rect(cx - 2, 40, cx + 2, 42, ramp("brass", 8))
    # threshold plate with warp chevrons
    cv.rect(4, 55, 59, 59, ramp("spindle", 4))
    cv.hline(4, 59, 55, ramp("spindle", 10))
    cv.hline(4, 59, 59, ramp("soot", 2))
    for x in range(8, 56, 8):
        for k in range(3):
            cv.px(x + k, 57 - k, ramp("gold", 12))
            cv.px(x + 6 - k, 57 - k, ramp("gold", 8))
    # corner brass rivets
    for x, y in ((4, 4), (58, 4), (4, 58), (58, 58)):
        _brass_rivet(cv, x, y)
    return cv


DOOR_TEXTURES = {
    "door_gate_brass.png": tex_door_gate_brass,
    "door_gate_iron.png": tex_door_gate_iron,
    "door_shutter_loom.png": tex_door_shutter_loom,
    "door_exit_loom.png": tex_door_exit_loom,
}

DOOR_DESC = {
    "door_gate_brass": "Brass sliding gate: twin slatted leaves, gear crest, warp-chevron seam, escutcheon and riveted kick plate.",
    "door_gate_iron": "Iron portcullis gate: dark passage behind five collared bars with a brass lock box.",
    "door_shutter_loom": "Timber loft shutter: horizontal oak boards, diagonal brass braces, amber peek window, hinge plates and pull ring.",
    "door_exit_loom": "Loomheart exit door: oak double leaves, glowing lantern window, golden warp sunburst, brass rings and chevron threshold.",
}
