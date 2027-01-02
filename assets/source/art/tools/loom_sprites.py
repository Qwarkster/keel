"""Loombright sprites: mechanisms, tokens, the Great Loom, machines, FX,
UI icons and the Loombright emblem.

Original, deterministic pixel art drawn from scratch for Keel with the
Loombright 256-colour palette. Index 0 is the transparent key for every
sprite, icon and emblem. Loombright has no weapons, enemies, crosshairs or
damage overlays; the sets cover only mechanism, token, Loom, FX and HUD icon
needs.

Pure Python standard library; same inputs give byte-identical output.
"""

from __future__ import annotations

import math

from loom_artlib import (Canvas, WHITE, INK, CREAM, CANDLE, CANDLE_DIM, WARN, OK,
                         GOLD, ramp, hash2, BAYER4, clamp)

LIGHT = (-0.55, -0.75, 0.45)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _bevel(cv, x0, y0, x1, y1, rn="brass", fill=5, hi=10, lo=2):
    cv.rect(x0, y0, x1, y1, ramp(rn, fill))
    cv.hline(x0, x1, y0, ramp(rn, hi))
    cv.vline(x0, y0, y1, ramp(rn, hi))
    cv.hline(x0, x1, y1, ramp(rn, lo))
    cv.vline(x1, y0, y1, ramp(rn, lo))


def _rivet(cv, x, y, rn="brass"):
    cv.px(x, y, ramp(rn, 13))
    cv.px(x + 1, y + 1, ramp("soot", 2))
    cv.px(x + 1, y, ramp(rn, 7))
    cv.px(x, y + 1, ramp(rn, 4))


def _lamp(cv, cx, cy, state, r=1):
    """Small status lamp: state 0 off/dim, 1 warm lit, 2 ok/green lit."""
    if state == 0:
        cv.ellipse_fill(cx, cy, r + 1, r + 1, ramp("soot", 3))
        cv.ellipse_fill(cx, cy, r, r, ramp("wool_red", 5))
        cv.px(cx - 1, cy - 1, ramp("wool_red", 8))
    elif state == 1:
        cv.ellipse_fill(cx, cy, r + 1, r + 1, ramp("brass", 4))
        cv.ellipse_fill(cx, cy, r, r, ramp("candle", 12))
        cv.px(cx - 1, cy - 1, ramp("candle", 15))
        cv.px(cx, cy, WHITE)
    else:
        cv.ellipse_fill(cx, cy, r + 1, r + 1, ramp("brass", 4))
        cv.ellipse_fill(cx, cy, r, r, ramp("sage", 12))
        cv.px(cx - 1, cy - 1, ramp("sage", 15))
        cv.px(cx, cy, WHITE)


def _glow(cv, cx, cy, radius, rn="candle", peak=11, floor=2):
    for y in range(int(cy - radius), int(cy + radius) + 1):
        for x in range(int(cx - radius), int(cx + radius) + 1):
            d = math.hypot(x - cx, y - cy)
            if d > radius:
                continue
            t = 1.0 - d / radius
            if t * peak + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) > 1.4:
                cv.px(x, y, ramp(rn, clamp(int(round(t * peak)), floor, peak)))


def _glint(cv, x, y, rn="gold"):
    cv.px(x, y, WHITE)
    cv.px(x - 1, y, ramp(rn, 12))
    cv.px(x + 1, y, ramp(rn, 12))
    cv.px(x, y - 1, ramp(rn, 12))
    cv.px(x, y + 1, ramp(rn, 12))
    cv.px(x - 2, y, ramp(rn, 6))
    cv.px(x + 2, y, ramp(rn, 6))
    cv.px(x, y - 2, ramp(rn, 6))
    cv.px(x, y + 2, ramp(rn, 6))


def _spark(cv, x, y, rn="candle"):
    cv.px(x, y, WHITE)
    cv.px(x - 1, y, ramp(rn, 11))
    cv.px(x + 1, y, ramp(rn, 11))
    cv.px(x, y - 1, ramp(rn, 11))
    cv.px(x, y + 1, ramp(rn, 11))


def _chevron(cv, cx, cy, color, half=3, thick=1):
    for k in range(half):
        for t in range(thick):
            cv.px(cx - k, cy - k + t, color)
            cv.px(cx + k, cy - k + t, color)
            cv.px(cx - k, cy + k - t, color)
            cv.px(cx + k, cy + k - t, color)


# ===========================================================================
# Mechanisms
# ===========================================================================

def mechanism_toggle(frame):
    cv = Canvas(32, 32)
    # oak backing pad and brass plate
    _bevel(cv, 9, 4, 23, 27, "brass", fill=4, hi=9, lo=2)
    cv.rect(11, 6, 21, 25, ramp("spindle", 3))
    cv.frame(11, 6, 21, 25, ramp("soot", 1))
    for x, y in ((10, 5), (22, 5), (10, 26), (22, 26)):
        _rivet(cv, x, y)
    # curved lever slot
    for k in range(9):
        ang = math.radians(200 + k * 17)
        cv.px(16 + round(math.cos(ang) * 7), 17 + round(math.sin(ang) * 7), ramp("soot", 1))
    # pivot boss
    cv.ellipse_fill(16, 17, 3, 3, ramp("brass", 8))
    cv.ellipse_fill(16, 17, 1.5, 1.5, ramp("soot", 2))
    cv.px(15, 16, ramp("brass", 13))
    if frame == 0:
        # lever down-left, red lamp
        cv.line(15, 18, 10, 24, ramp("spindle", 8), width=2)
        cv.ellipse_fill(10, 24, 2.6, 2.6, ramp("wool_red", 8))
        cv.px(9, 23, ramp("wool_red", 13))
        cv.px(10, 25, ramp("wool_red", 4))
        _lamp(cv, 16, 9, 0)
    else:
        # lever up-right, warm lit lamp
        cv.line(17, 16, 22, 9, ramp("spindle", 11), width=2)
        cv.ellipse_fill(22, 9, 2.6, 2.6, ramp("sage", 9))
        cv.px(21, 8, ramp("sage", 14))
        cv.px(22, 10, ramp("sage", 4))
        _lamp(cv, 16, 9, 2)
        _glow(cv, 22, 9, 5, "candle", 9)
    return cv


def mechanism_relay(frame):
    cv = Canvas(32, 32)
    # cable tails
    for i in range(4):
        cv.vline(9 + i * 5, 24, 30, ramp("indigo", 4 + (i % 2) * 2))
    # relay body on pedestal
    _bevel(cv, 5, 25, 26, 29, "oak", fill=3, hi=7, lo=1)
    _bevel(cv, 6, 11, 25, 26, "spindle", fill=3, hi=8, lo=1)
    cv.frame(8, 13, 23, 24, ramp("soot", 1))
    # coil windings: brightness follows state
    coil_steps = [(3, 2), (7, 5), (11, 8)][frame]
    for ci, y in enumerate((14, 17, 20, 23)):
        for x in range(9, 23):
            s = coil_steps[0] if (x + ci) % 2 == 0 else coil_steps[1]
            cv.px(x, y, ramp("brass", clamp(s, 1, 13)))
        cv.hline(9, 22, y + 1, ramp("soot", 1))
    # terminal posts
    for x in (8, 23):
        cv.rect(x, 8, x + 1, 12, ramp("brass", 6))
        cv.px(x, 8, ramp("brass", 13))
    # top lamp and state cues
    cv.rect(14, 7, 18, 11, ramp("spindle", 4))
    if frame == 0:
        _lamp(cv, 16, 6, 0, r=2)
    elif frame == 1:
        _lamp(cv, 16, 6, 1, r=2)
        _glow(cv, 16, 6, 6, "candle", 9)
        cv.px(10, 16, ramp("candle", 12))
        cv.px(19, 19, ramp("candle", 11))
    else:
        _lamp(cv, 16, 6, 1, r=2)
        # powered: bright core, upward power chevrons and halo
        _glow(cv, 16, 12, 15, "candle", 10)
        for y in (15, 18, 21):
            _chevron(cv, 16, y, ramp("gold", 13), half=3, thick=1)
        cv.px(11, 16, WHITE)
        cv.px(21, 19, WHITE)
        _spark(cv, 16, 4, "gold")
        _spark(cv, 25, 10, "gold")
    return cv


