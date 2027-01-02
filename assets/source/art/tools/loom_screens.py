"""Loombright HUD bar, screens, mockups, SVG layouts and review contact sheet.

Original, deterministic 320x200 Loombright UI/art sources drawn from scratch
for Keel with the Loombright 256-colour palette and own bitmap fonts. Copy is
original and ASCII-only. No weapons, enemies, crosshair or damage overlay.

Pure Python standard library; same inputs give byte-identical output.
"""

from __future__ import annotations

import base64
import math
from xml.sax.saxutils import escape

from loom_artlib import (Canvas, WHITE, INK, CREAM, CANDLE, ramp, hash2, BAYER4, clamp,
                         encode_png_indexed)
import loom_sprites as S
import loom_textures as T

W, H = 320, 200
PLAY_H = 168

# HUD bar layout (bar-local 320x32 coordinates). These constants are shared
# with docs/HUD.md section 11 and loombright/layouts/hud_field_layout.svg.
FIELD_WELLS = {
    0: (23, 3, 166, 13),    # chamber name
    1: (5, 17, 166, 27),    # objective line
    2: (190, 17, 222, 27),  # move count (digits=4)
    3: (250, 3, 315, 13),   # mechanism progress
    4: (252, 17, 292, 27),  # solved count
    5: (171, 3, 246, 13),   # chapter label
}
ICON_SLOTS = {
    "icon_chamber": (4, 1),
    "icon_moves": (171, 15),
    "icon_solved": (231, 15),
}

HUD_EXAMPLE = {
    0: "A3 RELAY ROW",
    1: "POWER THE RELAY GRAPH",
    2: "0012",
    3: "POWER 2/3",
    4: "1/9",
    5: "DRAFT FLOOR",
}


# ---------------------------------------------------------------------------
# Shared UI helpers
# ---------------------------------------------------------------------------

def _panel(cv, x0, y0, x1, y1, border="brass", fill="indigo", fill_step=2, shadow=True):
    if shadow:
        cv.rect(x0 + 2, y0 + 2, x1 + 2, y1 + 2, ramp("soot", 1))
    cv.rect(x0, y0, x1, y1, ramp(fill, fill_step))
    # subtle dither weave
    for y in range(y0 + 1, y1):
        for x in range(x0 + 1, x1):
            if (x + y) % 4 == 0 and hash2(x, y, 1201) < 70:
                cv.px(x, y, ramp(fill, clamp(fill_step - 1, 1, 14)))
    cv.frame(x0, y0, x1, y1, ramp("soot", 1))
    cv.frame(x0 + 1, y0 + 1, x1 - 1, y1 - 1, ramp(border, 8))
    cv.hline(x0 + 1, x1 - 1, y0 + 1, ramp(border, 11))
    cv.vline(x0 + 1, y0 + 1, y1 - 1, ramp(border, 9))
    cv.hline(x0 + 1, x1 - 1, y1 - 1, ramp(border, 3))
    cv.vline(x1 - 1, y0 + 1, y1 - 1, ramp(border, 3))
    for rx, ry in ((x0 + 3, y0 + 3), (x1 - 4, y0 + 3), (x0 + 3, y1 - 4), (x1 - 4, y1 - 4)):
        cv.px(rx, ry, ramp("brass", 13))
        cv.px(rx + 1, ry + 1, ramp("soot", 1))


def _rule(cv, x0, x1, y, color=None):
    color = ramp("brass", 7) if color is None else color
    cv.hline(x0, x1, y, color)
    cv.hline(x0, x1, y + 1, ramp("indigo", 1))
    for x in range(x0 + 2, x1, 6):
        cv.px(x, y, ramp("candle", 11))


def _chapter_seed(cv, x, y, seed, w, h, rn="indigo", base=2, base_hi=4):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            n = hash2(xx, yy, seed)
            s = base + (1 if n > 190 else 0)
            if (xx - x) > (w * 0.6) and (yy - y) < (h * 0.5):
                s = base_hi
            cv.px(xx, yy, ramp(rn, clamp(s, 1, 8)))


def _menu_row(cv, x, y, width, label, selected=False, disabled=False, right_note=None):
    if selected:
        cv.rect(x, y - 1, x + width, y + 9, ramp("indigo", 5))
        cv.hline(x, x + width, y - 1, ramp("brass", 8))
        cv.hline(x, x + width, y + 9, ramp("soot", 1))
        cv.line(x + 3, y + 2, x + 7, y + 4, ramp("candle", 13))
        cv.line(x + 7, y + 4, x + 3, y + 6, ramp("candle", 13))
    color = ramp("loom_bone", 13) if selected else (ramp("spindle", 4) if disabled else ramp("loom_bone", 9))
    if disabled:
        color = ramp("spindle", 5)
    cv.text(x + 12, y, label, color, 1, shadow=None if selected else ramp("soot", 1), shadow_off=(1, 1))
    if right_note:
        cv.text_right(x + width - 6, y, right_note, ramp("candle", 10) if selected else ramp("spindle", 6), 1)


