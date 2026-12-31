"""320x200 Redoubt reference mockups (title, menus, gameplay, pause, death, win).

The small raycaster below is *mockup composition tooling only*: it exists to
place the source textures and sprites in an authentic 320x200 reference screen.
It is not engine code; the engine lives in crates/keel-render and is owned by
the implementer.
"""

from __future__ import annotations

import math

from artlib import (
    Canvas, WHITE, INK, CREAM, AMBER, AMBER_DIM, RED, RED_DARK, GREEN, CYAN, BLUE,
    VIOLET, STEEL, SHADOW, GOLD, BLACK, VOID, ramp, hash2, BAYER4, clamp,
    PALETTE_RGB, text_ink_width, FONT_ADVANCE,
)
import artlib as A
import textures as TX
import sprites as S
import hud as HUD

W, H = 320, 200
PLAY_H = 168
HORIZON = 84
PROJ = 160.0 / 0.66  # focal length in pixels for a 320-wide view with 0.66 plane


# ---------------------------------------------------------------------------
# Shared UI helpers
# ---------------------------------------------------------------------------

def dithered_vgradient(cv, x0, y0, x1, y1, stops):
    """Vertical gradient with ordered-dither transitions.

    stops is a list of (t, palette_index) with ascending t in [0, 1].
    """
    y0, y1 = sorted((int(y0), int(y1)))
    x0, x1 = sorted((int(x0), int(x1)))
    for y in range(max(0, y0), min(cv.h - 1, y1) + 1):
        t = (y - y0) / max(1, (y1 - y0))
        seg = 0
        for i in range(len(stops) - 1):
            if t >= stops[i][0]:
                seg = i
        t0, c0 = stops[seg]
        t1, c1 = stops[seg + 1] if seg + 1 < len(stops) else stops[seg]
        local = 0.0 if t1 <= t0 else clamp((t - t0) / (t1 - t0), 0.0, 1.0)
        for x in range(max(0, x0), min(cv.w - 1, x1) + 1):
            cv.px(x, y, c1 if BAYER4[y & 3][x & 3] < local * 16 else c0)


def edge_vignette(cv, x0=0, y0=0, x1=None, y1=None, depth=24, color=None, density=0.75):
    x1 = cv.w - 1 if x1 is None else x1
    y1 = cv.h - 1 if y1 is None else y1
    color = INK if color is None else color
    for y in range(max(0, y0), min(cv.h - 1, y1) + 1):
        for x in range(max(0, x0), min(cv.w - 1, x1) + 1):
            e = min(x - x0, y - y0, x1 - x, y1 - y)
            if e >= depth:
                continue
            strength = (1.0 - e / float(depth)) * density
            if BAYER4[y & 3][x & 3] < strength * 16:
                cv.px(x, y, color)


def beveled_panel(cv, x0, y0, x1, y1, fill="slate", border="steel", fill_step=2,
                  shadow=True, accent=AMBER):
    if shadow:
        cv.rect(x0 + 2, y0 + 2, x1 + 2, y1 + 2, INK)
        cv.rect(x0 + 1, y0 + 1, x1 + 1, y1 + 1, INK)
    cv.rect(x0, y0, x1, y1, ramp(fill, fill_step))
    for y in range(y0 + 1, y1):
        for x in range(x0 + 1, x1):
            if (x + y) % 2 == 0 and hash2(x, y, 701) < 55:
                cv.px(x, y, ramp(fill, max(0, fill_step - 1)))
    # outer ink keyline
    cv.frame(x0, y0, x1, y1, INK)
    # steel bevel inside the keyline
    cv.hline(x0 + 1, x1 - 1, y0 + 1, ramp(border, 6))
    cv.vline(x0 + 1, y0 + 1, y1 - 1, ramp(border, 5))
    cv.hline(x0 + 1, x1 - 1, y1 - 1, ramp(border, 2))
    cv.vline(x1 - 1, y0 + 1, y1 - 1, ramp(border, 2))
    cv.hline(x0 + 2, x1 - 2, y0 + 2, ramp(border, 2))
    cv.vline(x0 + 2, y0 + 2, y1 - 2, ramp(border, 2))
    cv.hline(x0 + 2, x1 - 2, y1 - 2, ramp(border, 5))
    cv.vline(x1 - 2, y0 + 2, y1 - 2, ramp(border, 5))
    # amber corner brackets
    for (cx, cy, sx, sy) in ((x0 + 4, y0 + 4, 1, 1), (x1 - 4, y0 + 4, -1, 1),
                             (x0 + 4, y1 - 4, 1, -1), (x1 - 4, y1 - 4, -1, -1)):
        for k in range(5):
            cv.px(cx + sx * k, cy, ramp("amber", 7))
            cv.px(cx, cy + sy * k, ramp("amber", 6))
    # rivets
    for (rx, ry) in ((x0 + 7, y0 + 7), (x1 - 8, y0 + 7), (x0 + 7, y1 - 8), (x1 - 8, y1 - 8)):
        cv.px(rx, ry, ramp(border, 10))
        cv.px(rx + 1, ry, ramp(border, 5))
        cv.px(rx, ry + 1, ramp(border, 5))
        cv.px(rx + 1, ry + 1, ramp(border, 1))