def mechanism_socket(frame):
    cv = Canvas(32, 32)
    # floor plate in slight perspective
    plate = [(3, 22), (16, 13), (29, 22), (29, 26), (16, 32), (3, 26)]
    cv.poly_fill([(3, 23), (16, 14), (29, 23), (29, 26), (16, 32), (3, 26)], ramp("spindle", 3))
    cv.poly_fill([(4, 22), (16, 14), (28, 22), (28, 25), (16, 30), (4, 25)], ramp("spindle", 5))
    cv.line(4, 22, 16, 14, ramp("spindle", 10))
    cv.line(16, 14, 28, 22, ramp("spindle", 9))
    cv.line(4, 25, 16, 30, ramp("soot", 1))
    cv.line(16, 30, 28, 25, ramp("soot", 1))
    # corner bolts
    for x, y in ((5, 22), (27, 22), (5, 25), (27, 25)):
        cv.px(x, y, ramp("brass", 11))
    # recess
    cv.poly_fill([(10, 22), (16, 18), (22, 22), (16, 26)], ramp("soot", 1))
    cv.line(10, 22, 16, 18, ramp("brass", 4))
    cv.line(16, 18, 22, 22, ramp("brass", 4))
    if frame == 0:
        # empty: warp chevron outline in the recess
        cv.line(12, 22, 16, 25, ramp("brass", 5))
        cv.line(16, 25, 20, 22, ramp("brass", 5))
        _chevron(cv, 16, 21, ramp("spindle", 7), half=2, thick=1)
    else:
        # pressed: brass pad seated with lit green ring
        cv.poly_fill([(11, 22), (16, 19), (21, 22), (16, 25)], ramp("brass", 9))
        cv.line(11, 22, 16, 19, ramp("brass", 14))
        cv.line(16, 19, 21, 22, ramp("brass", 12))
        cv.line(12, 22, 16, 24, ramp("soot", 1))
        cv.line(16, 24, 20, 22, ramp("soot", 1))
        _chevron(cv, 16, 22, ramp("sage", 12), half=2, thick=1)
        cv.px(16, 21, WHITE)
        _glow(cv, 16, 22, 9, "sage", 7)
    return cv