def _header(cv, title, subtitle=None):
    cv.rect(0, 0, W - 1, 26, ramp("indigo", 1))
    _chapter_seed(cv, 0, 0, 1211, W, 26, "indigo", 1, 3)
    cv.hline(0, W - 1, 26, ramp("brass", 8))
    cv.hline(0, W - 1, 27, ramp("soot", 1))
    cv.display_text_centered(W // 2, 5, title, CANDLE, shadow=INK)
    if subtitle:
        cv.text_centered(W // 2, 30, subtitle, ramp("loom_bone", 8), 1)
    for x in range(6, W, 14):
        cv.px(x, 25, ramp("brass", 11))


def _footer(cv, text, color=None):
    color = ramp("spindle", 7) if color is None else color
    cv.rect(0, 188, W - 1, H - 1, ramp("indigo", 1))
    cv.hline(0, W - 1, 188, ramp("brass", 6))
    cv.text_centered(W // 2, 192, text, color, 1)


def _vignette(cv, depth=18):
    for y in range(H):
        for x in range(W):
            d = min(x, y, W - 1 - x, H - 1 - y)
            if d < depth and (x + y) % 2 == 0 and hash2(x, y, 1213) < (depth - d) * 14:
                cv.px(x, y, ramp("soot", 1) if cv.get(x, y) != 0 else 0)


def _lantern_post(cv, x, y_base, height, lit=True):
    cv.rect(x - 1, y_base - height, x + 1, y_base, ramp("oak", 3))
    cv.vline(x - 1, y_base - height, y_base, ramp("oak", 8))
    cv.rect(x - 4, y_base - 4, x + 4, y_base, ramp("oak", 3))
    cv.hline(x - 4, x + 4, y_base - 4, ramp("oak", 7))
    cv.rect(x - 5, y_base - height - 4, x + 5, y_base - height + 5, ramp("brass", 5))
    cv.frame(x - 5, y_base - height - 4, x + 5, y_base - height + 5, ramp("brass", 10))
    if lit:
        cv.rect(x - 3, y_base - height - 2, x + 3, y_base - height + 3, ramp("candle", 13))
        cv.rect(x - 1, y_base - height - 1, x + 1, y_base - height + 2, WHITE)
        S._glow(cv, x, y_base - height, 22, "candle", 9)
        for r in range(8, 18, 3):
            cv.px(x - r, y_base - height + 2, ramp("candle", 6))
            cv.px(x + r, y_base - height - 1, ramp("candle", 6))
    else:
        cv.rect(x - 3, y_base - height - 2, x + 3, y_base - height + 3, ramp("indigo", 4))


def _draw_loom_hero(cv, x, y, frame=8):
    cv.blit(S.loom_centrepiece(frame), x, y)
    if frame >= 8:
        for r in range(20, 34, 4):
            for ang in range(0, 360, 30):
                a = math.radians(ang)
                px_ = int(x + 32 + math.cos(a) * r)
                py_ = int(y + 30 + math.sin(a) * r)
                if 0 <= px_ < cv.w and 0 <= py_ < cv.h:
                    cv.px(px_, py_, ramp("gold", 5 if r % 8 else 7))


# ---------------------------------------------------------------------------
# HUD bar (320x32) and dim overlay
# ---------------------------------------------------------------------------

def draw_hud_bar_base():
    cv = Canvas(320, 32)
    # dark oak / indigo panel with a woven thread band
    for y in range(32):
        for x in range(320):
            n = hash2(x, y, 1221)
            s = 1 + (1 if n > 222 else 0)
            if (x // 2 + y) % 5 == 0:
                s = 2
            cv.px(x, y, ramp("indigo", clamp(s, 1, 5)))
    cv.hline(0, 319, 0, ramp("brass", 8))
    cv.hline(0, 319, 1, ramp("brass", 4))
    cv.hline(0, 319, 31, ramp("soot", 1))
    cv.hline(0, 319, 30, ramp("oak", 5))
    # module frames
    _panel(cv, 2, 2, 167, 29, border="brass", fill="indigo", fill_step=1, shadow=False)
    _panel(cv, 168, 2, 317, 29, border="brass", fill="indigo", fill_step=1, shadow=False)
    # woven separator with gold stitches
    for y in range(4, 28, 3):
        cv.vline(168, y, min(27, y + 1), ramp("gold", 8))
        cv.px(167, y, ramp("brass", 10))
        cv.px(169, y, ramp("brass", 10))
    # wells (recessed): dark interior, dark top/left, brass bottom/right
    for idx, (x0, y0, x1, y1) in FIELD_WELLS.items():
        cv.rect(x0, y0, x1, y1, ramp("soot", 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if hash2(x, y, 1223) < 28:
                    cv.px(x, y, ramp("indigo", 2))
        cv.hline(x0, x1, y0, ramp("soot", 1))
        cv.vline(x0, y0, y1, ramp("soot", 1))
        cv.hline(x0, x1, y1, ramp("brass", 4))
        cv.vline(x1, y0, y1, ramp("brass", 3))
        cv.hline(x0, x1, y0 + 1, ramp("indigo", 1))
        cv.vline(x0 + 1, y0, y1, ramp("indigo", 1))
    # icon sockets
    for name, (ix, iy) in ICON_SLOTS.items():
        cv.rect(ix - 1, iy - 1, ix + 16, iy + 16, ramp("soot", 1))
        cv.frame(ix - 1, iy - 1, ix + 16, iy + 16, ramp("brass", 5))
    # corner rivets
    for rx, ry in ((4, 4), (314, 4), (4, 27), (314, 27)):
        cv.px(rx, ry, ramp("brass", 13))
        cv.px(rx + 1, ry + 1, ramp("soot", 1))
    return cv


def compose_hud_bar(values=None):
    vals = dict(HUD_EXAMPLE)
    if values:
        vals.update(values)
    cv = draw_hud_bar_base()
    cv.blit(S.UI_ICONS["icon_chamber"](), ICON_SLOTS["icon_chamber"][0], ICON_SLOTS["icon_chamber"][1])
    cv.blit(S.UI_ICONS["icon_moves"](), ICON_SLOTS["icon_moves"][0], ICON_SLOTS["icon_moves"][1])
    cv.blit(S.UI_ICONS["icon_solved"](), ICON_SLOTS["icon_solved"][0], ICON_SLOTS["icon_solved"][1])
    # field 0 chamber name
    cv.text(FIELD_WELLS[0][0] + 2, FIELD_WELLS[0][1] + 1, str(vals.get(0, ""))[:18], CANDLE, 1)
    # field 1 objective
    cv.text(FIELD_WELLS[1][0] + 2, FIELD_WELLS[1][1] + 1, str(vals.get(1, ""))[:20], ramp("loom_bone", 11), 1)
    # field 2 moves (right-aligned to its 4-digit well)
    cv.text_right(FIELD_WELLS[2][2] - 2, FIELD_WELLS[2][1] + 1, str(vals.get(2, ""))[:4], WHITE, 1)
    # field 3 mechanism progress (right-aligned)
    cv.text_right(FIELD_WELLS[3][2] - 2, FIELD_WELLS[3][1] + 1, str(vals.get(3, ""))[:8], ramp("gold", 12), 1)
    # field 4 solved count
    cv.text(FIELD_WELLS[4][0] + 2, FIELD_WELLS[4][1] + 1, str(vals.get(4, ""))[:5], ramp("sage", 12), 1)
    # field 5 chapter label
    cv.text(FIELD_WELLS[5][0] + 2, FIELD_WELLS[5][1] + 1, str(vals.get(5, ""))[:9], ramp("loom_bone", 8), 1)
    return cv


def overlay_dim():
    cv = Canvas(W, H)
    for y in range(H):
        for x in range(W):
            cv.px(x, y, INK if (x + y) % 2 == 0 else 0)
    return cv


# ---------------------------------------------------------------------------
# Mockup scenes
# ---------------------------------------------------------------------------

def _mill_vista(cv, y0, y1, lanterns=True):
    """Indigo mill hall with warm lantern glow, blueprint wall and floor."""
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, y1 - y0)
        for x in range(W):
            s = 1 + t * 2.2
            n = hash2(x, y, 1231)
            s += 0.5 if n > 205 else (-0.5 if n < 50 else 0)
            cv.px(x, y, ramp("indigo", clamp(int(round(s)), 1, 6)))
    # blueprint wall panel lines in the upper half
    cv.hline(0, W - 1, y0 + 8, ramp("indigo", 4))
    for x in range(0, W, 16):
        cv.vline(x, y0, y1, ramp("indigo", 3))
    # windows with glass textures at the left and right
    glass = T.tex_glass()
    cv.blit(glass, 26, y0 + 10)
    cv.blit(glass, 230, y0 + 10)
    # oak wainscot band and floor
    for y in range(y1 - 24, y1 + 1):
        for x in range(W):
            s = 2 + (hash2(x, y, 1233) % 2)
            if x % 16 == 0:
                s -= 1
            cv.px(x, y, ramp("oak", clamp(s, 1, 5)))
    cv.hline(0, W - 1, y1 - 24, ramp("oak", 6))
    cv.hline(0, W - 1, y1, ramp("soot", 1))
    # blueprint schematic panel and brass strip
    cv.rect(120, y0 + 6, 200, y0 + 34, ramp("indigo", 3))
    cv.frame(120, y0 + 6, 200, y0 + 34, ramp("brass", 7))
    for k in range(12, 72, 8):
        cv.vline(128 + k % 64, y0 + 9, y0 + 31, ramp("loom_bone", 6))
    cv.hline(126, 194, y0 + 20, ramp("loom_bone", 8))
    cv.ellipse_outline(160, y0 + 20, 8, 8, ramp("gold", 9), thickness=1)
    cv.px(160, y0 + 20, WHITE)
    if lanterns:
        _lantern_post(cv, 14, y1 - 20, 34, lit=True)
        _lantern_post(cv, 305, y1 - 20, 34, lit=True)
    # floor edge highlight
    for x in range(W):
        if x % 3 == 0:
            cv.px(x, y1 - 1, ramp("oak", 6))


def mockup_title():
    cv = Canvas(W, H, INK)
    _mill_vista(cv, 48, 124)
    # top title band
    for y in range(0, 48):
        for x in range(W):
            s = 1 if y < 30 else 2
            if hash2(x, y, 1241) < 40:
                s += 1
            cv.px(x, y, ramp("indigo", clamp(s, 1, 5)))
    cv.hline(0, W - 1, 47, ramp("brass", 8))
    cv.display_text_centered(W // 2, 10, "LOOMBRIGHT", CANDLE, shadow=INK)
    cv.text_centered(W // 2, 32, "AN AUTOMATON LOOM-MILL", ramp("loom_bone", 10), 1)
    for x in range(60, 260, 12):
        cv.px(x, 42, ramp("gold", 8))
    # hero loom on the right of the vista
    _draw_loom_hero(cv, 224, 60, frame=8)
    # menu panel
    _panel(cv, 54, 116, 214, 178, border="brass", fill="indigo", fill_step=2)
    rows = ["START", "CHAPTER SELECT", "CONTROLS", "VOLUME", "CREDITS"]
    for i, label in enumerate(rows):
        _menu_row(cv, 66, 124 + i * 11, 136, label, selected=(i == 0))
    _footer(cv, "ORIGINAL WORK | CC0-1.0 | KEYBOARD ONLY")
    _vignette(cv, 10)
    return cv


def _chamber_row(cv, y, code, name, status, selected=False, locked=False):
    x0, x1 = 18, 302
    if selected:
        cv.rect(x0, y - 1, x1, y + 9, ramp("indigo", 5))
        cv.hline(x0, x1, y - 1, ramp("brass", 9))
        cv.hline(x0, x1, y + 9, ramp("soot", 1))
        cv.line(x0 + 4, y + 2, x0 + 8, y + 4, ramp("candle", 13))
        cv.line(x0 + 8, y + 4, x0 + 4, y + 6, ramp("candle", 13))
    label = "%s %s" % (code, name)
    color = ramp("candle", 12) if selected else (ramp("spindle", 5) if locked else ramp("loom_bone", 10))
    cv.text(30, y, label[:34], color, 1, shadow=None if selected else ramp("soot", 1), shadow_off=(1, 1))
    if locked:
        # padlock glyph
        cx = 272
        cv.rect(cx, y + 3, cx + 6, y + 7, ramp("brass", 6))
        cv.frame(cx, y + 3, cx + 6, y + 7, ramp("brass", 10))
        for k in range(2):
            cv.px(cx + 1, y + 1 + k, ramp("spindle", 7))
            cv.px(cx + 5, y + 1 + k, ramp("spindle", 7))
        cv.px(cx + 2, y + 1, ramp("spindle", 7))
        cv.px(cx + 3, y + 1, ramp("spindle", 7))
        cv.px(cx + 4, y + 1, ramp("spindle", 7))
        cv.text_right(x1 - 4, y, "LOCKED", ramp("spindle", 6), 1)
    elif status == "solved":
        cv.text_right(x1 - 4, y, "SOLVED", ramp("sage", 11), 1)
        # tick mark
        cv.line(258, y + 4, 261, y + 7, ramp("sage", 12))
        cv.line(261, y + 7, 266, y + 1, ramp("sage", 12))
    else:
        cv.text_right(x1 - 4, y, status, ramp("candle", 10), 1)


def mockup_chapter_select():
    cv = Canvas(W, H, INK)
    _panel(cv, 6, 4, 313, 194, border="brass", fill="indigo", fill_step=1, shadow=False)
    _header(cv, "CHAPTER SELECT")
    hv = ramp("candle", 11)
    dim = ramp("loom_bone", 8)
    cv.text(18, 30, "DRAFT FLOOR - CHAPTER 1", hv, 1)
    _rule(cv, 18, 300, 38, ramp("brass", 5))
    draft = [
        ("A1", "WAKE THE DRAFT FLOOR", "solved", False, False),
        ("A2", "COUNTERWEIGHT", "solved", False, False),
        ("A3", "RELAY ROW", "current", True, False),
        ("A4", "DIALS OF THE DRAFT", "locked", False, True),
    ]
    y = 43
    for code, name, status, sel, locked in draft:
        _chamber_row(cv, y, code, name, status, selected=sel, locked=locked)
        y += 11
    cv.text(18, 89, "GANTRY - CHAPTER 2", hv, 1)
    _rule(cv, 18, 300, 97, ramp("brass", 5))
    gantry = [
        ("B1", "GANTRY BRIDGE", "locked", False, True),
        ("B2", "CIRCUIT GALLERY", "locked", False, True),
        ("B3", "INTERLOCK", "locked", False, True),
        ("B4", "THE LANTERN ROOM", "locked", False, True),
    ]
    y = 102
    for code, name, status, sel, locked in gantry:
        _chamber_row(cv, y, code, name, status, selected=sel, locked=locked)
        y += 11
    cv.text(18, 148, "FINALE", hv, 1)
    _rule(cv, 18, 300, 156, ramp("brass", 5))
    _chamber_row(cv, 160, "L1", "LOOMHEART - THE GREAT LOOM", "locked", selected=False, locked=True)
    # progress strip: nine chamber pips
    cv.text(18, 172, "PROGRESS", dim, 1)
    for i in range(9):
        px_ = 84 + i * 12
        solved = i < 2
        cv.rect(px_, 172, px_ + 7, 178, ramp("sage", 10) if solved else ramp("indigo", 5))
        cv.frame(px_, 172, px_ + 7, 178, ramp("brass", 7))
        if solved:
            cv.px(px_ + 3, 174, WHITE)
            cv.px(px_ + 4, 175, WHITE)
    cv.text_right(300, 172, "SOLVED 2/9", ramp("gold", 11), 1)
    _menu_row(cv, 14, 180, 288, "BACK", selected=False)
    cv.text_right(300, 180, "ENTER: OPEN   ESC: BACK", ramp("spindle", 7), 1)
    _footer(cv, "CHAPTER SELECT - CHOOSE A CHAMBER")
    return cv


def mockup_controls():
    cv = Canvas(W, H, INK)
    _panel(cv, 6, 4, 313, 194, border="brass", fill="indigo", fill_step=1, shadow=False)
    _header(cv, "CONTROLS")
    rows = [
        ("UP / W", "STEP FORWARD"),
        ("DOWN / S", "STEP BACK"),
        ("LEFT / A", "TURN LEFT 90"),
        ("RIGHT / D", "TURN RIGHT 90"),
        ("E / SPACE", "USE MECHANISM"),
        ("R", "RESET CHAMBER"),
        ("ESC / P", "PAUSE"),
        ("ARROWS / ENTER", "MENU NAVIGATE"),
        ("BACKSPACE", "MENU BACK"),
    ]
    y = 34
    for keys, action in rows:
        cap_w = max(30, len(keys) * 8 + 8)
        _panel(cv, 18, y - 2, 18 + cap_w, y + 10, border="brass", fill="oak", fill_step=4, shadow=False)
        cv.text(22, y, keys, ramp("candle", 11), 1)
        cv.text(18 + cap_w + 12, y, action, ramp("loom_bone", 10), 1)
        cv.hline(18, 300, y + 11, ramp("indigo", 4))
        y += 14
    _menu_row(cv, 14, 170, 288, "BACK", selected=True)
    _footer(cv, "KEYBOARD ONLY - NO MOUSE LOOK OR POINTER LOCK")
    return cv


def _volume_meter(cv, x, y, pct, selected):
    segments = 10
    filled = int(round(pct / 10.0))
    for i in range(segments):
        sx = x + i * 12
        color = ramp("candle", 12) if i < filled else ramp("indigo", 4)
        if selected and i < filled:
            color = ramp("gold", 13)
        cv.rect(sx, y, sx + 8, y + 7, color)
        cv.frame(sx, y, sx + 8, y + 7, ramp("brass", 6) if i < filled else ramp("soot", 1))
    cv.text(x + segments * 12 + 4, y - 1, "%3d%%" % pct, ramp("loom_bone", 9), 1)


def mockup_volume():
    cv = Canvas(W, H, INK)
    _panel(cv, 6, 4, 313, 194, border="brass", fill="indigo", fill_step=1, shadow=False)
    _header(cv, "VOLUME")
    rows = [("MASTER", 80), ("MUSIC", 60), ("SFX", 70)]
    y = 52
    for i, (label, pct) in enumerate(rows):
        selected = i == 0
        if selected:
            cv.rect(16, y - 5, 304, y + 12, ramp("indigo", 4))
            cv.hline(16, 304, y - 5, ramp("brass", 8))
            cv.line(24, y + 2, 28, y + 4, ramp("candle", 13))
            cv.line(28, y + 4, 24, y + 6, ramp("candle", 13))
        cv.text(38, y, label, ramp("candle", 12) if selected else ramp("loom_bone", 9), 1)
        _volume_meter(cv, 128, y, pct, selected)
        y += 26
    cv.text_centered(W // 2, 122, "HOST VOLUME - LEFT / RIGHT TO ADJUST", ramp("spindle", 7), 1)
    _panel(cv, 22, 136, 298, 152, border="brass", fill="indigo", fill_step=2, shadow=False)
    cv.text(30, 140, "LOOMBRIGHT MIX: CALM MILL LOOP + MECHANICAL CUES", ramp("loom_bone", 9), 1)
    _menu_row(cv, 14, 162, 288, "BACK", selected=False)
    _footer(cv, "VOLUME - MASTER / MUSIC / SFX")
    return cv


def mockup_credits():
    cv = Canvas(W, H, INK)
    _panel(cv, 6, 4, 313, 194, border="brass", fill="indigo", fill_step=1, shadow=False)
    _header(cv, "CREDITS")
    cv.blit(S.emblem_loom(), 128, 30)
    lines = [
        "LOOMBRIGHT - ORIGINAL WORK FOR KEEL",
        "DESIGN, ART & UI: FRONTEND",
        "ENGINE & RUNTIME: KEEL (MIT OR APACHE-2.0)",
        "ALL ART, FONTS & MUSIC: CC0-1.0",
        "NO THIRD-PARTY ART, FONTS OR MARKS",
        "NO WOLFENSTEIN 3D / ID SOFTWARE ASSETS",
        "TURN-BASED - NON-VIOLENT - KEYBOARD ONLY",
    ]
    y = 100
    for i, line in enumerate(lines):
        color = ramp("candle", 11) if i == 0 else (ramp("spindle", 8) if i >= 4 else ramp("loom_bone", 9))
        cv.text_centered(W // 2, y, line, color, 1)
        y += 10
    _rule(cv, 60, 260, 176, ramp("brass", 6))
    _menu_row(cv, 14, 180, 288, "BACK", selected=True)
    _footer(cv, "ORIGINAL CC0-1.0 ASSETS - NO THIRD-PARTY MARKS")
    return cv


# ---- gameplay viewport (Loombright grid + Loombright textures) ----------------

_LOOM_GRID = [
    "TTTTTTTTT",
    "T.....T.T",
    "T.....T.T",
    "T.....D.T",
    "T.....T.T",
    "T.....T.T",
    "T.....T.T",
    "T.....T.T",
    "TTTTTTTTT",
]

_VIEW_TEX = {
    "T": "wall_timber.png",
    "B": "wall_blueprint_panel.png",
    "D": "door_gate_brass.png",
    "A": "wall_axle.png",
}


def _render_loom_view(pos_x=2.5, pos_y=3.5):
    cv = Canvas(W, PLAY_H, INK)
    tex_cache = {k: (T.WALL_TEXTURES.get(v) or T.DOOR_TEXTURES[v])() for k, v in _VIEW_TEX.items()}
    dir_x, dir_y = 1.0, 0.0
    plane_x, plane_y = 0.0, 0.62
    zbuf = [1e9] * W
    proj = 168.0
    horizon = PLAY_H // 2
    for x in range(W):
        cam_x = 2.0 * x / W - 1.0
        rdx = dir_x + plane_x * cam_x
        rdy = dir_y + plane_y * cam_x
        map_x, map_y = int(pos_x), int(pos_y)
        ddx = abs(1.0 / rdx) if rdx != 0 else 1e30
        ddy = abs(1.0 / rdy) if rdy != 0 else 1e30
        if rdx < 0:
            step_x, sdx = -1, (pos_x - map_x) * ddx
        else:
            step_x, sdx = 1, (map_x + 1.0 - pos_x) * ddx
        if rdy < 0:
            step_y, sdy = -1, (pos_y - map_y) * ddy
        else:
            step_y, sdy = 1, (map_y + 1.0 - pos_y) * ddy
        hit = False
        side = 0
        guard = 0
        while not hit and guard < 40:
            if sdx < sdy:
                sdx += ddx
                map_x += step_x
                side = 0
            else:
                sdy += ddy
                map_y += step_y
                side = 1
            guard += 1
            if map_y < 0 or map_y >= len(_LOOM_GRID) or map_x < 0 or map_x >= len(_LOOM_GRID[0]):
                hit = True
            elif _LOOM_GRID[map_y][map_x] != ".":
                hit = True
        if map_y < 0 or map_y >= len(_LOOM_GRID) or map_x < 0 or map_x >= len(_LOOM_GRID[0]):
            cell = "T"
        else:
            cell = _LOOM_GRID[map_y][map_x]
            if cell == ".":
                cell = "T"
        if side == 0:
            perp = (map_x - pos_x + (1 - step_x) / 2.0) / rdx
        else:
            perp = (map_y - pos_y + (1 - step_y) / 2.0) / rdy
        perp = max(0.08, perp)
        zbuf[x] = perp
        line_h = max(1, int(proj / perp))
        top = horizon - line_h // 2
        bot = top + line_h - 1
        # ceiling: indigo bands with distance dither
        for y in range(0, min(PLAY_H - 1, top - 1) + 1):
            dist = (0.5 * proj) / max(0.5, horizon - y)
            s = 5.2 - dist * 0.55 + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) * 1.1
            cv.px(x, y, ramp("indigo", clamp(int(round(s)), 1, 5)))
        # floor: oak boards with distance dither
        for y in range(max(0, bot + 1), PLAY_H):
            dist = (0.5 * proj) / max(0.5, y - horizon)
            s = 6.8 - dist * 0.62 + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) * 1.2
            board = 1 if ((x * 3 + y) // 9) % 2 == 0 else 0
            cv.px(x, y, ramp("oak", clamp(int(round(s)) - board, 1, 7)))
        tex = tex_cache.get(cell, tex_cache["T"])
        if side == 0:
            wall_x = pos_y + perp * rdy
        else:
            wall_x = pos_x + perp * rdx
        wall_x -= math.floor(wall_x)
        tex_x = int(wall_x * 64)
        if side == 0 and rdx > 0:
            tex_x = 63 - tex_x
        if side == 1 and rdy < 0:
            tex_x = 63 - tex_x
        shade = int(max(0.0, (perp - 1.4) * 0.55)) + (2 if side == 1 else 0)
        y0 = max(0, top)
        y1 = min(PLAY_H - 1, bot)
        for y in range(y0, y1 + 1):
            tex_y = clamp(((y - top) * 64) // line_h, 0, 63)
            idx = tex.get(tex_x, tex_y)
            if shade > 0:
                idx = _darken(idx, shade)
            cv.px(x, y, idx)
    return cv, zbuf, proj, horizon, dir_x, dir_y, plane_x, plane_y


def _darken(idx, amount):
    if idx < 16:
        return idx
    group, step = None, None
    # local import to avoid exposing palette internals through loom_artlib exports
    import loom_artlib as LA
    group, step = LA.INDEX_RAMP[idx]
    return ramp(group, max(1, step - amount))


def _draw_billboard(cv, src, wx, wy, world_h, pos_x, pos_y, zbuf, proj, horizon, plane_x, plane_y):
    dir_x, dir_y = 1.0, 0.0
    sx_ = wx - pos_x
    sy_ = wy - pos_y
    inv_det = 1.0 / (plane_x * dir_y - dir_x * plane_y)
    t_x = inv_det * (dir_y * sx_ - dir_x * sy_)
    t_y = inv_det * (-plane_y * sx_ + plane_x * sy_)
    if t_y <= 0.1:
        return
    screen_x = int((W / 2.0) * (1.0 + t_x / t_y))
    h_px = max(1, int(world_h * proj / t_y))
    w_px = max(1, int(h_px * src.w / src.h))
    floor_y = horizon + 0.5 * proj / t_y
    top = int(floor_y - h_px)
    left = screen_x - w_px // 2
    shade = int(max(0.0, (t_y - 1.0) * 0.8))
    for col in range(max(0, left), min(W, left + w_px)):
        if t_y >= zbuf[col]:
            continue
        src_x = (col - left) * src.w // w_px
        for row in range(h_px):
            y = top + row
            if y < 0 or y >= cv.h:
                continue
            src_y = row * src.h // h_px
            idx = src.get(src_x, src_y)
            if idx == 0:
                continue
            if shade > 0:
                idx = _darken(idx, shade)
            cv.px(col, y, idx)


def _compose_gameplay_base():
    cv = Canvas(W, H, INK)
    view, zbuf, proj, horizon, dx, dy, px_, py_ = _render_loom_view()
    pos_x, pos_y = 2.5, 3.5
    # mechanism billboards in the chamber: relay, toggle, shuttle block
    _draw_billboard(view, S.mechanism_shuttle(2), 3.9, 2.0, 0.52, pos_x, pos_y, zbuf, proj, horizon, px_, py_)
    _draw_billboard(view, S.mechanism_relay(2), 4.9, 2.3, 0.78, pos_x, pos_y, zbuf, proj, horizon, px_, py_)
    _draw_billboard(view, S.mechanism_toggle(1), 4.9, 4.8, 0.64, pos_x, pos_y, zbuf, proj, horizon, px_, py_)
    _draw_billboard(view, S.mechanism_socket(1), 3.9, 4.7, 0.24, pos_x, pos_y, zbuf, proj, horizon, px_, py_)
    cv.blit(view, 0, 0)
    # prompt widget: amber marker x=4..5, text x=10 at y=8
    cv.rect(4, 8, 5, 15, CANDLE)
    cv.px(4, 8, WHITE)
    cv.text(10, 8, "E: USE MECHANISM   R: RESET CHAMBER", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    # message widget line
    cv.rect(4, 20, 5, 27, ramp("gold", 11))
    cv.px(4, 20, WHITE)
    cv.text(10, 20, "RELAY POWERED - POWER 2/3", ramp("gold", 12), 1, shadow=INK, shadow_off=(1, 1))
    # populated HUD bar
    bar = compose_hud_bar({0: "A3 RELAY ROW", 1: "POWER THE RELAY GRAPH",
                           2: "0012", 3: "POWER 2/3", 4: "1/9", 5: "DRAFT FLOOR"})
    cv.blit(bar, 0, PLAY_H)
    return cv


def mockup_gameplay():
    return _compose_gameplay_base()


def mockup_pause():
    cv = _compose_gameplay_base().copy()
    cv.blit(overlay_dim(), 0, 0, transparent=0)
    _panel(cv, 74, 42, 246, 160, border="brass", fill="indigo", fill_step=2)
    cv.display_text_centered(W // 2, 50, "PAUSED", CANDLE, shadow=INK)
    _rule(cv, 96, 224, 70)
    rows = ["RESUME", "RESET CHAMBER", "CONTROLS", "VOLUME", "RETURN TO TITLE"]
    for i, label in enumerate(rows):
        _menu_row(cv, 88, 80 + i * 13, 144, label, selected=(i == 0))
    cv.text_centered(W // 2, 148, "R: RESET CHAMBER", ramp("spindle", 7), 1)
    _footer(cv, "PAUSED - KEYBOARD NAVIGATION")
    return cv


def mockup_win():
    cv = Canvas(W, H, INK)
    # warm indigo field with a radial glow behind the Loom
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - 160, y - 62)
            s = 4.6 - d / 46.0 + (hash2(x, y, 1251) % 3 - 1) * 0.3
            cv.px(x, y, ramp("indigo", clamp(int(round(s)), 1, 7)))
    for ang in range(0, 360, 15):
        a = math.radians(ang)
        for r in range(36, 96, 3):
            x = int(160 + math.cos(a) * r)
            y = int(64 + math.sin(a) * r * 0.72)
            if 0 <= x < W and 0 <= y < 150 and (r // 3 + ang // 15) % 2 == 0:
                cv.px(x, y, ramp("candle", clamp(6 - r // 20, 2, 7)))
    # the Loom singing at full brightness
    cv.blit(S.loom_centrepiece(8), 128, 8)
    cv.display_text_centered(W // 2, 78, "THE LOOM SINGS", CANDLE, shadow=INK)
    cv.text_centered(W // 2, 96, "THE DRAFT FLOOR SINGS AGAIN", ramp("loom_bone", 10), 1)
    # stats panel
    _panel(cv, 70, 108, 250, 138, border="brass", fill="indigo", fill_step=2)
    cv.text(84, 115, "MOVES", ramp("loom_bone", 9), 1)
    cv.text_right(236, 115, "0128", CANDLE, 1)
    cv.text(84, 126, "CHAMBERS SOLVED", ramp("loom_bone", 9), 1)
    cv.text_right(236, 126, "9/9", ramp("sage", 12), 1)
    _rule(cv, 84, 236, 121, ramp("brass", 6))
    # menu rows
    _panel(cv, 88, 144, 232, 176, border="brass", fill="indigo", fill_step=2)
    _menu_row(cv, 98, 150, 124, "CONTINUE", selected=True)
    _menu_row(cv, 98, 162, 124, "TITLE", selected=False)
    # gold motes
    for k in range(14):
        mx = (k * 47 + 11) % W
        my = (k * 29 + 5) % 160
        cv.px(mx, my, ramp("gold", 11 if k % 2 else 7))
    _footer(cv, "THE LOOM SINGS - ORIGINAL CC0-1.0 WORK")
    _vignette(cv, 10)
    return cv


MOCKUPS = {
    "title_320x200.png": mockup_title,
    "chapter_select_320x200.png": mockup_chapter_select,
    "controls_320x200.png": mockup_controls,
    "volume_320x200.png": mockup_volume,
    "credits_320x200.png": mockup_credits,
    "gameplay_320x200.png": mockup_gameplay,
    "pause_320x200.png": mockup_pause,
    "win_320x200.png": mockup_win,
}

MOCKUP_DESC = {
    "title_320x200.png": "Loombright title mockup: indigo mill hall with lantern posts and the Great Loom, LOOMBRIGHT logo lockup, START/CHAPTER SELECT/CONTROLS/VOLUME/CREDITS menu.",
    "chapter_select_320x200.png": "Loombright Chapter Select gallery mockup: Draft Floor and Gantry chamber rows, Loomheart finale, locked/solved/selected states, nine-pip progress strip and BACK row.",
    "controls_320x200.png": "Loombright Controls mockup: keyboard-only bindings (step, turn, use, reset, pause, menu), no mouse rows because mouse look is off.",
    "volume_320x200.png": "Loombright Volume mockup: Master/Music/SFX ten-segment meters, host volume note and selected-row state.",
    "credits_320x200.png": "Loombright Credits mockup: Loombright emblem, original-work statement, licences and no-third-party copy.",
    "gameplay_320x200.png": "Loombright gameplay reference: raycast chamber view from Loombright textures with mechanism sprites, prompt and message lines and the populated 320x32 HUD bar; no crosshair or weapon overlay.",
    "pause_320x200.png": "Loombright pause mockup: dim overlay, PAUSED panel and RESUME/RESET CHAMBER/CONTROLS/VOLUME/RETURN TO TITLE rows.",
    "win_320x200.png": "Loombright win screen mockup: THE LOOM SINGS with the radiant Loom centrepiece, moves and chambers-solved stats, CONTINUE/TITLE rows.",
}


# ---------------------------------------------------------------------------
# SVG layouts (self-contained)
# ---------------------------------------------------------------------------

SVG_FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SC_BG = "#0a0d18"
SC_PANEL = "#11182c"
SC_STROKE = "#5d6a8f"
SC_TEXT = "#f6eed8"
SC_DIM = "#9aa6c0"
SC_CANDLE = "#ffce5c"
SC_GOLD = "#ecc25c"
SC_GREEN = "#68c478"
SC_WARN = "#e05440"
SC_PLUM = "#9c70a8"


def _png_uri(cv, transparent=False):
    data = encode_png_indexed(cv.w, cv.h, cv.p, transparent_index=0 if transparent else None)
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def _svg_header(title, subtitle):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 640" width="880" height="640" role="img" aria-label="%s">' % escape(title),
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="%s"/></marker></defs>' % SC_STROKE,
        f'<rect x="0" y="0" width="880" height="640" fill="{SC_BG}"/>',
        f'<rect x="20" y="16" width="840" height="58" rx="6" fill="{SC_PANEL}" stroke="{SC_STROKE}" stroke-width="1"/>',
        f'<text x="36" y="42" font-family="{SVG_FONT}" font-size="18" font-weight="700" fill="{SC_CANDLE}">{escape(title)}</text>',
        f'<text x="36" y="60" font-family="{SVG_FONT}" font-size="11" fill="{SC_DIM}">{escape(subtitle)}</text>',
    ]
    return parts


def layout_hud_field_layout():
    parts = _svg_header("LOOMBRIGHT - HUD FIELD LAYOUT (WAVE 6C)",
                        "320x200 stage; 320x32 bar at y=168. Field numbering follows content/loombright/DESIGN.md section 5 and docs/HUD.md section 11.")
    example = compose_hud_bar()
    bx, by, scale = 120, 104, 2
    parts.append(f'<image href="{_png_uri(example)}" x="{bx}" y="{by}" width="{320 * scale}" height="{32 * scale}" style="image-rendering:pixelated"/>')
    colors = ["#ffce5c", "#f6eed8", "#ecc25c", "#68c478", "#9c70a8", "#9aa6c0"]
    labels = [
        (0, "FIELD 0 chamber name", "A3 RELAY ROW", "left cell, 18 chars"),
        (1, "FIELD 1 objective", "POWER THE RELAY GRAPH", "left lower cell, 20 chars"),
        (5, "FIELD 5 chapter label", "DRAFT FLOOR", "right upper cell, 9 chars"),
        (3, "FIELD 3 mechanism progress", "POWER 2/3", "right aligned, 8 chars"),
        (2, "FIELD 2 move count", "0012", "digits=4, right aligned"),
        (4, "FIELD 4 solved count", "1/9", "counter cell, 5 chars"),
    ]
    for idx, label, example_text, note in labels:
        x0, y0, x1, y1 = FIELD_WELLS[idx]
        sx = bx + x0 * scale
        sy = by + y0 * scale
        sw = (x1 - x0 + 1) * scale
        sh = (y1 - y0 + 1) * scale
        col = colors[idx % len(colors)]
        parts.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="none" stroke="{col}" stroke-width="2"/>')
        lx = max(24, min(sx, 860 - 220))
        ly = 78 + (idx % 2) * 0  # labels live in the table below
    # legend table
    ty = 190
    parts.append(f'<rect x="24" y="{ty - 14}" width="832" height="34" fill="{SC_PANEL}" stroke="{SC_STROKE}" stroke-width="1"/>')
    parts.append(f'<text x="36" y="{ty + 8}" font-family="{SVG_FONT}" font-size="11" fill="{SC_CANDLE}">FIELD / SPRITE MAP - BAR-LOCAL COORDINATES (screen y = 168 + bar y)</text>')
    ty += 34
    for idx, label, example_text, note in labels:
        x0, y0, x1, y1 = FIELD_WELLS[idx]
        col = colors[idx % len(colors)]
        parts.append(f'<rect x="28" y="{ty}" width="824" height="24" fill="{SC_PANEL}" stroke="{SC_STROKE}" stroke-width="0.6"/>')
        parts.append(f'<rect x="34" y="{ty + 4}" width="10" height="16" fill="{col}"/>')
        parts.append(f'<text x="52" y="{ty + 16}" font-family="{SVG_FONT}" font-size="11" font-weight="700" fill="{SC_TEXT}">{escape(label)}</text>')
        parts.append(f'<text x="288" y="{ty + 16}" font-family="{SVG_FONT}" font-size="11" fill="{col}">x={x0}..{x1} y={y0}..{y1}</text>')
        parts.append(f'<text x="450" y="{ty + 16}" font-family="{SVG_FONT}" font-size="11" fill="{SC_TEXT}">example: {escape(example_text)}</text>')
        parts.append(f'<text x="640" y="{ty + 16}" font-family="{SVG_FONT}" font-size="10" fill="{SC_DIM}">{escape(note)}</text>')
        ty += 28
    # prompt/message + icon notes
    py = ty + 8
    parts.append(f'<rect x="24" y="{py}" width="408" height="168" fill="{SC_PANEL}" stroke="{SC_STROKE}" stroke-width="1"/>')
    parts.append(f'<text x="36" y="{py + 18}" font-family="{SVG_FONT}" font-size="12" font-weight="700" fill="{SC_CANDLE}">PROMPT AND MESSAGE WIDGETS</text>')
    prompts = [
        ("prompt", "screen (4,8) marker; text at x=10, y=8", "E: USE MECHANISM   R: RESET CHAMBER"),
        ("message", "screen (4,20) marker; text at x=10, y=20", "RELAY POWERED - POWER 2/3"),
        ("HUD bar", "screen blit at (0,168)", "hud_bar_320x32.png, opaque indexed"),
        ("overlay", "pause/dim at (0,0)", "overlay_dim_320x200.png, index 0 transparent"),
    ]
    yy = py + 36
    for name, coord, example in prompts:
        parts.append(f'<text x="36" y="{yy}" font-family="{SVG_FONT}" font-size="11" font-weight="700" fill="{SC_TEXT}">{escape(name)}</text>')
        parts.append(f'<text x="100" y="{yy}" font-family="{SVG_FONT}" font-size="10" fill="{SC_DIM}">{escape(coord)}: {escape(example)}</text>')
        yy += 26
    parts.append(f'<text x="36" y="{py + 148}" font-family="{SVG_FONT}" font-size="10" fill="{SC_GREEN}">NO crosshair, NO weapon overlay, NO damage overlay, NO ammo/key widgets.</text>')
    parts.append(f'<text x="36" y="{py + 160}" font-family="{SVG_FONT}" font-size="10" fill="{SC_DIM}">Fields are populated by hud.field(0..5, text); no Loombright text is baked in the bar.</text>')
    # icons panel
    ix = 448
    parts.append(f'<rect x="{ix}" y="{py}" width="408" height="168" fill="{SC_PANEL}" stroke="{SC_STROKE}" stroke-width="1"/>')
    parts.append(f'<text x="{ix + 12}" y="{py + 18}" font-family="{SVG_FONT}" font-size="12" font-weight="700" fill="{SC_CANDLE}">HUD ICONS (16x16, index 0 transparent)</text>')
    icons = list(S.UI_ICONS.keys())
    for i, name in enumerate(icons):
        col = i % 5
        row = i // 5
        cx = ix + 16 + col * 76
        cy = py + 32 + row * 58
        cv = S.UI_ICONS[name]()
        parts.append(f'<image href="{_png_uri(cv, transparent=True)}" x="{cx}" y="{cy}" width="48" height="48" style="image-rendering:pixelated"/>')
        parts.append(f'<text x="{cx + 24}" y="{cy + 58 - 0}" text-anchor="middle" font-family="{SVG_FONT}" font-size="8" fill="{SC_DIM}">{escape(name.replace("icon_", ""))}</text>')
    parts.append(f'<text x="{ix + 12}" y="{py + 156}" font-family="{SVG_FONT}" font-size="9" fill="{SC_DIM}">Source: loombright/sprites/icons; palette loombright-256; 8x8 UI font cells.</text>')
    parts.append(f'<text x="24" y="610" font-family="{SVG_FONT}" font-size="10" fill="{SC_DIM}">Bar-local wells: (22,3)-(166,13) field 0; (5,17)-(166,27) field 1; (190,17)-(222,27) field 2; (250,3)-(315,13) field 3; (252,17)-(292,27) field 4; (171,3)-(246,13) field 5.</text>')
    parts.append(f'<text x="24" y="626" font-family="{SVG_FONT}" font-size="10" fill="{SC_DIM}">Icons: icon_chamber at (4,1), icon_moves at (171,15), icon_solved at (231,15). Wave 6C authors source art only; content/loombright/ui.kui lands in Wave 7B.</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def layout_screen_flow():
    parts = _svg_header("LOOMBRIGHT - SCREEN AND CHAMBER FLOW (WAVE 6C)",
                        "Keyboard-only, turn-based puzzle-adventure. Screens are declared in content/loombright/ui.kui (Wave 7B); this board records the source layout.")
    # screen state boxes
    boxes = {
        "title": (40, 110, 150, 54, "TITLE", "START / CHAPTER SELECT / CONTROLS / VOLUME / CREDITS"),
        "chapters": (230, 110, 150, 54, "CHAPTERS (GALLERY)", "Draft Floor, Gantry, Loomheart, BACK"),
        "play": (420, 110, 150, 54, "PLAY (TURN-BASED)", "HUD fields 0-5 + prompt + message; no crosshair"),
        "pause": (610, 110, 150, 54, "PAUSE", "RESUME / RESET CHAMBER / CONTROLS / VOLUME / RETURN TO TITLE"),
        "win": (420, 380, 150, 54, "WIN - THE LOOM SINGS", "CONTINUE / TITLE + moves and solved stats"),
        "controls": (40, 300, 150, 54, "CONTROLS", "bindings widget; no mouse rows"),
        "volume": (230, 300, 150, 54, "VOLUME", "host volume widget"),
        "credits": (610, 300, 150, 54, "CREDITS", "original work + CC0-1.0 + BACK"),
    }
    for key, (x, y, w, h, title, sub) in boxes.items():
        fill = SC_PANEL
        stroke = SC_CANDLE if key in ("title", "play", "win") else SC_STROKE
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        parts.append(f'<text x="{x + w // 2}" y="{y + 20}" text-anchor="middle" font-family="{SVG_FONT}" font-size="11" font-weight="700" fill="{SC_CANDLE if key in ("title", "play", "win") else SC_TEXT}">{escape(title)}</text>')
        # wrap subtitle to ~26 chars per line
        words = sub.split(" ")
        line = ""
        lines_out = []
        for wd in words:
            if len(line) + len(wd) + 1 > 26:
                lines_out.append(line)
                line = wd
            else:
                line = (line + " " + wd).strip()
        if line:
            lines_out.append(line)
        for i, ln in enumerate(lines_out[:3]):
            parts.append(f'<text x="{x + w // 2}" y="{y + 36 + i * 10}" text-anchor="middle" font-family="{SVG_FONT}" font-size="8" fill="{SC_DIM}">{escape(ln)}</text>')
    def arrow(x0, y0, x1, y1, color=SC_STROKE, dash=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{color}" stroke-width="2" marker-end="url(#arrow)"{d}/>')
    def label(x, y, t, color=SC_DIM):
        parts.append(f'<text x="{x}" y="{y}" font-family="{SVG_FONT}" font-size="9" fill="{color}">{escape(t)}</text>')
    arrow(190, 130, 228, 130, SC_CANDLE)
    label(192, 124, "ENTER on CHAPTER SELECT")
    arrow(380, 130, 418, 130, SC_CANDLE)
    label(382, 124, "ENTER open chamber")
    arrow(570, 130, 608, 130)
    label(572, 124, "ESC / P")
    arrow(610, 150, 570, 300 - 0, SC_STROKE, "4 3")
    label(590, 200, "return")
    # pause/play loop, win path
    arrow(495, 164, 495, 378, SC_GREEN)
    label(503, 250, "solve loomheart", SC_GREEN)
    label(503, 264, "-> win sequence", SC_GREEN)
    arrow(420, 400, 150, 400, SC_GOLD)
    parts.append(f'<path d="M 150 400 L 150 420 L 115 420 L 115 166" fill="none" stroke="{SC_GOLD}" stroke-width="2" marker-end="url(#arrow)"/>')
    label(200, 414, "CONTINUE / TITLE -> title", SC_GOLD)
    # title submenus
    arrow(115, 164, 115, 298, SC_STROKE)
    label(121, 236, "CONTROLS")
    arrow(190, 326, 228, 326, SC_STROKE, "4 3")
    label(194, 318, "BACK")
    arrow(380, 326, 608, 326, SC_STROKE, "4 3")
    label(430, 318, "BACK / ESC")
    arrow(685, 164, 685, 298, SC_STROKE)
    label(691, 236, "CREDITS")
    # chamber map panel
    cy = 464
    parts.append(f'<rect x="24" y="{cy - 14}" width="832" height="150" fill="{SC_PANEL}" stroke="{SC_STROKE}" stroke-width="1"/>')
    parts.append(f'<text x="36" y="{cy + 4}" font-family="{SVG_FONT}" font-size="12" font-weight="700" fill="{SC_CANDLE}">CHAPTER / CHAMBER MAP - 9 CHAMBERS, 0 WEAPONS, 0 ENEMIES</text>')
    chambers = [
        ("DRAFT FLOOR", ["A1 WAKE", "A2 COUNTERWEIGHT", "A3 RELAY ROW", "A4 DIALS"]),
        ("GANTRY", ["B1 BRIDGE", "B2 CIRCUIT", "B3 INTERLOCK", "B4 LANTERN"]),
        ("FINALE", ["L1 LOOMHEART (ALL FOUR FAMILIES + 10-FRAME LOOM)"]),
    ]
    yy = cy + 26
    for chapter, rows in chambers:
        parts.append(f'<text x="40" y="{yy}" font-family="{SVG_FONT}" font-size="10" font-weight="700" fill="{SC_GOLD}">{escape(chapter)}</text>')
        xx = 150
        for row in rows:
            w = max(96, len(row) * 7 + 16)
            parts.append(f'<rect x="{xx}" y="{yy - 12}" width="{w}" height="20" rx="3" fill="{SC_BG}" stroke="{SC_STROKE}" stroke-width="1"/>')
            parts.append(f'<text x="{xx + w // 2}" y="{yy + 2}" text-anchor="middle" font-family="{SVG_FONT}" font-size="9" fill="{SC_TEXT}">{escape(row)}</text>')
            xx += w + 8
            if xx > 830:
                break
        yy += 30
    parts.append(f'<text x="36" y="{cy + 128}" font-family="{SVG_FONT}" font-size="9" fill="{SC_DIM}">HUD on play: field 0 chamber, 1 objective, 2 moves (digits=4), 3 progress, 4 solved, 5 chapter; prompt and message widgets; no death screen.</text>')
    parts.append(f'<text x="24" y="626" font-family="{SVG_FONT}" font-size="10" fill="{SC_DIM}">All screens are keyboard reachable; 320x200 stage; no mouse look, no pointer lock, no crosshair, no weapon overlay.</text>')
    parts.append("</svg>")
    return "\n".join(parts)


LAYOUTS = {
    "hud_field_layout.svg": layout_hud_field_layout,
    "screen_flow.svg": layout_screen_flow,
}

LAYOUT_DESC = {
    "hud_field_layout.svg": "Annotated Loombright 320x32 HUD field layout: embedded populated example at 2x, exact field wells 0-5, prompt/message widgets, icon slots and no-crosshair notes.",
    "screen_flow.svg": "Loombright screen and chamber flow diagram: title, chapter gallery, controls, volume, credits, play, pause, win and the nine-chamber map.",
}


# ---------------------------------------------------------------------------
# Review contact sheet (not a runtime asset)
# ---------------------------------------------------------------------------

def build_overview(walls, doors, sprites, icons, emblem, mockup_canvases, palette_sheet, font_ui, font_display):
    cv = Canvas(960, 1000, INK)
    for y in range(cv.h):
        for x in range(cv.w):
            if (x + y) % 2 == 0 and hash2(x, y, 1301) < 50:
                cv.px(x, y, ramp("indigo", 1))
    cv.frame(0, 0, 959, 999, ramp("brass", 5))
    cv.frame(1, 1, 958, 998, INK)
    cv.display_text_centered(480, 12, "LOOMBRIGHT", CANDLE, shadow=INK)
    cv.text_centered(480, 34, "ORIGINAL SOURCE ART PACKAGE - KEEL P2 WAVE 6C - CC0-1.0 - 320x200", ramp("loom_bone", 9), 1)

    # palette + fonts
    y = 54
    cv.text(16, y, "PALETTE - LOOMBRIGHT 256 (.kpal SOURCE, 15 RAMPS x 16 + 16 SYSTEM)", CANDLE, 1)
    for i in range(256):
        gx = 16 + (i % 32) * 8
        gy = y + 12 + (i // 32) * 8
        cv.rect(gx, gy, gx + 6, gy + 6, i)
    cv.text(290, y + 12, "FONT_UI_8X8.PNG (ASCII 32-126, 8x8 CELL)", CANDLE, 1)
    cv.rect(289, y + 23, 289 + 128 + 2, y + 23 + 48 + 2, ramp("indigo", 2))
    cv.blit(font_ui, 290, y + 24)
    cv.text(440, y + 12, "FONT_DISPLAY_16X16.PNG (16x16 DISPLAY)", CANDLE, 1)
    cv.rect(439, y + 23, 439 + 256 + 2, y + 23 + 48 + 2, ramp("indigo", 2))
    cv.blit(font_display, 440, y + 24)
    cv.rect(724, y + 8, 724 + 104, y + 8 + 68, ramp("indigo", 2))
    cv.blit(emblem, 744, y + 10)
    cv.text(716, y + 84, "EMBLEM 64x64 + 10 UI ICONS 16x16", ramp("spindle", 8), 1)
    for i, name in enumerate(S.UI_ICONS):
        cv.rect(724 + i * 22 - 1, y + 96, 724 + i * 22 + 17, y + 96 + 18, ramp("indigo", 2))
        cv.blit(S.UI_ICONS[name](), 724 + i * 22, y + 97)

    # textures 12 walls (one row) + 4 doors (second row)
    y = 152
    cv.text(16, y, "WALL TEXTURES - 64x64 (12): PLASTER / TIMBER / BRASS / LOOM FRAME / AXLE / BLUEPRINT / GRATE / GLASS / LAMP / CURTAIN / WARP / WEFT", CANDLE, 1)
    for i, (name, tex) in enumerate(walls.items()):
        gx = 16 + i * 68
        gy = y + 14
        cv.rect(gx - 1, gy - 1, gx + 64, gy + 64, ramp("soot", 1))
        cv.blit(tex, gx, gy)
    cv.text(16, y + 84, "GATE / DOOR TEXTURES - 64x64 (4): BRASS GATE / IRON PORTCULLIS / LOOM SHUTTER / LOOMHEART EXIT", CANDLE, 1)
    for i, (name, tex) in enumerate(doors.items()):
        gx = 16 + i * 68
        gy = y + 96
        cv.rect(gx - 1, gy - 1, gx + 64, gy + 64, ramp("soot", 1))
        cv.blit(tex, gx, gy)

    # sprites grid
    sy = y + 172
    cv.text(16, sy, "SPRITE SETS (21 SETS, 58 FRAMES) - MECHANISMS / TOKENS / MACHINES / FX - INDEX 0 TRANSPARENT", CANDLE, 1)
    row_y = sy + 14
    x = 16
    for group_name, builders, frame_max in (
        ("mech", S.MECHANISM_BUILDERS, None),
        ("token", S.TOKEN_BUILDERS, None),
        ("machine", S.MACHINE_BUILDERS, None),
        ("fx", S.FX_BUILDERS, None),
    ):
        for name, (fn, n, w, h) in builders.items():
            frames = sprites[name]
            for fi in range(n):
                scale = 1
                if x + w > 944:
                    x = 16
                    row_y += 40
                cv.rect(x - 1, row_y - 1, x + w, row_y + h, ramp("indigo", 2))
                cv.blit(frames[fi], x, row_y)
                cv.px(x, row_y, ramp("brass", 11))
                x += w + 6
            if x > 944 - 48:
                x = 16
                row_y += 40
    # Loom frames row
    row_y += 72
    cv.text(16, row_y - 12, "THE GREAT LOOM CENTREPIECE - 64x64, 10 ANIMATION FRAMES (DORMANT -> SPARK -> GEARS -> WARP -> SHUTTLE -> WEFT -> LANTERNS -> GOLDEN WEAVE -> FULL SONG -> SETTLE)", CANDLE, 1)
    lx = 16
    for fi in range(10):
        cv.rect(lx - 1, row_y - 1, lx + 64, row_y + 64, ramp("indigo", 2))
        cv.blit(sprites["loom_centrepiece"][fi], lx, row_y)
        cv.text(lx + 24, row_y + 66, "%02d" % fi, ramp("spindle", 8), 1)
        lx += 70
    cv.rect(728, row_y - 1, 946, row_y + 58, ramp("indigo", 2))
    bar = compose_hud_bar()
    for sy2 in range(0, bar.h, 2):
        for sx2 in range(0, bar.w, 2):
            cv.px(752 + sx2 // 2, row_y + 6 + sy2 // 2, bar.get(sx2, sy2))
    cv.text(738, row_y + 30, "HUD BAR 320x32 (HALF-SCALE)", ramp("spindle", 8), 1)
    cv.text(738, row_y + 44, "FULL-SIZE BAR IN GAMEPLAY MOCKUP", ramp("spindle", 6), 1)

    # mockups half-scale 8 in grid
    my = row_y + 86
    cv.text(16, my, "320x200 MOCKUPS (8) - TITLE / CHAPTER SELECT / CONTROLS / VOLUME / CREDITS / GAMEPLAY / PAUSE / WIN", CANDLE, 1)
    order = list(MOCKUPS.keys())
    for i, name in enumerate(order):
        col = i % 4
        row = i // 4
        gx = 16 + col * 236
        gy = my + 12 + row * 152
        cv.rect(gx - 1, gy - 1, gx + 161, gy + 101, ramp("brass", 5))
        src = mockup_canvases[name]
        for sy2 in range(0, src.h, 2):
            for sx2 in range(0, src.w, 2):
                cv.px(gx + sx2 // 2, gy + sy2 // 2, src.get(sx2, sy2))
    cv.text(16, 986, "REVIEW CONTACT SHEET - NOT A RUNTIME ASSET - REGENERATE WITH assets/source/art/tools/generate_art.py --write", ramp("spindle", 7), 1)
    return cv