def draw_chevron_rule(cv, x0, x1, y, color, color_dim=None):
    mid = (x0 + x1) // 2
    color_dim = ramp("steel", 3) if color_dim is None else color_dim
    cv.hline(x0, mid - 8, y, color_dim)
    cv.hline(mid + 8, x1, y, color_dim)
    for i in range(4):
        cv.px(mid - 5 + i, y + 2 - i, color)
        cv.px(mid + 5 - i, y + 2 - i, color)
    cv.px(mid - 6, y + 3, color_dim)
    cv.px(mid + 6, y + 3, color_dim)


def draw_cursor(cv, x, y, color=AMBER):
    # small right-pointing chevron at (x, y) top-left, 6x8
    for i in range(3):
        cv.vline(x + i, y + i, y + 5 - i, color)
    cv.px(x + 3, y + 3, ramp("amber", 13) if color == AMBER else color)
    cv.px(x + 1, y + 1, ramp("amber", 13) if color == AMBER else color)
    cv.vline(x + 1, y + 5, y + 7, ramp("amber", 5) if color == AMBER else color)


def menu_row(cv, x, y, text, selected=False, bar=(0, 0), disabled=False):
    if selected:
        bx0, bx1 = bar
        cv.rect(bx0, y - 3, bx1, y + 9, ramp("rust", 2))
        cv.hline(bx0, bx1, y - 3, ramp("amber", 5))
        cv.hline(bx0, bx1, y + 9, ramp("amber", 3))
        cv.vline(bx0, y - 3, y + 9, ramp("amber", 5))
        cv.vline(bx1, y - 3, y + 9, ramp("amber", 3))
        draw_cursor(cv, bx0 + 6, y - 1, AMBER)
        color = AMBER
    elif disabled:
        color = ramp("steel", 5)
    else:
        color = CREAM
    cv.text(x, y, text, color, 1, shadow=INK, shadow_off=(1, 1))


