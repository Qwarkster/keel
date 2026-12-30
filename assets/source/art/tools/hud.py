"""Redoubt HUD sources: 320x32 status bar, crosshair states, overlays.

Coordinates in this file are exact source-art coordinates used by docs/HUD.md.
Status bar local coordinates are relative to its top-left (screen y = 168 + y).
"""

from __future__ import annotations

from artlib import (
    Canvas, WHITE, INK, CREAM, AMBER, AMBER_DIM, RED, RED_DARK, GREEN, CYAN, BLUE,
    VIOLET, STEEL, SHADOW, GOLD, ramp, hash2, BAYER4, clamp, FONT_ADVANCE,
)
import sprites as S

BAR_W, BAR_H = 320, 32
BAR_Y = 168
PLAYFIELD_H = 168

# Module panels in status-bar local coordinates (inclusive)
PANELS = {
    "vital": (2, 2, 73, 29),
    "keys": (76, 2, 135, 29),
    "weapon": (138, 2, 225, 29),
    "score": (228, 2, 279, 29),
    "emblem": (282, 2, 317, 29),
}

# Dynamic slot geometry (status-bar local coordinates unless noted)
VIT_WELL = (24, 10, 72, 28)
VIT_NUM_RIGHT = 69          # right ink edge; digits 16 px pitch, y=12
KEY_SLOT_X = (78, 98, 118)
KEY_SLOT_Y = 12
AMMO_WELL = (140, 10, 188, 28)
AMMO_NUM_RIGHT = 185
RES_LABEL_X = 194
RES_LABEL_Y = 12
RES_NUM_RIGHT = 222
RES_NUM_Y = 20
SCORE_WELL = (231, 13, 278, 24)
SCORE_NUM_RIGHT = 276
SCORE_NUM_Y = 15
EMBLEM_X, EMBLEM_Y = 286, 2

# Screen-space anchors (for docs and mockups)
SCREEN_KEY_SLOTS = [(x, BAR_Y + KEY_SLOT_Y) for x in KEY_SLOT_X]
SCREEN_VIT_RIGHT = VIT_NUM_RIGHT
SCREEN_AMMO_RIGHT = AMMO_NUM_RIGHT
SCREEN_SCORE_RIGHT = SCORE_NUM_RIGHT
SCREEN_EMBLEM = (EMBLEM_X, BAR_Y + EMBLEM_Y)


def _panel(cv, x0, y0, x1, y1, rivets=True):
    # dark dither field
    cv.rect(x0, y0, x1, y1, ramp("deep", 1))
    for y in range(y0 + 1, y1):
        for x in range(x0 + 1, x1):
            if (x + y) % 2 == 0 and hash2(x, y, 601) < 90:
                cv.px(x, y, ramp("deep", 0))
    # bevel
    cv.hline(x0, x1, y0, ramp("steel", 4))
    cv.vline(x0, y0, y1, ramp("steel", 4))
    cv.hline(x0, x1, y1, ramp("steel", 1))
    cv.vline(x1, y0, y1, ramp("steel", 1))
    cv.hline(x0 + 1, x1 - 1, y0 + 1, ramp("deep", 0))
    cv.vline(x0 + 1, y0 + 1, y1 - 1, ramp("deep", 0))
    if rivets:
        for (rx, ry) in ((x0 + 2, y0 + 2), (x1 - 3, y0 + 2), (x0 + 2, y1 - 3), (x1 - 3, y1 - 3)):
            cv.px(rx, ry, ramp("steel", 8))
            cv.px(rx + 1, ry + 1, ramp("steel", 1))


def _well(cv, x0, y0, x1, y1):
    cv.rect(x0, y0, x1, y1, ramp("deep", 0))
    for y in range(y0 + 1, y1):
        for x in range(x0 + 1, x1):
            if (x + y) % 4 == 0 and hash2(x, y, 613) < 80:
                cv.px(x, y, ramp("deep", 1))
    # inset border: dark top/left, light bottom/right
    cv.hline(x0, x1, y0, ramp("deep", 2))
    cv.vline(x0, y0, y1, ramp("deep", 2))
    cv.hline(x0, x1, y1, ramp("steel", 3))
    cv.vline(x1, y0, y1, ramp("steel", 3))
    cv.px(x0, y1, ramp("steel", 1))
    cv.px(x1, y0, ramp("steel", 1))