def mechanism_shuttle(frame):
    cv = Canvas(32, 32)
    # solid wrapped shuttle block: brass capped ends, cloth middle
    body = [(5, 12), (26, 12), (28, 15), (28, 24), (26, 27), (5, 27), (3, 24), (3, 15)]
    cv.poly_fill(body, ramp("linen", 6))
    # cloth wrap with warp bands
    for y in range(13, 27):
        for x in range(7, 25):
            if (x + y) % 3 == 0:
                cv.px(x, y, ramp("linen", 8))
            elif hash2(x, y, 401) < 40:
                cv.px(x, y, ramp("linen", 4))
    # woven band across the middle
    cv.rect(13, 12, 19, 27, ramp("indigo", 5))
    for x in range(13, 20, 2):
        cv.vline(x, 12, 27, ramp("rose", 7))
    cv.hline(13, 19, 12, ramp("loom_bone", 9))
    cv.hline(13, 19, 27, ramp("soot", 2))
    # brass end caps
    for x0, x1 in ((3, 8), (23, 28)):
        _bevel(cv, x0, 11, x1, 27, "brass", fill=6, hi=11, lo=2)
        cv.vline((x0 + x1) // 2, 13, 25, ramp("brass", 9))
        _rivet(cv, x0 + 2, 13)
        _rivet(cv, x0 + 2, 25)
    # woven shuttle chevron emblem
    _chevron(cv, 16, 19, ramp("gold", 12), half=3, thick=1)
    cv.px(16, 16, ramp("gold", 13))
    # bottom contact shadow
    cv.hline(5, 26, 28, ramp("soot", 2))
    if frame >= 1:
        # contact highlight rim and warm glint
        cv.line(4, 15, 4, 24, ramp("gold", 11))
        cv.line(27, 15, 27, 24, ramp("gold", 11))
        cv.hline(5, 26, 11, ramp("gold", 10))
        _spark(cv, 6, 10, "gold")
        _spark(cv, 26, 10, "gold")
    if frame == 2:
        # seated on a socket: lit green base ring and halo
        cv.hline(4, 27, 29, ramp("sage", 11))
        cv.hline(7, 24, 30, ramp("sage", 7))
        _glow(cv, 16, 26, 12, "candle", 8)
        _glint(cv, 16, 20, "gold")
    return cv


def mechanism_dial(frame):
    cv = Canvas(32, 32)
    # mounting plate and brass rim
    cv.rect(3, 3, 28, 29, ramp("oak", 3))
    cv.frame(3, 3, 28, 29, ramp("oak", 7))
    cv.ellipse_fill(16, 16, 13, 13, ramp("brass", 5))
    cv.ellipse_outline(16, 16, 13, 13, ramp("brass", 12), thickness=1)
    cv.ellipse_outline(16, 16, 12, 12, ramp("brass", 3), thickness=1)
    cv.ellipse_fill(16, 16, 10, 10, ramp("indigo", 3))
    cv.ellipse_outline(16, 16, 10, 10, ramp("soot", 1), thickness=1)
    # four tick notches and position dots
    for i in range(4):
        ang = math.radians(-90 + i * 90)
        tx = 16 + math.cos(ang) * 9
        ty = 16 + math.sin(ang) * 9
        cv.rect(round(tx) - 1, round(ty) - 1, round(tx) + 1, round(ty) + 1, ramp("loom_bone", 9))
        dx = 16 + math.cos(ang) * 6.5
        dy = 16 + math.sin(ang) * 6.5
        lit = (i == frame)
        for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            cv.px(round(dx) + ox, round(dy) + oy,
                  ramp("sage", 12) if lit else ramp("indigo", 6))
    # pointer for the selected position
    ang = math.radians(-90 + frame * 90)
    for r in range(2, 9):
        x = 16 + math.cos(ang) * r
        y = 16 + math.sin(ang) * r
        cv.px(round(x), round(y), ramp("candle", 13))
        cv.px(round(x) + 1, round(y), ramp("gold", 9))
        cv.px(round(x), round(y) + 1, ramp("brass", 5))
    # centre hub gear and index dots
    cv.ellipse_fill(16, 16, 3.4, 3.4, ramp("brass", 8))
    cv.ellipse_fill(16, 16, 1.4, 1.4, ramp("soot", 1))
    cv.px(15, 15, ramp("brass", 14))
    # frame marker along the rim
    for k in range(-1, 2):
        cv.px(16 + frame * 3 - 4, 4 + (frame % 2), ramp("gold", 12))
    return cv


def mechanism_gate(frame):
    cv = Canvas(48, 48)
    # frame posts and lintel
    cv.rect(0, 0, 47, 47, ramp("spindle", 2))
    cv.frame(0, 0, 47, 47, ramp("soot", 1))
    cv.rect(2, 2, 5, 45, ramp("oak", 4))
    cv.rect(42, 2, 45, 45, ramp("oak", 4))
    cv.vline(3, 2, 45, ramp("oak", 8))
    cv.vline(43, 2, 45, ramp("oak", 8))
    _bevel(cv, 2, 2, 45, 8, "brass", fill=5, hi=10, lo=2)
    _rivet(cv, 5, 4)
    _rivet(cv, 42, 4)
    # threshold
    _bevel(cv, 2, 42, 45, 46, "spindle", fill=4, hi=8, lo=1)
    # passage interior
    for y in range(9, 42):
        for x in range(6, 42):
            s = 1 + (hash2(x, y, 411) % 2)
            if 18 < y < 34 and 16 < x < 32:
                s += 1
            cv.px(x, y, ramp("indigo", s))
    if frame == 0:
        # closed: brass gate leaves across the opening
        for x in range(6, 42):
            for y in range(9, 42):
                s = 5 + int(1.2 * math.sin(x * 0.5))
                if x % 5 == 0:
                    s -= 2
                if hash2(x, y, 413) < 24:
                    s -= 1
                cv.px(x, y, ramp("brass", clamp(s, 2, 10)))
        cv.vline(23, 9, 41, ramp("soot", 1))
        cv.vline(24, 9, 41, ramp("brass", 11))
        for cy in range(14, 40, 9):
            _chevron(cv, 23, cy, ramp("gold", 12), half=3, thick=1)
            _chevron(cv, 24, cy, ramp("gold", 9), half=3, thick=1)
        # centre gear crest
        for ang in range(0, 360, 30):
            a = math.radians(ang)
            cv.px(round(23.5 + math.cos(a) * 5), round(30 + math.sin(a) * 5), ramp("brass", 12))
        cv.ellipse_fill(23.5, 30, 3, 3, ramp("brass", 8))
        cv.px(23, 29, ramp("brass", 14))
    else:
        # open: leaves retracted to the sides, chain hooks and light beyond
        for x0, x1 in ((6, 11), (37, 42)):
            for x in range(x0, x1 + 1):
                for y in range(9, 42):
                    s = 5 + (1 if (x - x0) % 2 == 0 else 0)
                    cv.px(x, y, ramp("brass", clamp(s, 2, 10)))
            cv.vline(x1, 9, 41, ramp("soot", 1))
        cv.hline(6, 42, 9, ramp("soot", 1))
        # warm glow through the open passage
        _glow(cv, 24, 28, 15, "candle", 8)
        for i in range(0, 360, 45):
            a = math.radians(i)
            cv.px(round(24 + math.cos(a) * 4), round(28 + math.sin(a) * 4), ramp("gold", 11))
        # chain stubs under the lintel
        for x in (9, 38):
            for y in range(9, 14):
                cv.px(x, y, ramp("spindle", 7 if y % 2 else 4))
    # rounded transparent corners so the gate sprite has index-0 cut-outs
    for (x, y) in ((0, 0), (1, 0), (0, 1), (46, 0), (47, 0), (47, 1),
                   (0, 46), (0, 47), (1, 47), (46, 47), (47, 47), (47, 46)):
        cv.px(x, y, 0)
    return cv


def mechanism_lamp(frame):
    cv = Canvas(32, 32)
    # bracket and chain
    _bevel(cv, 13, 1, 18, 5, "brass", fill=5, hi=10, lo=2)
    cv.vline(15, 5, 8, ramp("spindle", 5))
    cv.vline(16, 5, 8, ramp("spindle", 8))
    # lantern body
    _bevel(cv, 10, 8, 21, 26, "brass", fill=5, hi=11, lo=2)
    cv.frame(8, 8, 23, 26, ramp("soot", 1))
    cv.rect(12, 10, 19, 24, ramp("indigo", 3) if frame == 0 else ramp("candle", 10))
    if frame == 0:
        cv.vline(15, 11, 23, ramp("rose", 4))
        cv.vline(16, 11, 23, ramp("rose", 5))
        cv.px(13, 12, ramp("mist", 8))
        cv.px(14, 13, ramp("mist", 6))
        _lamp(cv, 16, 7, 0, r=1)
    else:
        cv.ellipse_fill(16, 17, 3.4, 5.0, ramp("candle", 13))
        cv.ellipse_fill(16, 18, 1.6, 3.0, WHITE)
        cv.vline(15, 10, 24, ramp("brass", 4))
        cv.hline(12, 19, 17, ramp("brass", 4))
        cv.hline(12, 19, 21, ramp("brass", 5))
        _glow(cv, 16, 17, 13, "candle", 10)
        _lamp(cv, 16, 7, 1, r=1)
        _spark(cv, 16, 4, "gold")
    # base plate
    _bevel(cv, 9, 26, 22, 29, "brass", fill=4, hi=9, lo=1)
    _rivet(cv, 11, 27)
    _rivet(cv, 20, 27)
    return cv


def mechanism_counterweight(frame):
    cv = Canvas(32, 32)
    # timber guide rails
    for x0 in (4, 25):
        _bevel(cv, x0, 2, x0 + 2, 30, "oak", fill=4, hi=8, lo=1)
        for y in (7, 16, 25):
            _rivet(cv, x0, y, "brass")
    # top pulley and rope
    cv.ellipse_fill(16, 4, 4.5, 4.5, ramp("spindle", 5))
    cv.ellipse_outline(16, 4, 4.5, 4.5, ramp("spindle", 10), thickness=1)
    cv.ellipse_fill(16, 4, 1.4, 1.4, ramp("soot", 1))
    cv.vline(12, 4, 29, ramp("loom_bone", 7))
    cv.vline(19, 4, 29, ramp("loom_bone", 6))
    # counterweight block at low or high stop
    y0 = 19 if frame == 0 else 7
    _bevel(cv, 10, y0, 21, y0 + 9, "brass", fill=6, hi=11, lo=2)
    cv.hline(11, 20, y0 + 1, ramp("brass", 9))
    _rivet(cv, 11, y0 + 2)
    _rivet(cv, 20, y0 + 2)
    _rivet(cv, 11, y0 + 7)
    _rivet(cv, 20, y0 + 7)
    _chevron(cv, 16, y0 + 5, ramp("gold", 12), half=2, thick=1)
    # guide arrows
    if frame == 0:
        cv.px(16, 30, ramp("wool_red", 8))
        _lamp(cv, 16, 31, 0, r=0)
    else:
        _lamp(cv, 16, 31, 2, r=0)
        _glint(cv, 22, y0 - 2, "gold")
    return cv


def mechanism_valve(frame):
    cv = Canvas(32, 32)
    # pipe body
    cv.rect(13, 2, 18, 12, ramp("spindle", 5))
    cv.vline(13, 2, 12, ramp("spindle", 9))
    cv.vline(18, 2, 12, ramp("soot", 1))
    cv.rect(12, 3, 19, 4, ramp("brass", 7))
    cv.ellipse_fill(16, 17, 12, 12, ramp("indigo", 2))
    # valve wheel
    ang0 = 0 if frame == 0 else 45
    cv.ellipse_outline(16, 17, 10, 10, ramp("brass", 5), thickness=2)
    cv.ellipse_outline(16, 17, 10, 10, ramp("brass", 11), thickness=1)
    for k in range(4):
        a = math.radians(ang0 + k * 90)
        cv.line(16 + math.cos(a) * 2, 17 + math.sin(a) * 2,
                16 + math.cos(a) * 9, 17 + math.sin(a) * 9, ramp("brass", 8))
        cv.px(round(16 + math.cos(a) * 8), round(17 + math.sin(a) * 8), ramp("brass", 13))
    cv.ellipse_fill(16, 17, 2.6, 2.6, ramp("brass", 9))
    cv.ellipse_fill(16, 17, 1.2, 1.2, ramp("soot", 2))
    # spout and drip
    cv.rect(20, 24, 25, 27, ramp("spindle", 5))
    cv.frame(20, 24, 25, 27, ramp("spindle", 9))
    if frame == 0:
        _lamp(cv, 16, 5, 0, r=1)
    else:
        _lamp(cv, 16, 5, 2, r=1)
        for k in range(4):
            cv.px(22, 29 + (k % 2), ramp("patina", 8 - k))
        cv.px(22, 28, ramp("patina", 11))
        _glow(cv, 22, 28, 6, "patina", 8)
    return cv


# ===========================================================================
# Tokens
# ===========================================================================

def token_spindle(frame):
    oy = -1 if frame else 0
    cv = Canvas(32, 32)
    # whorl disc and pointed spindle shaft
    _bevel(cv, 9, 25 + oy, 22, 28 + oy, "oak", fill=5, hi=9, lo=2)
    cv.vline(15, 6 + oy, 27 + oy, ramp("oak", 6))
    cv.vline(16, 6 + oy, 27 + oy, ramp("oak", 4))
    cv.rect(15, 4 + oy, 16, 6 + oy, ramp("brass", 9))
    cv.px(15, 4 + oy, ramp("brass", 13))
    # wound thread core
    cv.shaded_ellipse(15.5, 15 + oy, 6.0, 7.5, "gold", smin=4, smax=13, light=LIGHT, dither=True)
    for y in range(9, 22, 2):
        cv.hline(10, 21, y + oy, ramp("gold", 9 if y % 4 else 6))
        cv.px(11, y + oy, ramp("gold", 13))
    # loose thread tail
    cv.line(21, 19 + oy, 25, 23 + oy, ramp("gold", 10))
    cv.line(25, 23 + oy, 24, 27 + oy, ramp("gold", 7))
    if frame:
        _glint(cv, 22, 9 + oy, "gold")
        _spark(cv, 8, 12 + oy, "candle")
    return cv


def token_weft(frame):
    oy = -1 if frame else 0
    cv = Canvas(32, 32)
    # boat shuttle body
    hull = [(4, 19 + oy), (8, 14 + oy), (23, 14 + oy), (28, 19 + oy), (24, 25 + oy), (8, 25 + oy)]
    cv.poly_fill([(4, 19 + oy), (8, 14 + oy), (23, 14 + oy), (28, 19 + oy), (24, 25 + oy), (8, 25 + oy)], ramp("oak", 5))
    cv.line(4, 19 + oy, 8, 14 + oy, ramp("oak", 10))
    cv.line(8, 14 + oy, 23, 14 + oy, ramp("oak", 8))
    cv.line(8, 25 + oy, 24, 25 + oy, ramp("soot", 2))
    # hollow with gold bobbin
    cv.poly_fill([(9, 19 + oy), (12, 16 + oy), (20, 16 + oy), (23, 19 + oy), (20, 23 + oy), (12, 23 + oy)], ramp("indigo", 2))
    cv.rect(12, 17 + oy, 20, 22 + oy, ramp("gold", 9))
    for x in range(12, 21, 2):
        cv.vline(x, 17 + oy, 22 + oy, ramp("gold", 6))
    cv.hline(12, 20, 17 + oy, ramp("gold", 13))
    # brass tips
    cv.rect(4, 18 + oy, 6, 21 + oy, ramp("brass", 9))
    cv.rect(26, 18 + oy, 29, 21 + oy, ramp("brass", 9))
    cv.px(4, 18 + oy, ramp("brass", 14))
    # thread tail curling out
    for k in range(7):
        cv.px(26 - k, 26 + oy + (k % 2), ramp("gold", 10 - k))
    if frame:
        _glint(cv, 16, 13 + oy, "gold")
        _spark(cv, 6, 15 + oy, "candle")
        cv.hline(8, 24, 27 + oy, ramp("gold", 6))
    return cv


def token_bobbin(frame):
    oy = -1 if frame else 0
    cv = Canvas(32, 32)
    # end flanges
    _bevel(cv, 8, 5 + oy, 23, 8 + oy, "oak", fill=5, hi=10, lo=2)
    _bevel(cv, 8, 24 + oy, 23, 27 + oy, "oak", fill=4, hi=8, lo=2)
    # wound thread body (rose and indigo stripes)
    cv.shaded_ellipse(15.5, 16 + oy, 6.5, 8.0, "rose", smin=4, smax=12, light=LIGHT, dither=True)
    for y in range(9, 24, 3):
        col = "rose" if (y // 3) % 2 == 0 else "indigo"
        for x in range(10, 22):
            cv.px(x, y + oy, ramp(col, 10))
    for y in range(10, 23, 2):
        cv.px(11, y + oy, ramp("rose", 14))
    # brass spindle caps
    cv.rect(15, 2 + oy, 16, 5 + oy, ramp("brass", 9))
    cv.rect(15, 27 + oy, 16, 30 + oy, ramp("brass", 7))
    cv.px(15, 2 + oy, ramp("brass", 13))
    # thread tail
    cv.line(21, 22 + oy, 26, 24 + oy, ramp("rose", 10))
    cv.line(26, 24 + oy, 27, 28 + oy, ramp("rose", 7))
    if frame:
        _glint(cv, 22, 10 + oy, "rose")
        _spark(cv, 8, 20 + oy, "candle")
    return cv


# ===========================================================================
# The Great Loom centrepiece (64x64, 10 frames)
# ===========================================================================

LOOM_FRAME_ROLES = [
    "00 dormant frame (unpowered loom, dark warp)",
    "01 spark frame (first spark at the heddle)",
    "02 gears turn frame (drive gears begin to rotate)",
    "03 warp tension frame (warp threads tighten and brighten)",
    "04 shuttle enters frame (shuttle crosses left to right)",
    "05 weft laid frame (woven band appears on the cloth beam)",
    "06 lanterns lit frame (twin lanterns glow warm)",
    "07 golden weave frame (golden weft threads glow across the warp)",
    "08 full song frame (loom singing at full brightness with halo)",
    "09 sustained glow frame (settled radiant loom, holds)",
]


def loom_centrepiece(frame):
    cv = Canvas(64, 64)
    active = frame >= 2
    # floor shadow and plinth
    cv.ellipse_fill(32, 60, 26, 3.4, ramp("soot", 2))
    _bevel(cv, 6, 54, 57, 59, "oak", fill=3, hi=7, lo=1)
    for x in range(10, 56, 8):
        _rivet(cv, x, 56)
    # side posts (oak with brass caps)
    for x0 in (7, 51):
        _bevel(cv, x0, 12, x0 + 6, 54, "oak", fill=4, hi=8, lo=1)
        for y in range(18, 52, 10):
            _rivet(cv, x0 + 2, y, "brass")
        _bevel(cv, x0 - 1, 11, x0 + 7, 15, "brass", fill=6, hi=11, lo=2)
    # top beam with gear crest
    _bevel(cv, 5, 6, 58, 12, "oak", fill=5, hi=9, lo=2)
    cv.hline(6, 57, 7, ramp("oak", 11))
    _bevel(cv, 25, 4, 38, 13, "brass", fill=6, hi=11, lo=2)
    # crest gear (teeth rotate with the frame)
    rot = frame * 15 if active else 0
    for k in range(8):
        a = math.radians(rot + k * 45)
        cv.px(round(31.5 + math.cos(a) * 6), round(8.5 + math.sin(a) * 6), ramp("brass", 12))
        cv.px(round(31.5 + math.cos(a) * 5), round(8.5 + math.sin(a) * 5), ramp("brass", 6))
    cv.ellipse_fill(31.5, 8.5, 3, 3, ramp("brass", 8))
    cv.px(31, 8, ramp("brass", 14))
    cv.ellipse_fill(31.5, 8.5, 1, 1, ramp("soot", 2))
    # warp threads between the beams and cloth beam
    warp_top = 14
    warp_bottom = 44
    brightness = [5, 6, 7, 9, 10, 11, 12, 13, 14, 13][frame]
    for i, x in enumerate(range(14, 50, 2)):
        base = "loom_bone" if i % 3 else "gold"
        for y in range(warp_top, warp_bottom):
            # shimmer wave moves across the warp on later frames
            wave = 0
            if frame >= 4:
                wave = 1 if ((y + i * 3 + frame * 2) % 11) < 2 else 0
            s = clamp(brightness + wave - (2 if i % 4 == 0 else 0), 2, 14)
            cv.px(x, y, ramp(base, s))
            if x + 1 < 50:
                cv.px(x + 1, y, ramp("indigo", 2 + (brightness // 5)))
    if frame >= 1:
        # spark seed at the heddle
        sy = 22 + (frame % 3)
        _spark(cv, 31, sy, "candle")
        if frame >= 2:
            _glow(cv, 31, sy, 6 + min(8, frame), "candle", 6 + frame)
    # heddle comb crossbar (slides with the frame)
    hy = 20 + (frame % 3 if active else 0)
    _bevel(cv, 10, hy, 53, hy + 4, "brass", fill=5, hi=11, lo=2)
    for x in range(12, 52, 3):
        cv.px(x, hy + 2, ramp("soot", 1))
        cv.px(x + 1, hy + 2, ramp("brass", 12))
    # shuttle crossing on frames 4..9 (x moves left to right)
    if frame >= 4:
        sx = 12 + ((frame - 4) * 9) % 36
        cv.rect(sx, 31, sx + 8, 35, ramp("oak", 6))
        cv.hline(sx, sx + 8, 31, ramp("oak", 10))
        cv.rect(sx + 1, 32, sx + 7, 34, ramp("gold", 11 if frame >= 7 else 8))
        cv.px(sx + 2, 32, WHITE)
        cv.rect(sx + 3, 30, sx + 5, 31, ramp("brass", 10))
        if frame >= 5:
            # golden thread trail behind the shuttle
            for tx in range(max(11, sx - 10), sx):
                cv.px(tx, 33, ramp("gold", clamp(11 - (sx - tx) // 2, 4, 12)))
                cv.px(tx, 34, ramp("gold", clamp(8 - (sx - tx) // 3, 3, 10)))
    # cloth beam at the bottom (woven band grows with frames)
    _bevel(cv, 10, 44, 53, 50, "oak", fill=4, hi=8, lo=2)
    cv.ellipse_fill(31.5, 47, 3.0, 3.0, ramp("brass", 9))
    cv.px(31, 46, ramp("brass", 13))
    if frame >= 5:
        woven_w = 10 + min(34, (frame - 4) * 7)
        x0 = 31 - woven_w // 2
        for x in range(x0, x0 + woven_w):
            col = ("indigo", "rose", "gold", "patina", "plum")[((x - x0) // 4 + frame) % 5]
            cv.px(x, 45, ramp(col, 10))
            cv.px(x, 46, ramp(col, 12 if (x + frame) % 3 else 7))
            cv.px(x, 47, ramp(col, 8))
            if frame >= 7 and (x + frame) % 2 == 0:
                cv.px(x, 46, ramp("gold", 14))
    # drive gears at the lower corners (turn on active frames)
    for gx, gy, dirn in ((15, 42, 1), (48, 42, -1)):
        cv.ellipse_fill(gx, gy, 5.4, 5.4, ramp("brass", 5))
        cv.ellipse_outline(gx, gy, 5.4, 5.4, ramp("brass", 11), thickness=1)
        for k in range(6):
            a = math.radians(rot * dirn + k * 60)
            cv.px(round(gx + math.cos(a) * 6), round(gy + math.sin(a) * 6), ramp("brass", 12))
        cv.ellipse_fill(gx, gy, 1.6, 1.6, ramp("soot", 1))
        cv.px(gx - 1, gy - 1, ramp("brass", 14))
    # twin lanterns lighting up from frame 6
    for lx in (11, 52):
        cv.rect(lx, 15, lx + 2, 21, ramp("brass", 5))
        cv.frame(lx, 15, lx + 2, 21, ramp("brass", 9))
        if frame >= 6:
            cv.rect(lx, 16, lx + 2, 20, ramp("candle", 13))
            cv.px(lx + 1, 17, WHITE)
            _glow(cv, lx + 1, 18, 9 if frame >= 8 else 7, "candle", 10)
        else:
            cv.rect(lx, 16, lx + 2, 20, ramp("indigo", 4))
    # late-frame halo and floating gold motes
    if frame >= 7:
        _glow(cv, 32, 32, 28 if frame >= 8 else 22, "candle", 8 if frame >= 8 else 6)
        for k in range(4 if frame < 9 else 7):
            mx = 8 + (k * 13 + frame * 5) % 48
            my = 10 + (k * 17 + frame * 3) % 40
            cv.px(mx, my, ramp("gold", 12 if k % 2 else 9))
    if frame >= 8:
        # radiant cross rays from the centre gear
        for r in range(8, 20):
            for d in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if r % 2 == 0:
                    cv.px(31 + d[0] * r, 32 + d[1] * r, ramp("gold", 9 if r < 15 else 6))
        _glint(cv, 32, 32, "gold")
    return cv


# ===========================================================================
# Chamber machines
# ===========================================================================

def machine_winding_drum(frame):
    cv = Canvas(48, 48)
    # oak stand
    _bevel(cv, 6, 36, 42, 42, "oak", fill=4, hi=8, lo=1)
    for x0 in (10, 34):
        _bevel(cv, x0, 14, x0 + 4, 42, "oak", fill=4, hi=8, lo=1)
        _rivet(cv, x0 + 1, 17, "brass")
    # large winding drum
    cv.ellipse_fill(24, 24, 16, 16, ramp("brass", 4))
    cv.ellipse_outline(24, 24, 16, 16, ramp("brass", 11), thickness=2)
    cv.ellipse_fill(24, 24, 13, 13, ramp("indigo", 3))
    # wound thread bands
    for k, col in enumerate(("indigo", "rose", "gold", "sage")):
        cv.ellipse_outline(24, 24, 12 - k * 2.2, 12 - k * 2.2, ramp(col, 9), thickness=2)
    shift = 0 if frame == 0 else 4
    for a in range(0, 360, 45):
        ang = math.radians(a + shift)
        cv.px(round(24 + math.cos(ang) * 11), round(24 + math.sin(ang) * 11), ramp("loom_bone", 12))
    cv.ellipse_fill(24, 24, 3, 3, ramp("brass", 8))
    cv.ellipse_fill(24, 24, 1.2, 1.2, ramp("soot", 1))
    cv.px(23, 23, ramp("brass", 14))
    # crank handle and thread take-off
    if frame == 0:
        cv.line(24, 24, 38, 12, ramp("spindle", 7))
        cv.ellipse_fill(38, 12, 2.4, 2.4, ramp("brass", 9))
        cv.px(37, 11, ramp("brass", 14))
    else:
        cv.line(24, 24, 12, 12, ramp("spindle", 10))
        cv.ellipse_fill(12, 12, 2.4, 2.4, ramp("brass", 10))
        cv.px(11, 11, ramp("brass", 14))
        cv.line(38, 30, 46, 34, ramp("rose", 9))
        cv.line(46, 34, 45, 42, ramp("rose", 6))
        _glint(cv, 36, 16, "gold")
    return cv


def machine_dye_vat(frame):
    cv = Canvas(48, 48)
    # copper vat on three legs
    for x in (12, 22, 32):
        cv.rect(x, 36, x + 3, 44, ramp("oak", 4))
        cv.vline(x, 36, 44, ramp("oak", 8))
    cv.rect(10, 24, 38, 38, ramp("patina", 5))
    cv.frame(10, 24, 38, 38, ramp("brass", 6))
    cv.hline(11, 37, 25, ramp("brass", 11))
    cv.hline(11, 37, 37, ramp("soot", 2))
    for x in range(13, 37, 6):
        _rivet(cv, x, 27, "brass")
        _rivet(cv, x, 35, "brass")
    # dye surface ellipse
    cv.ellipse_fill(24, 23, 14, 5, ramp("indigo", 5))
    cv.ellipse_outline(24, 23, 14, 5, ramp("brass", 9), thickness=1)
    cv.ellipse_fill(20, 22, 5, 2, ramp("indigo", 8))
    if frame == 0:
        cv.hline(16, 30, 22, ramp("plum", 8))
        cv.hline(19, 27, 24, ramp("indigo", 7))
        _lamp(cv, 24, 30, 0, r=1)
    else:
        # bubbling dye and rising steam wisps
        for bx, by in ((17, 22), (24, 21), (30, 23), (27, 24), (20, 24)):
            cv.ellipse_outline(bx, by, 1.6, 1.1, ramp("mist", 10), thickness=1)
            cv.px(bx, by - 1, WHITE)
        for k in range(5):
            cv.px(14 + k * 5, 17 - (k % 2), ramp("mist", 8))
            cv.px(15 + k * 5, 15 - ((k + 1) % 2), ramp("mist", 6))
            cv.px(14 + k * 5, 13, ramp("mist", 4))
        cv.vline(38, 28, 34, ramp("indigo", 9))
        cv.vline(39, 29, 31, ramp("indigo", 7))
        _lamp(cv, 24, 30, 2, r=1)
    return cv


def machine_bell(frame):
    cv = Canvas(32, 48)
    # timber post and bracket
    _bevel(cv, 4, 8, 9, 46, "oak", fill=4, hi=8, lo=1)
    _rivet(cv, 6, 12, "brass")
    _rivet(cv, 6, 40, "brass")
    _bevel(cv, 4, 6, 26, 10, "oak", fill=5, hi=9, lo=2)
    cv.vline(20, 10, 14, ramp("spindle", 6))
    cv.ellipse_fill(20, 14, 2.5, 2.5, ramp("brass", 8))
    cv.px(19, 13, ramp("brass", 13))
    # bell body
    shift = 0 if frame == 0 else 2
    bx = 17 + shift
    cv.ellipse_fill(bx, 20, 6.5, 7.0, ramp("brass", 7))
    cv.poly_fill([(bx - 9, 26), (bx + 9, 26), (bx + 7, 29), (bx - 7, 29)], ramp("brass", 5))
    cv.line(bx - 8, 26, bx + 8, 26, ramp("brass", 12))
    cv.line(bx - 7, 29, bx + 7, 29, ramp("soot", 2))
    cv.shaded_ellipse(bx - 1, 19, 4.2, 5.2, "brass", smin=4, smax=13, light=LIGHT, dither=True)
    cv.px(bx - 3, 17, WHITE)
    cv.rect(bx - 1, 30, bx + 1, 34, ramp("spindle", 6))
    cv.ellipse_fill(bx, 35, 1.6, 1.6, ramp("spindle", 9))
    if frame == 0:
        cv.vline(bx, 9, 14, ramp("spindle", 6))
    else:
        # ringing: clapper swung and sound arcs
        cv.line(bx, 31, bx + 3, 34, ramp("spindle", 10))
        for r, st in ((11, 8), (14, 6)):
            for ang in range(-70, 71, 10):
                a = math.radians(ang)
                cv.px(round(bx + math.cos(a) * r), round(18 + math.sin(a) * r), ramp("gold", st))
        _glint(cv, bx + 5, 15, "gold")
    return cv


# ===========================================================================
# FX
# ===========================================================================

def fx_spark(frame):
    cv = Canvas(16, 16)
    if frame == 0:
        _spark(cv, 8, 8, "candle")
        cv.px(7, 7, ramp("gold", 12))
        cv.px(9, 8, ramp("gold", 9))
    elif frame == 1:
        for r in range(3, 7):
            for ang in range(0, 360, 45):
                a = math.radians(ang)
                if (ang // 45) % 2 == 0:
                    cv.px(round(8 + math.cos(a) * r), round(8 + math.sin(a) * r), ramp("gold", 13 - r))
        cv.ellipse_fill(8, 8, 1.6, 1.6, ramp("candle", 14))
        cv.px(8, 8, WHITE)
    else:
        for (x, y) in ((4, 5), (11, 4), (6, 11), (12, 10), (8, 13), (3, 10)):
            cv.px(x, y, ramp("gold", 7))
            cv.px(x + 1, y, ramp("candle", 5))
        cv.px(8, 8, ramp("gold", 6))
    return cv


def fx_glow(frame):
    cv = Canvas(16, 16)
    radii = (4.0, 6.0, 7.2)
    peaks = (9, 11, 7)
    r = radii[frame]
    _glow(cv, 8, 8, r, "candle", peaks[frame], floor=3)
    if frame == 0:
        cv.ellipse_fill(8, 8, 1.6, 1.6, ramp("candle", 14))
    elif frame == 1:
        cv.ellipse_fill(8, 8, 2.4, 2.4, ramp("candle", 15))
        cv.px(8, 8, WHITE)
    else:
        cv.ellipse_outline(8, 8, 5.5, 5.5, ramp("gold", 6), thickness=1)
        for (x, y) in ((8, 2), (8, 14), (2, 8), (14, 8)):
            cv.px(x, y, ramp("gold", 7))
    return cv


def fx_solved_sigil(frame):
    cv = Canvas(32, 32)
    cx = cy = 16
    if frame == 0:
        cv.vline(cx, 10, 22, ramp("gold", 8))
        cv.hline(10, 22, cy, ramp("gold", 8))
        for x, y in ((5, 5), (26, 5), (5, 26), (26, 26)):
            cv.px(x, y, ramp("spindle", 8))
        cv.px(cx, cy, WHITE)
    elif frame == 1:
        for r in (6, 9):
            for k in range(4):
                ang = math.radians(45 + k * 90)
                pass
            diamond = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy - r)]
            for i in range(len(diamond) - 1):
                cv.line(diamond[i][0], diamond[i][1], diamond[i + 1][0], diamond[i + 1][1], ramp("gold", 10))
        cv.line(cx - 5, cy, cx + 5, cy, ramp("loom_bone", 9))
        cv.line(cx, cy - 5, cx, cy + 5, ramp("loom_bone", 9))
        cv.px(cx, cy, WHITE)
    elif frame == 2:
        _glow(cv, cx, cy, 15, "candle", 9)
        # double diamond warp sigil
        for r, rn, st in ((12, "gold", 11), (8, "gold", 9), (4, "brass", 9)):
            diamond = [(cx, cy - r), (cx + r - 1, cy), (cx, cy + r - 1), (cx - r + 1, cy), (cx, cy - r)]
            for i in range(len(diamond) - 1):
                cv.line(diamond[i][0], diamond[i][1], diamond[i + 1][0], diamond[i + 1][1], ramp(rn, st))
        # warp/weft grid inside the sigil
        for k in range(-2, 3):
            cv.px(cx + k * 2, cy, ramp("loom_bone", 10))
            cv.px(cx, cy + k * 2, ramp("loom_bone", 10))
        # four corner chevrons and lantern gem
        for ang in range(0, 360, 90):
            a = math.radians(ang + 45)
            cv.px(round(cx + math.cos(a) * 10), round(cy + math.sin(a) * 10), ramp("gold", 13))
            cv.px(round(cx + math.cos(a) * 11), round(cy + math.sin(a) * 11), ramp("gold", 8))
        cv.ellipse_fill(cx, cy, 3.0, 3.0, ramp("candle", 13))
        cv.px(cx - 1, cy - 1, WHITE)
        cv.px(cx + 1, cy + 1, ramp("gold", 8))
    else:
        _glow(cv, cx, cy, 15, "gold", 8)
        for r, st in ((12, 8), (9, 9)):
            diamond = [(cx, cy - r), (cx + r - 1, cy), (cx, cy + r - 1), (cx - r + 1, cy), (cx, cy - r)]
            for i in range(len(diamond) - 1):
                cv.line(diamond[i][0], diamond[i][1], diamond[i + 1][0], diamond[i + 1][1], ramp("gold", st))
        # settled green solved ticks at the cardinals
        for dx, dy in ((0, -14), (14, 0), (0, 14), (-14, 0)):
            cv.px(cx + dx, cy + dy, ramp("sage", 12))
            cv.px(cx + dx - 1, cy + dy + 1, ramp("sage", 7))
        cv.ellipse_fill(cx, cy, 3.2, 3.2, ramp("candle", 12))
        cv.px(cx - 1, cy - 1, WHITE)
        for k in range(4):
            ang = math.radians(45 + k * 90)
            cv.px(round(cx + math.cos(ang) * 12), round(cy + math.sin(ang) * 12), ramp("loom_bone", 12))
    return cv


def fx_thread_trail(frame):
    cv = Canvas(16, 16)
    offset = 0 if frame == 0 else 3
    for i in range(3):
        x0 = 2 + i * 4 + offset
        y0 = 12 - i * 3
        for k in range(3):
            px_ = x0 + k
            py_ = y0 - k
            if 0 <= px_ < 16 and 0 <= py_ < 16:
                cv.px(px_, py_, ramp("gold", 11 if frame == 0 else 13))
                cv.px(px_, py_ + 1, ramp("gold", 6))
        if frame == 1 and 0 <= x0 + 3 < 16:
            cv.px(x0 + 3, y0 - 3, WHITE)
    return cv


def fx_lantern_halo(frame):
    cv = Canvas(16, 16)
    r = 5.0 if frame == 0 else 7.0
    for ang in range(0, 360, 8):
        a = math.radians(ang)
        x = round(8 + math.cos(a) * r)
        y = round(8 + math.sin(a) * r)
        cv.px(x, y, ramp("candle", 8 if frame == 0 else 10))
    if frame == 0:
        _glow(cv, 8, 8, 4.0, "candle", 8, floor=3)
    else:
        _glow(cv, 8, 8, 6.5, "candle", 10, floor=3)
        _spark(cv, 8, 8, "gold")
        cv.px(8, 8, WHITE)
    return cv


# ===========================================================================
# UI icons (16x16, transparent) and Loombright emblem (64x64, transparent)
# ===========================================================================

def icon_toggle():
    cv = Canvas(16, 16)
    _bevel(cv, 4, 2, 11, 13, "brass", fill=4, hi=9, lo=2)
    cv.line(8, 9, 11, 5, ramp("spindle", 11), width=2)
    cv.ellipse_fill(11, 5, 1.6, 1.6, ramp("sage", 10))
    cv.px(10, 4, WHITE)
    _lamp(cv, 7.5, 11, 1, r=0)
    return cv


def icon_relay():
    cv = Canvas(16, 16)
    _bevel(cv, 3, 5, 12, 14, "spindle", fill=3, hi=8, lo=1)
    for y in (7, 9, 11):
        cv.hline(4, 11, y, ramp("brass", 9))
    _lamp(cv, 7.5, 3, 1, r=1)
    _chevron(cv, 7.5, 8, ramp("gold", 11), half=2, thick=1)
    return cv


def icon_socket():
    cv = Canvas(16, 16)
    cv.poly_fill([(2, 9), (8, 5), (14, 9), (14, 11), (8, 15), (2, 11)], ramp("spindle", 5))
    cv.line(2, 9, 8, 5, ramp("spindle", 10))
    cv.poly_fill([(6, 9), (8, 8), (10, 9), (8, 11)], ramp("sage", 10))
    cv.px(8, 9, WHITE)
    return cv


def icon_shuttle():
    cv = Canvas(16, 16)
    _bevel(cv, 2, 5, 13, 11, "linen", fill=6, hi=9, lo=2)
    cv.rect(2, 5, 4, 11, ramp("brass", 8))
    cv.rect(11, 5, 13, 11, ramp("brass", 8))
    cv.rect(6, 5, 9, 11, ramp("indigo", 6))
    cv.vline(7, 5, 11, ramp("rose", 9))
    cv.px(3, 6, ramp("brass", 13))
    cv.px(12, 10, ramp("brass", 4))
    return cv


def icon_dial():
    cv = Canvas(16, 16)
    cv.ellipse_fill(8, 8, 6.5, 6.5, ramp("brass", 6))
    cv.ellipse_outline(8, 8, 6.5, 6.5, ramp("brass", 12), thickness=1)
    cv.ellipse_fill(8, 8, 4.2, 4.2, ramp("indigo", 3))
    cv.line(8, 8, 8, 4, ramp("candle", 13))
    cv.px(8, 4, WHITE)
    cv.ellipse_fill(8, 8, 1.2, 1.2, ramp("brass", 10))
    for dx, dy in ((0, -6), (6, 0), (0, 6), (-6, 0)):
        cv.px(8 + dx, 8 + dy, ramp("loom_bone", 11))
    return cv


def icon_moves():
    cv = Canvas(16, 16)
    # two step chevrons and a move counter tick
    for i, x in enumerate((3, 8)):
        cv.line(x, 4, x + 4, 8, ramp("loom_bone", 11))
        cv.line(x + 4, 8, x, 12, ramp("loom_bone", 8))
    cv.rect(12, 12, 14, 13, ramp("candle", 10))
    cv.px(12, 12, WHITE)
    return cv


def icon_chamber():
    cv = Canvas(16, 16)
    # chamber doorway with lantern dot
    cv.rect(3, 3, 12, 14, ramp("oak", 4))
    cv.frame(3, 3, 12, 14, ramp("oak", 9))
    cv.rect(5, 5, 10, 14, ramp("indigo", 2))
    cv.rect(7, 6, 8, 8, ramp("candle", 12))
    cv.px(7, 6, WHITE)
    cv.rect(7, 10, 8, 13, ramp("oak", 6))
    cv.px(11, 9, ramp("brass", 12))
    return cv


def icon_solved():
    cv = Canvas(16, 16)
    cv.ellipse_fill(8, 8, 6.5, 6.5, ramp("sage", 7))
    cv.ellipse_outline(8, 8, 6.5, 6.5, ramp("sage", 12), thickness=1)
    cv.line(4, 8, 7, 11, WHITE)
    cv.line(7, 11, 12, 5, WHITE)
    cv.line(4, 9, 7, 12, ramp("sage", 8))
    cv.px(12, 4, ramp("gold", 12))
    return cv


def icon_lamp():
    cv = Canvas(16, 16)
    cv.rect(7, 1, 8, 3, ramp("brass", 7))
    _bevel(cv, 5, 3, 10, 12, "brass", fill=5, hi=10, lo=2)
    cv.rect(6, 5, 9, 10, ramp("candle", 12))
    cv.ellipse_fill(7.5, 7.5, 1.3, 2.0, WHITE)
    cv.rect(4, 6, 5, 8, ramp("candle", 7))
    cv.rect(10, 6, 11, 8, ramp("candle", 7))
    cv.hline(5, 10, 13, ramp("brass", 5))
    return cv


def icon_loom():
    cv = Canvas(16, 16)
    cv.rect(1, 2, 14, 3, ramp("oak", 5))
    cv.rect(1, 12, 14, 13, ramp("oak", 4))
    cv.vline(2, 3, 12, ramp("oak", 6))
    cv.vline(13, 3, 12, ramp("oak", 6))
    for x in range(4, 12, 2):
        cv.vline(x, 4, 11, ramp("loom_bone", 9 if x % 4 == 0 else 6))
    cv.hline(3, 12, 7, ramp("brass", 8))
    cv.rect(6, 8, 9, 10, ramp("gold", 11))
    cv.px(7, 8, WHITE)
    return cv


def emblem_loom():
    cv = Canvas(64, 64)
    # brass ring and indigo field
    cv.ellipse_fill(32, 32, 29, 29, ramp("brass", 5))
    cv.ellipse_outline(32, 32, 29, 29, ramp("brass", 12), thickness=2)
    cv.ellipse_outline(32, 32, 25, 25, ramp("brass", 2), thickness=1)
    cv.ellipse_fill(32, 32, 23, 23, ramp("indigo", 3))
    # warp/weft grid
    for k in range(-3, 4):
        cv.vline(32 + k * 5, 12, 52, ramp("indigo", 5))
        cv.hline(10, 54, 32 + k * 5, ramp("indigo", 5))
    # twelve gear teeth on the rim (cardinal emphasis)
    for k in range(12):
        a = math.radians(k * 30)
        x = 32 + math.cos(a) * 27
        y = 32 + math.sin(a) * 27
        cv.rect(round(x) - 1, round(y) - 1, round(x) + 1, round(y) + 1, ramp("brass", 11))
        cv.px(round(x), round(y), ramp("brass", 14))
    # central lantern/loom motif: warp threads and a gold shuttle
    for x in range(20, 45, 3):
        cv.vline(x, 18, 40, ramp("loom_bone", 8 if x % 2 else 6))
    cv.rect(16, 16, 47, 19, ramp("oak", 5))
    cv.hline(16, 47, 16, ramp("oak", 9))
    cv.rect(16, 39, 47, 42, ramp("oak", 4))
    cv.hline(16, 47, 39, ramp("oak", 8))
    # shuttle boat across the centre
    cv.poly_fill([(20, 31), (24, 27), (39, 27), (44, 31), (40, 35), (24, 35)], ramp("oak", 6))
    cv.rect(24, 28, 39, 34, ramp("gold", 10))
    cv.hline(25, 38, 28, ramp("gold", 14))
    cv.rect(22, 27, 24, 35, ramp("brass", 9))
    cv.rect(40, 27, 42, 35, ramp("brass", 9))
    cv.px(25, 29, WHITE)
    # lantern gem at the hub
    cv.ellipse_fill(32, 31, 4, 5, ramp("candle", 12))
    cv.ellipse_fill(32, 32, 1.6, 2.4, WHITE)
    _glow(cv, 32, 31, 16, "candle", 8)
    # four warp chevrons
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        cx = 32 + math.cos(a) * 18
        cy = 32 + math.sin(a) * 18
        _chevron(cv, round(cx), round(cy), ramp("gold", 11), half=2, thick=1)
    return cv


MECHANISM_BUILDERS = {
    "mechanism_toggle": (mechanism_toggle, 2, 32, 32),
    "mechanism_relay": (mechanism_relay, 3, 32, 32),
    "mechanism_socket": (mechanism_socket, 2, 32, 32),
    "mechanism_shuttle": (mechanism_shuttle, 3, 32, 32),
    "mechanism_dial": (mechanism_dial, 4, 32, 32),
    "mechanism_gate": (mechanism_gate, 2, 48, 48),
    "mechanism_lamp": (mechanism_lamp, 2, 32, 32),
    "mechanism_counterweight": (mechanism_counterweight, 2, 32, 32),
    "mechanism_valve": (mechanism_valve, 2, 32, 32),
}

TOKEN_BUILDERS = {
    "token_spindle": (token_spindle, 2, 32, 32),
    "token_weft": (token_weft, 2, 32, 32),
    "token_bobbin": (token_bobbin, 2, 32, 32),
}

MACHINE_BUILDERS = {
    "machine_winding_drum": (machine_winding_drum, 2, 48, 48),
    "machine_dye_vat": (machine_dye_vat, 2, 48, 48),
    "machine_bell": (machine_bell, 2, 32, 48),
}

FX_BUILDERS = {
    "fx_spark": (fx_spark, 3, 16, 16),
    "fx_glow": (fx_glow, 3, 16, 16),
    "fx_thread_trail": (fx_thread_trail,2, 16, 16),
    "fx_lantern_halo": (fx_lantern_halo, 2, 16, 16),
    "fx_solved_sigil": (fx_solved_sigil, 4, 32, 32),
}

UI_ICONS = {
    "icon_toggle": icon_toggle,
    "icon_relay": icon_relay,
    "icon_socket": icon_socket,
    "icon_shuttle": icon_shuttle,
    "icon_dial": icon_dial,
    "icon_moves": icon_moves,
    "icon_chamber": icon_chamber,
    "icon_solved": icon_solved,
    "icon_lamp": icon_lamp,
    "icon_loom": icon_loom,
}

DESC = {
    "mechanism_toggle": "Wall-mounted toggle lever",
    "mechanism_relay": "Relay coil box with status lamp",
    "mechanism_socket": "Floor socket plate",
    "mechanism_shuttle": "Solid cloth-wrapped shuttle block with brass caps",
    "mechanism_dial": "Four-position brass dial wheel",
    "mechanism_gate": "Brass sliding gate in a timber-and-brass frame",
    "mechanism_lamp": "Hanging brass lantern",
    "mechanism_counterweight": "Hanging brass counterweight in timber guides",
    "mechanism_valve": "Dye valve wheel with spout",
    "token_spindle": "Collectible thread spindle token",
    "token_weft": "Collectible weft shuttle token",
    "token_bobbin": "Collectible wound bobbin token",
    "loom_centrepiece": "The Great Loom centrepiece",
    "machine_winding_drum": "Winding drum on an oak stand",
    "machine_dye_vat": "Copper dye vat",
    "machine_bell": "Brass signal bell on a timber post",
    "fx_spark": "Mechanism spark burst",
    "fx_glow": "Warm glow pulse",
    "fx_thread_trail": "Golden thread trail",
    "fx_lantern_halo": "Lantern halo pulse",
    "fx_solved_sigil": "Chamber-solved warp sigil",
}

MECH_FRAME_ROLE = {
    "mechanism_toggle": ["off (lever down, red lamp)", "on (lever up, green lamp)"],
    "mechanism_relay": ["off (dark coil, red lamp)", "on (warm coil, amber lamp)", "powered (bright core, gold chevrons and halo)"],
    "mechanism_socket": ["empty (recess with chevron outline)", "pressed (seated brass pad, green ring)"],
    "mechanism_shuttle": ["rest block", "contact highlight rim", "seated on socket with glow"],
    "mechanism_dial": ["position 0 (pointer up)", "position 1 (pointer right)", "position 2 (pointer down)", "position 3 (pointer left)"],
    "mechanism_gate": ["closed (brass leaves across the opening)", "open (leaves retracted, warm passage)"],
    "mechanism_lamp": ["off (dark glass)", "lit (flame core and halo)"],
    "mechanism_counterweight": ["low stop", "high stop (green latch lamp)"],
    "mechanism_valve": ["closed (red lamp)", "open (green lamp, patina drip)"],
}

TOKEN_FRAME_ROLE = ["idle frame", "hover (-1 px) and glint frame"]
MACHINE_FRAME_ROLE = ["rest frame", "active/animated frame"]
FX_FRAME_ROLE = {
    "fx_spark": ["seed spark", "star burst", "fading specks"],
    "fx_glow": ["small warm halo", "bright halo core", "fading ring"],
    "fx_thread_trail": ["dash frame A", "dash frame B with bright head"],
    "fx_lantern_halo": ["soft halo ring", "wide halo ring with spark"],
    "fx_solved_sigil": ["seed cross", "expanding diamond", "full warp sigil with lantern", "settled sigil with green ticks"],
}
UI_ICON_DESC = {
    "icon_toggle": "Toggle lever UI icon (on state).",
    "icon_relay": "Relay/coil UI icon with chevron.",
    "icon_socket": "Socket plate UI icon (seated).",
    "icon_shuttle": "Shuttle block UI icon.",
    "icon_dial": "Four-position dial UI icon.",
    "icon_moves": "Move-counter step UI icon.",
    "icon_chamber": "Chamber doorway UI icon with lantern.",
    "icon_solved": "Chamber-solved tick UI icon.",
    "icon_lamp": "Lantern UI icon.",
    "icon_loom": "Great Loom UI icon.",
}