def menu_background(title):
    cv = Canvas(W, H, ramp("deep", 0))
    dithered_vgradient(cv, 0, 0, W - 1, H - 1, [
        (0.0, ramp("deep", 1)), (0.40, ramp("deep", 2)), (0.78, ramp("slate", 2)), (1.0, ramp("deep", 2)),
    ])
    # subtle chevron hatch on the side margins
    for y in range(36, 182):
        for x in range(0, W):
            if (x < 20) or (x > W - 21):
                if (x + abs(y - 110)) % 12 == 0 and hash2(x // 2, y // 2, 711) < 150:
                    cv.px(x, y, ramp("slate", 2))
    edge_vignette(cv, 0, 0, W - 1, H - 1, depth=30, color=INK, density=0.55)
    # header strip
    cv.rect(0, 0, W - 1, 31, ramp("deep", 0))
    for y in range(0, 32):
        for x in range(W):
            if hash2(x // 3, y // 3, 713) < 24:
                cv.px(x, y, ramp("deep", 1))
    cv.hline(0, W - 1, 32, INK)
    cv.hline(0, W - 1, 33, ramp("steel", 4))
    for x in range(8, W - 8, 12):
        cv.px(x, 32, ramp("amber", 6))
    draw_emblem_scaled(cv, 8, 2, 1, "idle")
    draw_emblem_scaled(cv, 284, 2, 1, "ready")
    cv.text_centered(160, 9, title, CREAM, 2, shadow=INK, shadow_off=(2, 2))
    draw_chevron_rule(cv, 68, 252, 25, ramp("amber", 7))
    # footer strip
    cv.rect(0, 183, W - 1, H - 1, ramp("deep", 0))
    cv.hline(0, W - 1, 182, INK)
    cv.hline(0, W - 1, 183, ramp("steel", 4))
    for x in range(8, W - 8, 12):
        cv.px(x, 183, ramp("amber", 6))
    return cv


def draw_emblem_scaled(cv, x, y, scale, state):
    e = S.emblem(state)
    for sy in range(e.h):
        for sx in range(e.w):
            c = e.p[sy * e.w + sx]
            if c == 0:
                continue
            for oy in range(scale):
                for ox in range(scale):
                    cv.px(x + sx * scale + ox, y + sy * scale + oy, c)


def footer_text(cv, text, color=None, y=188):
    color = ramp("steel", 9) if color is None else color
    cv.text_centered(160, y, text, color, 1, shadow=INK, shadow_off=(1, 1))


# ---------------------------------------------------------------------------
# Title screen vista (original Redoubt beacon tower at dusk)
# ---------------------------------------------------------------------------

def _cloud(cv, cx, cy, rx, ry, body, rim, seed=0, density=0.85):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d > 1.0:
                continue
            if d > 0.62 and hash2(x // 2, y, seed) % 100 > int(density * 100):
                continue
            if y < cy - ry * 0.15:
                c = rim
            else:
                c = body
            if hash2(x, y, seed + 5) < 26:
                c = rim if (y > cy - ry * 0.15) else body
            cv.px(x, y, c)


def _draw_dusk_vista(cv):
    # overcast dusk sky
    dithered_vgradient(cv, 0, 0, W - 1, 118, [
        (0.0, ramp("deep", 1)),
        (0.30, ramp("deep", 2)),
        (0.58, ramp("deep", 3)),
        (0.78, ramp("slate", 3)),
        (0.90, ramp("slate", 4)),
        (1.0, ramp("slate", 5)),
    ])
    # warm storm-light break near the horizon (right side)
    for y in range(70, 120):
        for x in range(120, W):
            t = (y - 70) / 50.0
            peak = math.exp(-((x - 262) / 110.0) ** 2)
            strength = clamp((t ** 2) * peak * 1.15, 0.0, 1.0)
            if BAYER4[y & 3][x & 3] < strength * 11:
                cv.px(x, y, ramp("amber", 3 if strength < 0.55 else 5))
            elif strength > 0.6 and BAYER4[y & 3][x & 3] > 14:
                cv.px(x, y, ramp("rust", 4))
    # storm clouds
    _cloud(cv, 62, 28, 86, 16, ramp("deep", 1), ramp("slate", 3), seed=17)
    _cloud(cv, 196, 22, 74, 13, ramp("deep", 1), ramp("slate", 3), seed=23)
    _cloud(cv, 286, 46, 66, 15, ramp("deep", 1), ramp("slate", 4), seed=29)
    _cloud(cv, 122, 58, 68, 13, ramp("deep", 2), ramp("slate", 4), seed=31)
    _cloud(cv, 236, 76, 84, 12, ramp("deep", 2), ramp("rust", 5), seed=37)
    _cloud(cv, 34, 84, 58, 10, ramp("deep", 2), ramp("slate", 4), seed=41)
    # sea
    dithered_vgradient(cv, 0, 116, W - 1, 176, [
        (0.0, ramp("slate", 5)), (0.10, ramp("slate", 4)), (0.28, ramp("deep", 3)),
        (0.60, ramp("deep", 2)), (1.0, ramp("deep", 1)),
    ])
    cv.hline(0, W - 1, 116, ramp("slate", 5))
    cv.hline(0, W - 1, 117, ramp("deep", 4))
    # wave streaks
    for i in range(90):
        wx = hash2(i, 3, 811) % 316
        wy = 120 + hash2(i, 7, 813) % 68
        ln = 3 + hash2(i, 11, 815) % 9
        col = ramp("deep", 4) if i % 3 else ramp("ice", 7)
        if wy < 132 and wx > 150 and i % 4 == 0:
            col = ramp("amber", 4)
        for k in range(ln):
            if 0 <= wx + k < W:
                cv.px(wx + k, wy, col)
        if i % 4 == 0:
            cv.px(wx + ln // 2, wy + 1, ramp("deep", 1))
    # distant headland
    cv.poly_fill([(150, 140), (190, 128), (226, 132), (250, 142), (250, 152), (140, 152)],
                 ramp("deep", 1))
    cv.poly_fill([(150, 140), (190, 128), (226, 132), (228, 136), (190, 132), (158, 142)],
                 ramp("slate", 2))
    # rock crag and fortification silhouette
    cv.poly_fill([(206, 176), (224, 146), (244, 132), (288, 126), (312, 140),
                  (319, 166), (319, 199), (200, 199)], ramp("deep", 0))
    cv.poly_fill([(224, 146), (244, 132), (288, 126), (296, 132), (262, 138), (238, 148)],
                 ramp("slate", 2))
    # rampart wall with crenellations
    cv.rect(214, 128, 252, 146, ramp("deep", 0))
    for mx in range(214, 252, 8):
        cv.rect(mx, 123, mx + 4, 128, ramp("deep", 0))
        cv.hline(mx, mx + 4, 123, ramp("slate", 2))
    cv.hline(214, 252, 128, ramp("slate", 3))
    cv.hline(214, 252, 129, ramp("slate", 1))
    # lit arrow slits on the wall
    for wx in (222, 234, 244):
        cv.vline(wx, 134, 139, ramp("amber", 9))
        cv.vline(wx, 135, 138, ramp("amber", 13))
        cv.px(wx, 136, WHITE)
    # beacon tower body
    body_pts = [(248, 150), (250, 92), (274, 92), (278, 150)]
    cv.poly_fill(body_pts, ramp("slate", 1))
    for y in range(92, 150):
        for x in range(248, 280):
            # inside tapered tower?
            left = 250 - (y - 92) * (2.0 / 58.0)
            right = 274 + (y - 92) * (4.0 / 58.0)
            if left <= x <= right:
                c = ramp("slate", 1)
                if x <= left + 2:
                    c = ramp("slate", 3)
                elif x >= right - 2:
                    c = ramp("deep", 0)
                elif (y % 9 == 0):
                    c = ramp("deep", 0)
                elif hash2(x // 2, y // 3, 821) > 225:
                    c = ramp("slate", 2)
                cv.px(x, y, c)
    # gallery
    cv.rect(244, 86, 282, 94, ramp("slate", 1))
    cv.hline(244, 282, 86, ramp("slate", 4))
    cv.hline(244, 282, 87, ramp("slate", 3))
    cv.hline(244, 282, 94, ramp("deep", 0))
    for gx in range(246, 282, 6):
        cv.rect(gx, 80, gx + 2, 86, ramp("deep", 0))
        cv.vline(gx, 80, 86, ramp("slate", 3))
    # lantern room
    cv.rect(252, 64, 274, 86, ramp("deep", 0))
    for y in range(66, 84):
        for x in range(254, 273):
            dx = (x - 263.0) / 9.0
            dy = (y - 75.0) / 9.0
            d = dx * dx + dy * dy
            if d <= 1.0:
                if d < 0.10:
                    c = WHITE
                elif d < 0.35:
                    c = ramp("amber", 14)
                elif d < 0.7:
                    c = ramp("amber", 11)
                else:
                    c = ramp("amber", 7)
                cv.px(x, y, c)
    cv.frame(252, 64, 274, 86, INC_BLACK := INK)
    for bx in (258, 263, 268):
        cv.vline(bx, 64, 86, ramp("deep", 0))
    cv.hline(252, 274, 74, ramp("deep", 0))
    # lantern light beams (dithered wedges across the sky, left-upward)
    for y in range(8, 120):
        for x in range(30, 266):
            # wedge from (256, 75) toward upper-left
            ang = math.atan2(y - 75, x - 256)
            rel = ang - math.radians(198)
            if rel < 0:
                rel += math.tau
            if rel > math.tau:
                rel -= math.tau
            if rel < math.radians(18) or rel > math.tau - math.radians(36):
                dist = math.hypot(x - 256, y - 75)
                if 16 < dist < 250:
                    if BAYER4[y & 3][x & 3] < (8 if dist < 120 else 4):
                        cv.px(x, y, ramp("amber", 4 if dist < 110 else 3))
    # roof dome + finial ring
    cv.poly_fill([(250, 64), (263, 48), (276, 64)], ramp("slate", 2))
    cv.line(252, 63, 263, 50, ramp("slate", 5))
    cv.line(263, 48, 275, 63, ramp("deep", 0))
    cv.vline(263, 38, 49, ramp("slate", 3))
    cv.ellipse_outline(263, 34, 5, 5, ramp("amber", 8), thickness=1)
    cv.px(263, 29, ramp("amber", 11))
    cv.px(259, 34, ramp("amber", 11), )
    # hanging chevron banner
    cv.poly_fill([(252, 102), (262, 102), (262, 122), (257, 117), (252, 122)],
                 ramp("verdigris", 4))
    cv.poly_fill([(254, 106), (260, 106), (260, 116), (257, 112), (254, 116)],
                 ramp("amber", 8))
    # tower windows
    for wy in (104, 128):
        cv.rect(263, wy, 266, wy + 4, ramp("deep", 0))
        cv.vline(264, wy, wy + 3, ramp("amber", 10))
        cv.px(264, wy + 1, WHITE)
    # foreground cliff ledge
    pts = [(0, 182), (36, 176), (84, 180), (132, 188), (188, 186), (240, 192),
           (286, 184), (319, 188), (319, 199), (0, 199)]
    cv.poly_fill(pts, ramp("deep", 0))
    for x in range(W):
        # rim highlight along the ledge top
        for y in range(176, 196):
            if cv.get(x, y) == ramp("deep", 0) and cv.get(x, y - 1) != ramp("deep", 0):
                cv.px(x, y, ramp("slate", 2))
                if hash2(x, y, 823) < 90:
                    cv.px(x, y - 1, ramp("slate", 1))
                break
    # broken railing post in the lower-left foreground
    cv.rect(8, 160, 12, 186, ramp("deep", 0))
    cv.vline(9, 160, 186, ramp("slate", 3))
    cv.rect(0, 162, 24, 165, ramp("deep", 0))
    cv.hline(0, 24, 162, ramp("slate", 3))


def mockup_title():
    cv = Canvas(W, H, ramp("deep", 0))
    _draw_dusk_vista(cv)
    # emblem + logo lockup
    draw_emblem_scaled(cv, 16, 18, 1, "idle")
    cv.text(50, 20, "REDOUBT", WHITE, 3, shadow=INK, shadow_off=(3, 3))
    # amber underline bar accents under the title
    for x in range(52, 210, 8):
        cv.px(x, 46, ramp("amber", 7))
        cv.px(x, 47, ramp("amber", 4))
    cv.text(52, 52, "KEEL ENGINE DEMO", AMBER, 1, shadow=INK, shadow_off=(1, 1))
    draw_chevron_rule(cv, 52, 210, 66, ramp("amber", 7), ramp("steel", 4))
    # menu panel
    beveled_panel(cv, 20, 104, 190, 180, fill="slate", border="steel", fill_step=2, shadow=True)
    menu_row(cv, 46, 114, "START", True, bar=(30, 182))
    menu_row(cv, 46, 128, "CONTROLS")
    menu_row(cv, 46, 142, "VOLUME")
    menu_row(cv, 46, 156, "CREDITS")
    # window light spill on the panel bottom edge
    for x in range(30, 180, 7):
        cv.px(x, 179, ramp("deep", 2))
    footer_text(cv, "ARROWS SELECT    ENTER CONFIRM", CREAM, y=188)
    cv.text_right(312, 188, "V0.1", ramp("steel", 8), 1)
    return cv


# ---------------------------------------------------------------------------
# Menu screens: controls, volume, credits
# ---------------------------------------------------------------------------

def mockup_controls():
    cv = menu_background("CONTROLS")
    beveled_panel(cv, 24, 42, 295, 176, fill="slate", border="steel", fill_step=2, shadow=False)
    rows = [
        ("W A S D", "MOVE / STRAFE"),
        ("MOUSE", "LOOK"),
        ("LMB / SPACE", "FIRE"),
        ("E", "USE / INTERACT"),
        ("1 / 2", "SWITCH WEAPON"),
        ("P", "PAUSE"),
        ("ESC", "RELEASE / BACK"),
        ("M", "MUTE AUDIO"),
        ("F", "FULLSCREEN"),
        ("ENTER", "CONFIRM"),
    ]
    y = 50
    for keys, action in rows:
        ink_w = text_ink_width(keys, 1)
        box_x0 = 38
        box_x1 = box_x0 + ink_w + 14
        # keycap plate
        cv.rect(box_x0, y - 2, box_x1, y + 10, ramp("steel", 3))
        cv.hline(box_x0, box_x1, y - 2, ramp("steel", 8))
        cv.vline(box_x0, y - 2, y + 10, ramp("steel", 7))
        cv.hline(box_x0, box_x1, y + 10, ramp("steel", 1))
        cv.vline(box_x1, y - 2, y + 10, ramp("steel", 1))
        cv.text(box_x0 + 7, y, keys, CREAM, 1, shadow=INK, shadow_off=(1, 1))
        # chevron separator
        cv.px(150, y + 3, ramp("amber", 7))
        cv.px(151, y + 4, ramp("amber", 8))
        cv.px(150, y + 5, ramp("amber", 7))
        cv.text(160, y, action, ramp("bone", 12), 1, shadow=INK, shadow_off=(1, 1))
        y += 12
    footer_text(cv, "ESC BACK", CREAM)
    return cv


def _volume_meter(cv, x, y, pct, selected=False):
    segs = 10
    filled = int(round(pct / 10.0))
    for i in range(segs):
        sx0 = x + i * 10
        sx1 = sx0 + 7
        if i < filled:
            cv.rect(sx0, y, sx1, y + 8, ramp("amber", 10 if selected else 8))
            cv.hline(sx0, sx1, y, ramp("amber", 14 if selected else 11))
            cv.hline(sx0, sx1, y + 8, ramp("rust", 5))
            cv.vline(sx1, y, y + 8, ramp("rust", 4))
        else:
            cv.rect(sx0, y, sx1, y + 8, ramp("deep", 1))
            cv.hline(sx0, sx1, y, ramp("steel", 2))
            cv.hline(sx0, sx1, y + 8, ramp("steel", 4))
            cv.vline(sx1, y, y + 8, ramp("steel", 3))


def mockup_volume():
    cv = menu_background("VOLUME")
    beveled_panel(cv, 48, 46, 271, 148, fill="slate", border="steel", fill_step=2, shadow=False)
    rows = [("MASTER", 70, True), ("MUSIC", 55, False), ("SFX", 80, False)]
    y = 62
    for label, pct, selected in rows:
        if selected:
            cv.rect(56, y - 5, 263, y + 14, ramp("rust", 2))
            cv.frame(56, y - 5, 263, y + 14, ramp("amber", 5))
            draw_cursor(cv, 62, y + 1, AMBER)
            lx = 74
            col = AMBER
        else:
            lx = 74
            col = CREAM
        cv.text(lx, y, label, col, 1, shadow=INK, shadow_off=(1, 1))
        _volume_meter(cv, 132, y, pct, selected)
        cv.text_right(257, y, "%d%%" % pct, col, 1)
        y += 22
    cv.text_centered(160, 128, "AUDIO STARTS ON YOUR FIRST CLICK", ramp("steel", 8), 1)
    footer_text(cv, "LEFT / RIGHT ADJUST    ESC BACK", CREAM)
    return cv


def mockup_credits():
    cv = menu_background("CREDITS")
    beveled_panel(cv, 16, 40, 303, 178, fill="slate", border="steel", fill_step=2, shadow=False)
    lines = [
        ("REDOUBT", AMBER),
        ("A KEEL ENGINE DEMO", CREAM),
        ("", CREAM),
        ("ENGINE & TOOLS - KEEL TEAM", ramp("bone", 12)),
        ("ORIGINAL CODE - MIT OR APACHE-2.0", ramp("steel", 9)),
        ("ART & DESIGN - FRONTEND", ramp("bone", 12)),
        ("ORIGINAL PIXEL ART - CC0-1.0", ramp("steel", 9)),
        ("SOUND - GENERALIST", ramp("bone", 12)),
        ("ORIGINAL AUDIO - CC0-1.0", ramp("steel", 9)),
        ("NO THIRD-PARTY ASSETS OR MARKS", ramp("amber", 8)),
        ("AN INDEPENDENT PROJECT", ramp("amber", 8)),
        ("NOT AFFILIATED WITH ID SOFTWARE", ramp("steel", 9)),
        ("THANK YOU FOR PLAYING", ramp("signal", 9)),
    ]
    y = 48
    for text, color in lines:
        if text:
            cv.text_centered(160, y, text, color, 1, shadow=INK, shadow_off=(1, 1))
        y += 10
    footer_text(cv, "ESC BACK", CREAM)
    return cv


# ---------------------------------------------------------------------------
# Gameplay reference (mockup-only raycaster composition)
# ---------------------------------------------------------------------------

_GAME_GRID = [
    ["#", "#", "P", "#", "G", "#", "#", "#"],
    ["#", None, None, None, None, None, "L", "#"],
    ["#", None, None, None, None, None, "I", "#"],
    ["#", None, None, None, None, None, "C", "#"],
    ["#", "T", "M", "T", "S", "T", "#", "#"],
]

_GRID_TEX = {
    "#": TX.tex_beacon_brick,
    "S": TX.tex_slate_block,
    "P": TX.tex_rust_plate,
    "G": TX.tex_steel_grate,
    "T": TX.tex_verdigris_tile,
    "M": TX.tex_moss_stone,
    "C": TX.tex_signal_panel,
    "L": TX.tex_beacon_inset,
    "I": TX.tex_door_iron,
}


def _render_viewport(pos_x=2.25, pos_y=2.5):
    cv = Canvas(W, PLAY_H, INK)
    tex_cache = {}
    for key, fn in _GRID_TEX.items():
        tex_cache[key] = fn()
    dir_x, dir_y = 1.0, 0.0
    plane_x, plane_y = 0.0, 0.66
    zbuf = [1e9] * W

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
        while not hit and guard < 64:
            if sdx < sdy:
                sdx += ddx
                map_x += step_x
                side = 0
            else:
                sdy += ddy
                map_y += step_y
                side = 1
            guard += 1
            if map_y < 0 or map_y >= len(_GAME_GRID) or map_x < 0 or map_x >= len(_GAME_GRID[0]):
                hit = True
            elif _GAME_GRID[map_y][map_x] is not None:
                hit = True
        if map_y < 0 or map_y >= len(_GAME_GRID) or map_x < 0 or map_x >= len(_GAME_GRID[0]):
            cell = "#"
        else:
            cell = _GAME_GRID[map_y][map_x] or "#"
        if side == 0:
            perp = (map_x - pos_x + (1 - step_x) / 2.0) / rdx
        else:
            perp = (map_y - pos_y + (1 - step_y) / 2.0) / rdy
        perp = max(0.05, perp)
        zbuf[x] = perp
        line_h = max(1, int(PROJ / perp))
        top = HORIZON - line_h // 2
        bot = top + line_h - 1

        # ceiling flat palette bands
        ceil_end = min(PLAY_H - 1, top - 1)
        for y in range(0, ceil_end + 1):
            dist = (0.5 * PROJ) / max(0.5, HORIZON - y)
            s = 6.2 - dist * 0.75 + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) * 1.1
            cv.px(x, y, ramp("deep", clamp(int(round(s)), 1, 6)))
        # floor flat palette bands
        floor_start = max(0, bot + 1)
        for y in range(floor_start, PLAY_H):
            dist = (0.5 * PROJ) / max(0.5, y - HORIZON)
            s = 8.8 - dist * 0.75 + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) * 1.1
            cv.px(x, y, ramp("slate", clamp(int(round(s)), 1, 8)))

        tex = tex_cache[cell]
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
        shade = int(max(0.0, (perp - 1.2) * 0.75)) + (1 if side == 1 else 0)
        y0 = max(0, top)
        y1 = min(PLAY_H - 1, bot)
        for y in range(y0, y1 + 1):
            tex_y = clamp(((y - top) * 64) // line_h, 0, 63)
            idx = tex.get(tex_x, tex_y)
            if shade > 0:
                idx = A.darken(idx, shade, floor=0)
            cv.px(x, y, idx)
    return cv, zbuf


def _draw_billboard(cv, src, wx, wy, world_h, pos_x, pos_y, zbuf):
    dir_x, dir_y = 1.0, 0.0
    plane_x, plane_y = 0.0, 0.66
    sx_ = wx - pos_x
    sy_ = wy - pos_y
    inv_det = 1.0 / (plane_x * dir_y - dir_x * plane_y)
    t_x = inv_det * (dir_y * sx_ - dir_x * sy_)
    t_y = inv_det * (-plane_y * sx_ + plane_x * sy_)
    if t_y <= 0.1:
        return
    screen_x = int((W / 2.0) * (1.0 + t_x / t_y))
    h_px = max(1, int(world_h * PROJ / t_y))
    w_px = max(1, int(h_px * src.w / src.h))
    floor_y = HORIZON + 0.5 * PROJ / t_y
    top = int(floor_y - h_px)
    left = screen_x - w_px // 2
    shade = int(max(0.0, (t_y - 0.8) * 1.0))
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
                idx = A.darken(idx, shade, floor=0)
            cv.px(col, y, idx)


def mockup_gameplay():
    cv = Canvas(W, H, INK)
    view, zbuf = _render_viewport()
    # billboards (far to near) are composed into the viewport before HUD blit
    _draw_billboard(view, S.sentinel_frame("idle_00"), 4.8, 2.42, 0.78, 2.25, 2.5, zbuf)
    _draw_billboard(view, S.item_medkit(False), 3.9, 2.0, 0.20, 2.25, 2.5, zbuf)
    cv.blit(view, 0, 0)
    # first-person weapon (64x64 frame anchored bottom-centre at (128, 104))
    cv.blit(S.weapon_frame("tidecaster", "idle_00"), 128, 104)
    # crosshair
    cv.blit(HUD.crosshair("normal"), 152, 76)
    # pickup message: 2px amber marker at x=4..5, text at x=10 y=8
    cv.rect(4, 8, 5, 15, AMBER)
    cv.px(4, 8, WHITE)
    cv.text(10, 8, "RIVET TIN +16", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    # HUD status bar
    bar = HUD.compose_status_bar(dict(
        health=86, ammo=24, reserve=72, score=1250, weapon_name="TIDECASTER",
        keys=["amber", "verdigris"], emblem="idle",
    ))
    cv.blit(bar, 0, PLAY_H)
    return cv


def mockup_pause():
    base = mockup_gameplay()
    cv = base.copy()
    cv.blit(HUD.overlay_dim(), 0, 0, transparent=0)
    beveled_panel(cv, 64, 44, 255, 158, fill="slate", border="steel", fill_step=2, shadow=True)
    cv.text_centered(160, 54, "PAUSED", CREAM, 2, shadow=INK, shadow_off=(2, 2))
    draw_chevron_rule(cv, 96, 224, 74, ramp("amber", 7))
    menu_row(cv, 92, 88, "RESUME", True, bar=(76, 244))
    menu_row(cv, 92, 104, "RESTART LEVEL")
    menu_row(cv, 92, 120, "CONTROLS")
    menu_row(cv, 92, 136, "QUIT TO TITLE")
    footer_text(cv, "ESC RESUME", CREAM, y=184)
    return cv


# ---------------------------------------------------------------------------
# Death and win screens
# ---------------------------------------------------------------------------

def mockup_death():
    cv = Canvas(W, H, ramp("deep", 0))
    dithered_vgradient(cv, 0, 0, W - 1, H - 1, [
        (0.0, ramp("deep", 1)), (0.35, ramp("crimson", 2)), (0.72, ramp("crimson", 3)),
        (1.0, ramp("deep", 2)),
    ])
    edge_vignette(cv, 0, 0, W - 1, H - 1, depth=40, color=INK, density=0.85)
    # dimmed broken beacon seal motif
    draw_emblem_scaled(cv, 118, 8, 3, "alert")
    # shattered ring ticks
    for ang in range(15, 360, 30):
        if ang % 90 < 15:
            continue
        a = math.radians(ang)
        for r in (50, 54):
            x = int(round(160 + math.cos(a) * r))
            y = int(round(50 + math.sin(a) * r * 0.95))
            cv.px(x, y, ramp("crimson", 7))
    cv.text_centered(160, 102, "SIGNAL LOST", WHITE, 2, shadow=INK, shadow_off=(2, 2))
    cv.text_centered(160, 120, "THE REDOUBT HOLDS", AMBER, 1, shadow=INK, shadow_off=(1, 1))
    beveled_panel(cv, 38, 130, 281, 154, fill="slate", border="steel", fill_step=2, shadow=False)
    cv.text_centered(160, 134, "SCORE 001250    TIME 02:18", CREAM, 1)
    cv.text_centered(160, 145, "KILLS 4 / 18    TREASURE 25%", ramp("bone", 11), 1)
    menu_row(cv, 122, 164, "RETRY", True, bar=(108, 212))
    cv.text(146, 178, "TITLE", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    footer_text(cv, "ENTER CONFIRM", CREAM, y=189)
    return cv


def mockup_win():
    cv = Canvas(W, H, ramp("deep", 0))
    # dawn sky
    dithered_vgradient(cv, 0, 0, W - 1, 92, [
        (0.0, ramp("deep", 2)),
        (0.25, ramp("deep", 3)),
        (0.50, ramp("violet", 4)),
        (0.70, ramp("rust", 6)),
        (0.86, ramp("amber", 8)),
        (1.0, ramp("amber", 11)),
    ])
    # sun / relit beacon halo at right horizon
    for y in range(18, 94):
        for x in range(210, 320):
            d = math.hypot(x - 272, y - 84)
            if d < 30 and BAYER4[y & 3][x & 3] < (30 - d) * 0.85:
                cv.px(x, y, ramp("amber", 14 if d < 16 else 10))
            elif d < 62 and BAYER4[y & 3][x & 3] < max(0, 40 - d) * 0.35:
                cv.px(x, y, ramp("amber", 7))
    cv.ellipse_fill(272, 84, 13, 13, ramp("amber", 15))
    cv.ellipse_fill(272, 84, 8, 8, WHITE)
    # clouds
    _cloud(cv, 70, 24, 72, 11, ramp("deep", 2), ramp("amber", 5), seed=43, density=0.7)
    _cloud(cv, 180, 40, 60, 9, ramp("rust", 4), ramp("amber", 7), seed=47, density=0.65)
    _cloud(cv, 286, 26, 50, 9, ramp("deep", 2), ramp("violet", 4), seed=53, density=0.6)
    # sea
    dithered_vgradient(cv, 0, 90, W - 1, 150, [
        (0.0, ramp("amber", 8)), (0.12, ramp("rust", 5)), (0.35, ramp("deep", 5)),
        (0.7, ramp("deep", 3)), (1.0, ramp("deep", 2)),
    ])
    cv.hline(0, W - 1, 90, ramp("amber", 10))
    for i in range(70):
        wx = hash2(i, 5, 831) % 312
        wy = 94 + hash2(i, 9, 833) % 46
        ln = 3 + hash2(i, 13, 835) % 10
        col = ramp("amber", 10 if wy < 106 else 6) if 170 < wx < 310 else ramp("deep", 4)
        for k in range(ln):
            if 0 <= wx + k < W:
                cv.px(wx + k, wy, col)
    # headland with relit beacon tower on the left
    cv.poly_fill([(0, 132), (20, 112), (46, 106), (74, 112), (96, 128), (110, 148),
                  (0, 150)], ramp("deep", 0))
    cv.poly_fill([(20, 112), (46, 106), (74, 112), (76, 118), (48, 112), (22, 118)],
                 ramp("slate", 2))
    tx, ty = 46, 64
    cv.shaded_poly([(38, 132), (40, 82), (54, 82), (58, 132)], "slate", smin=1, smax=5, dither=True)
    cv.rect(34, 76, 60, 84, ramp("slate", 2))
    cv.hline(34, 60, 76, ramp("slate", 6))
    cv.rect(41, 56, 53, 76, ramp("deep", 0))
    cv.ellipse_fill(47, 66, 6, 7, ramp("amber", 14))
    cv.ellipse_fill(47, 66, 3.4, 4, WHITE)
    cv.frame(41, 56, 53, 76, INK)
    cv.vline(45, 56, 76, ramp("deep", 0))
    cv.vline(49, 56, 76, ramp("deep", 0))
    cv.poly_fill([(39, 56), (47, 42), (55, 56)], ramp("slate", 2))
    cv.line(41, 55, 47, 44, ramp("slate", 6))
    cv.vline(47, 32, 43, ramp("slate", 4))
    cv.ellipse_outline(47, 29, 5, 5, ramp("amber", 10), thickness=1)
    # sweeping light beam to the right
    for y in range(8, 118):
        for x in range(52, W):
            ang = math.atan2(y - 66, x - 47)
            if math.radians(-22) <= ang <= math.radians(14):
                dist = math.hypot(x - 47, y - 66)
                if 12 < dist < 280 and BAYER4[y & 3][x & 3] < (10 if dist < 150 else 5):
                    cv.px(x, y, ramp("amber", 5 if dist < 120 else 4))
    # tower banner
    cv.poly_fill([(54, 96), (64, 96), (64, 116), (59, 111), (54, 116)], ramp("amber", 9))
    cv.poly_fill([(56, 100), (62, 100), (62, 111), (59, 107), (56, 111)], WHITE)
    # title over the sky
    cv.text_centered(160, 10, "BEACON RELIT", WHITE, 2, shadow=INK, shadow_off=(2, 2))
    cv.text_centered(160, 27, "THE LANTERN BURNS AGAIN", AMBER, 1, shadow=INK, shadow_off=(1, 1))
    # stats / result panel
    beveled_panel(cv, 64, 44, 255, 172, fill="slate", border="steel", fill_step=2, shadow=True)
    stats = [("SCORE", "012500"), ("KILLS", "18 / 18"), ("TREASURE", "100 %"), ("TIME", "04:32"),
             ("SECRETS", "2 / 2")]
    y = 52
    for label, value in stats:
        cv.text(82, y, label, ramp("steel", 9), 1)
        cv.text_right(238, y, value, CREAM, 1)
        cv.hline(82, 238, y + 9, ramp("deep", 3))
        y += 12
    cv.hline(74, 245, 112, ramp("steel", 3))
    menu_row(cv, 96, 122, "CONTINUE", True, bar=(80, 240))
    cv.text(122, 136, "TITLE", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    cv.text_centered(160, 154, "ORIGINAL ART & SOUND - CC0-1.0", ramp("steel", 8), 1)
    footer_text(cv, "ENTER CONFIRM", CREAM, y=184)
    return cv


MOCKUPS = {
    "title_320x200.png": mockup_title,
    "menu_controls_320x200.png": mockup_controls,
    "menu_volume_320x200.png": mockup_volume,
    "menu_credits_320x200.png": mockup_credits,
    "gameplay_320x200.png": mockup_gameplay,
    "pause_320x200.png": mockup_pause,
    "death_320x200.png": mockup_death,
    "win_320x200.png": mockup_win,
}