def draw_status_bar_base():
    cv = Canvas(BAR_W, BAR_H, ramp("deep", 1))
    # outer instrument frame (2 px)
    for y in range(BAR_H):
        for x in range(BAR_W):
            e = min(x, y, BAR_W - 1 - x, BAR_H - 1 - y)
            if e == 0:
                cv.px(x, y, INK)
            elif e == 1:
                if y == 1:
                    cv.px(x, y, ramp("steel", 7) if x < 12 or x > BAR_W - 13 else ramp("rust", 4))
                elif y == BAR_H - 2:
                    cv.px(x, y, ramp("steel", 2))
                elif x == 1:
                    cv.px(x, y, ramp("steel", 6))
                else:
                    cv.px(x, y, ramp("steel", 2))
    # amber accent ticks on the top rail
    for x in range(4, BAR_W - 4, 16):
        if 70 <= x <= 250:
            cv.px(x, 0, ramp("amber", 6))
    # panels
    for name in ("vital", "keys", "weapon", "score", "emblem"):
        _panel(cv, *PANELS[name])
    # static labels
    label_col = CREAM
    cv.text(26, 3, "VIT", label_col, 1, shadow=INK, shadow_off=(1, 1))
    cv.text(80, 3, "KEYS", label_col, 1, shadow=INK, shadow_off=(1, 1))
    cv.text(234, 3, "SCORE", label_col, 1, shadow=INK, shadow_off=(1, 1))
    cv.text(194, RES_LABEL_Y, "RES", ramp("steel", 8), 1)
    # value / slot wells
    _well(cv, *VIT_WELL)
    _well(cv, *AMMO_WELL)
    _well(cv, *SCORE_WELL)
    for sx in KEY_SLOT_X:
        _well(cv, sx, KEY_SLOT_Y, sx + 15, KEY_SLOT_Y + 15)
    # vital icon
    cv.blit(S.icon_vital(), 6, 8)
    # baked idle emblem (state overlays can replace it at the same origin)
    cv.blit(S.emblem("idle"), EMBLEM_X, EMBLEM_Y)
    return cv


def draw_big_number(cv, right_ink_x, y, text, color, shadow=INK, digits=None):
    """Draw a 16x16-cell (2x) HUD number, right-aligned to right_ink_x."""
    if digits is not None:
        text = text.rjust(digits, " ") if len(str(text)) < digits else str(text)
        # zero-pad numeric values that have no spaces
        if text.strip().isdigit():
            text = text.replace(" ", "0")
    n = len(text)
    if n == 0:
        return
    cell_first = right_ink_x - 12 - 16 * (n - 1)
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        cx = cell_first + i * 16
        cv.draw_glyph(ch, cx + 2, y + 2, shadow, 2)
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        cx = cell_first + i * 16
        cv.draw_glyph(ch, cx, y, color, 2)


def draw_small_right(cv, right_ink_x, y, text, color, shadow=True):
    if shadow:
        w = len(text) * FONT_ADVANCE
        x = right_ink_x - w - 1
        cv.text(x + 1, y + 1, text, INK, 1)
    cv.text_right(right_ink_x, y, text, color, 1)


def compose_status_bar(values=None):
    cv = draw_status_bar_base()
    if values is None:
        return cv
    health = clamp(int(values.get("health", 100)), 0, 100)
    ammo = clamp(int(values.get("ammo", 0)), 0, 999)
    reserve = clamp(int(values.get("reserve", 0)), 0, 999)
    score = clamp(int(values.get("score", 0)), 0, 999999)
    weapon = str(values.get("weapon_name", ""))[:10]
    keys_held = set(values.get("keys", []))
    emblem_state = values.get("emblem", "idle")

    # VIT
    hcol = CREAM if health > 25 else ramp("crimson", 10)
    draw_big_number(cv, VIT_NUM_RIGHT, 12, str(health), hcol)
    # KEYS
    for kind, sx in zip(("amber", "verdigris", "crimson"), KEY_SLOT_X):
        if kind in keys_held:
            cv.blit(S.icon_key(kind), sx, KEY_SLOT_Y)
        else:
            cv.blit(S.icon_key_empty(), sx, KEY_SLOT_Y)
    # WEAPON / AMMO
    if weapon:
        cv.text(142, 3, weapon, CREAM, 1, shadow=INK, shadow_off=(1, 1))
    draw_big_number(cv, AMMO_NUM_RIGHT, 12, str(ammo), CREAM if ammo > 0 else ramp("crimson", 10))
    draw_small_right(cv, RES_NUM_RIGHT, RES_NUM_Y, "+%d" % reserve, AMBER)
    # SCORE (zero padded 6 digits)
    draw_small_right(cv, SCORE_NUM_RIGHT, SCORE_NUM_Y, "%06d" % score, CREAM)
    # Emblem state overlay
    if emblem_state != "idle":
        cv.blit(S.emblem(emblem_state), EMBLEM_X, EMBLEM_Y)
    return cv


# ---------------------------------------------------------------------------
# Crosshair states (16x16, transparent)
# ---------------------------------------------------------------------------

def _draw_crosshair(kind):
    cv = Canvas(16, 16)
    core = []   # (x, y, color)
    arm = CREAM
    if kind == "normal":
        for x in range(2, 6):
            core.append((x, 7, arm))
            core.append((x, 8, arm))
            core.append((15 - x, 7, arm))
            core.append((15 - x, 8, arm))
        for y in range(2, 6):
            core.append((7, y, arm))
            core.append((8, y, arm))
            core.append((7, 15 - y, arm))
            core.append((8, 15 - y, arm))
        for cx in (7, 8):
            for cy in (7, 8):
                core.append((cx, cy, AMBER))
    elif kind == "fire":
        for x in range(1, 5):
            core.append((x, 7, arm))
            core.append((x, 8, arm))
            core.append((15 - x, 7, arm))
            core.append((15 - x, 8, arm))
        for y in range(1, 5):
            core.append((7, y, arm))
            core.append((8, y, arm))
            core.append((7, 15 - y, arm))
            core.append((8, 15 - y, arm))
        for (cx, cy) in ((4, 4), (11, 4), (4, 11), (11, 11)):
            core.append((cx, cy, AMBER_DIM))
        for (cx, cy) in ((4, 12), (11, 12)):
            pass
    elif kind == "hit":
        for x in range(2, 6):
            core.append((x, 7, arm))
            core.append((x, 8, arm))
            core.append((15 - x, 7, arm))
            core.append((15 - x, 8, arm))
        for y in range(2, 6):
            core.append((7, y, arm))
            core.append((8, y, arm))
            core.append((7, 15 - y, arm))
            core.append((8, 15 - y, arm))
        for (cx, cy) in ((5, 5), (4, 4), (10, 5), (11, 4),
                         (5, 10), (4, 11), (10, 10), (11, 11)):
            core.append((cx, cy, AMBER))
        for (cx, cy) in ((1, 3), (14, 3), (1, 12), (14, 12)):
            core.append((cx, cy, ramp("amber", 8)))
        for cx in (7, 8):
            for cy in (7, 8):
                core.append((cx, cy, WHITE))
    elif kind == "use":
        for x in range(3, 6):
            core.append((x, 7, arm))
            core.append((x, 8, arm))
            core.append((15 - x, 7, arm))
            core.append((15 - x, 8, arm))
        for y in range(3, 6):
            core.append((7, y, arm))
            core.append((8, y, arm))
            core.append((7, 15 - y, arm))
            core.append((8, 15 - y, arm))
        # corner brackets = "use / interact" shape cue
        for (bx, by) in ((1, 1), (12, 1), (1, 12), (12, 12)):
            core.append((bx, by, AMBER))
            core.append((bx + 1, by, AMBER))
            core.append((bx, by + 1, AMBER))
            core.append((bx + 2, by, ramp("amber", 7)))
            core.append((bx, by + 2, ramp("amber", 7)))
        for cx in (7, 8):
            for cy in (7, 8):
                core.append((cx, cy, GREEN))
    # soft 1 px ink drop shadow (+1,+1), then cores
    core_set = {(x, y) for x, y, _c in core}
    for (x, y, _c) in core:
        sx, sy = x + 1, y + 1
        if (sx, sy) not in core_set and 0 <= sx < 16 and 0 <= sy < 16:
            cv.px(sx, sy, INK)
    for (x, y, c) in core:
        cv.px(x, y, c)
    return cv


def crosshair(kind):
    return _draw_crosshair(kind)


# ---------------------------------------------------------------------------
# Full-screen overlays (320x200, transparent index 0)
# ---------------------------------------------------------------------------

def overlay_dim():
    cv = Canvas(320, 200)
    for y in range(200):
        for x in range(320):
            if (x + y) % 2 == 0:
                cv.px(x, y, INK)
    return cv


def overlay_damage():
    cv = Canvas(320, 200)
    for y in range(200):
        for x in range(320):
            ex = min(x, 319 - x)
            ey = min(y, 199 - y)
            d = min(ex, ey)
            strength = max(0.0, 1.0 - d / 28.0)
            # corner emphasis
            corner = max(0.0, 1.0 - (ex + ey) / 46.0)
            strength = clamp(strength * 0.85 + corner * 0.45, 0.0, 1.0)
            if strength <= 0.03:
                continue
            thr = strength * 16.0
            if BAYER4[y & 3][x & 3] < thr:
                step = 4 + int(strength * 3)
                cv.px(x, y, ramp("crimson", step))
    return cv
