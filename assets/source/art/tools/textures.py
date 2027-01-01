"""Original 64x64 Redoubt source textures (walls, doors, floors, ceilings).

All patterns are authored procedurally from scratch for Keel with the Redoubt
palette. No third-party textures, no Wolfenstein 3D / id Software marks.
"""

from __future__ import annotations

import math

from artlib import (
    Canvas, INK, WHITE, CREAM, AMBER, RED, GREEN, STEEL, ramp, hash2, BAYER4,
    clamp, KEY_RAMP,
)

T = 64


def _wrapped(cv, x, y, c):
    cv.px(x % T, y % T, c)


def _wrapped_rect(cv, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _wrapped(cv, x, y, c)


def _mottle(step, x, y, seed, amount=1):
    h = hash2(x, y, seed)
    if h < 40:
        return step - amount
    if h > 212:
        return step + amount
    return step


def _rivet(cv, x, y, light=11, mid=7, dark=1):
    cv.px(x, y, ramp("steel", light))
    cv.px(x + 1, y, ramp("steel", mid))
    cv.px(x, y + 1, ramp("steel", mid))
    cv.px(x + 1, y + 1, ramp("steel", dark))


def _bolt(cv, x, y, ramp_name="rust"):
    cv.px(x, y, ramp(ramp_name, 11))
    cv.px(x + 1, y, ramp(ramp_name, 7))
    cv.px(x, y + 1, ramp(ramp_name, 4))
    cv.px(x + 1, y + 1, ramp(ramp_name, 1))


def _crack(cv, x, y, length, ramp_name, step=2, seed=1, dx=0):
    cx, cy = x, y
    for i in range(length):
        cv.px(cx, cy, ramp(ramp_name, step))
        if hash2(i, cx + cy, seed) % 3 == 0:
            cv.px(cx + 1, cy, ramp(ramp_name, step + 4))
        r = hash2(i, seed, cx) % 3
        cx += (r - 1) + dx
        cy += 1


def _stone_frame(cv, ramp_name="stone", width=4):
    """Beveled masonry/steel frame around the 64x64 tile."""
    for y in range(T):
        for x in range(T):
            edge = min(x, y, T - 1 - x, T - 1 - y)
            if edge >= width:
                continue
            if edge == width - 1:
                step = 2
            elif edge == 0:
                step = 1
            elif (x == edge and y != T - 1 - edge) or (y == edge and x != T - 1 - edge):
                # top/left lit, bottom/right shaded
                if x < T // 2 and y < T // 2:
                    step = 8
                elif x >= T // 2 and y >= T // 2:
                    step = 2
                else:
                    step = 5
            else:
                step = 5 + (1 if hash2(x // 2, y // 2, 4) > 160 else 0)
            cv.px(x, y, ramp(ramp_name, step))


# ---------------------------------------------------------------------------
# Walls
# ---------------------------------------------------------------------------

def tex_beacon_brick():
    cv = Canvas(T, T)
    # mortar base
    for y in range(T):
        for x in range(T):
            h = hash2(x, y, 11)
            cv.px(x, y, ramp("stone", 1 if h < 70 else 2 if h < 200 else 3))
    courses = 4
    for r in range(courses):
        y0 = r * 16
        offset = 16 if r % 2 else 0
        for b in range(-1, 3):
            bx0 = offset + b * 32
            brick_seed = (r * 13 + (b + 2) * 7 + 5) & 0xFF
            base = 5 + hash2(b, r, 31) % 3
            for yy in range(y0 + 2, y0 + 16):
                for xx in range(bx0 + 2, bx0 + 32):
                    x = xx % T
                    step = _mottle(base, x, yy, brick_seed)
                    # large weather patches
                    if hash2(x // 4, yy // 4, brick_seed + 9) < 18:
                        step -= 1
                    if yy == y0 + 2 or xx == bx0 + 2:
                        step = base + 3
                    elif yy == y0 + 15 or xx == bx0 + 31:
                        step = base - 2
                    cv.px(x, yy, ramp("stone", clamp(step, 1, 14)))
            # chipped corner on some bricks
            if hash2(b, r, 77) < 70:
                corner_x = (bx0 + 3) if hash2(b, r, 78) % 2 else (bx0 + 29)
                corner_y = y0 + 15 if r % 2 else y0 + 3
                for c in range(2):
                    _wrapped(cv, corner_x + c, corner_y, ramp("stone", 1))
                    _wrapped(cv, corner_x, corner_y - (1 - c), ramp("stone", 2))
    # damp streaks down from mortar
    for sx, sy, lx in ((10, 18, 12), (37, 2, 13), (52, 34, 11), (20, 50, 9)):
        for y in range(sy, min(T - 1, sy + lx)):
            for x in range(sx, sx + 3):
                if hash2(x, y, 23) < 76:
                    _wrapped(cv, x, y, ramp("stone", 3))
    # carved chevron marks on two clean bricks
    for (cx, cy) in ((24, 8), (40, 42)):
        for i in range(5):
            cv.px(cx - i, cy + i - 2, ramp("stone", 2))
            cv.px(cx + i, cy + i - 2, ramp("stone", 2))
            cv.px(cx - i, cy + i - 1, ramp("stone", 10))
            cv.px(cx + i, cy + i - 1, ramp("stone", 10))
        cv.px(cx, cy + 2, ramp("stone", 2))
    # fine cracks
    _crack(cv, 46, 4, 9, "stone", 2, 3, dx=-1)
    _crack(cv, 12, 36, 8, "stone", 2, 8, dx=1)
    # lichen dots near lower seams
    for (x, y) in ((6, 47), (7, 48), (8, 47), (30, 33), (31, 34), (32, 33),
                   (56, 18), (57, 19), (58, 18), (22, 63), (23, 62)):
        cv.px(x, y, ramp("moss", 5 + (hash2(x, y, 5) % 3)))
    return cv


def tex_slate_block():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            h = hash2(x, y, 41)
            cv.px(x, y, ramp("slate", 1 if h < 120 else 2))
    for r in range(2):
        y0 = r * 32
        offset = 16 if r else 0
        for b in range(-1, 3):
            bx0 = offset + b * 32
            seed = (r * 41 + (b + 2) * 17 + 9) & 0xFF
            base = 3 + hash2(b, r, 53) % 3
            for yy in range(y0 + 2, y0 + 32):
                for xx in range(bx0 + 2, bx0 + 32):
                    x = xx % T
                    step = _mottle(base, x, yy, seed)
                    # slanted mineral band
                    band = (x + yy * 2 + seed) % 23
                    if band < 2:
                        step += 1
                    if yy == y0 + 2 or xx == bx0 + 2:
                        step = base + 2
                    elif yy == y0 + 31 or xx == bx0 + 31:
                        step = base - 2
                    cv.px(x, yy, ramp("slate", clamp(step, 1, 12)))
                    # wet streak down the face
                    if (x % 16) in (5, 6, 7) and hash2(x, yy, 61) < 70:
                        cv.px(x, yy, ramp("slate", max(1, base - 1)))
    # clear water streaks
    for sx, top, length in ((14, 4, 24), (49, 36, 22), (30, 6, 14)):
        for y in range(top, min(T, top + length)):
            for x in (sx, sx + 1):
                if hash2(x, y, 67) < 110:
                    _wrapped(cv, x, y, ramp("deep", 2))
    # iron tie plates at seams (wrapped)
    for (px, py) in ((32, 32), (0, 0), (32, 0), (0, 32)):
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if abs(dx) == 3 or abs(dy) == 3:
                    _wrapped(cv, px + dx, py + dy, ramp("rust", 2))
                else:
                    step = 6 if dx <= 0 and dy <= 0 else 3
                    _wrapped(cv, px + dx, py + dy, ramp("rust", step))
        _wrapped(cv, px - 2, py - 2, ramp("rust", 11))
        _wrapped(cv, px - 1, py - 2, ramp("rust", 7))
        _wrapped(cv, px - 2, py - 1, ramp("rust", 7))
        _wrapped(cv, px + 2, py + 2, ramp("rust", 1))
        _wrapped(cv, px - 1, py - 1, ramp("steel", 8))
    # carved wave chevron on one block
    for i in range(5):
        cv.px(26 + i, 17 + i, ramp("slate", 1))
        cv.px(26 - i, 17 + i, ramp("slate", 1))
        cv.px(26 + i, 18 + i, ramp("slate", 8))
        cv.px(26 - i, 18 + i, ramp("slate", 8))
    _crack(cv, 44, 6, 8, "slate", 1, 2, dx=1)
    _crack(cv, 16, 40, 9, "slate", 1, 6, dx=-1)
    return cv


def tex_rust_plate():
    cv = Canvas(T, T)
    for py in (0, 32):
        for px in (0, 32):
            pid = (px // 32) + (py // 32) * 2
            base = 5 + hash2(pid, 3, 71) % 2
            for yy in range(py + 1, py + 31):
                for xx in range(px + 1, px + 31):
                    step = _mottle(base, xx, yy, 80 + pid)
                    if hash2(xx // 4, yy // 4, 90 + pid) < 22:
                        step -= 1
                    if yy == py + 1 or xx == px + 1:
                        step = base + 3
                    elif yy == py + 2 or xx == px + 2:
                        step = base + 1
                    elif yy == py + 30 or xx == px + 30:
                        step = base - 3
                    elif yy == py + 29 or xx == px + 29:
                        step = base - 1
                    cv.px(xx, yy, ramp("rust", clamp(step, 1, 13)))
            # seam groove border
            for i in range(0, 32):
                cv.px(px + i, py, ramp("rust", 1))
                cv.px(px, py + i, ramp("rust", 1))
                cv.px(px + i, py + 31, ramp("rust", 2))
                cv.px(px + 31, py + i, ramp("rust", 2))
            # stamped centre recess
            cx, cy = px + 16, py + 16
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    if abs(dx) + abs(dy) <= 4:
                        c = ramp("rust", base - 2 if dx + dy <= 0 else base + 1)
                        cv.px(cx + dx, cy + dy, c)
            cv.px(cx - 1, cy - 1, ramp("rust", base - 3))
            cv.px(cx + 1, cy + 1, ramp("rust", base + 3))
            # rivets
            for (rx, ry) in ((px + 4, py + 4), (px + 26, py + 4),
                             (px + 4, py + 26), (px + 26, py + 26)):
                _rivet(cv, rx, ry, light=12, mid=7, dark=1)
                # rust weep below rivets
                for k in range(2, 7):
                    if hash2(rx, ry + k, 99) < 80:
                        cv.px(rx, ry + k, ramp("rust", max(1, base - 2)))
                        cv.px(rx + 1, ry + k, ramp("rust", max(1, base - 1)))
            # verdigris patina along lower edge
            for xx in range(px + 3, px + 29):
                if hash2(xx, py + 29, 104 + pid) > 205:
                    cv.px(xx, py + 29, ramp("verdigris", 4))
                    if hash2(xx, py + 28, 105 + pid) > 230:
                        cv.px(xx, py + 28, ramp("verdigris", 3))
    # scratches
    for (x0, y0, x1, y1) in ((8, 12, 18, 10), (42, 44, 52, 47), (36, 8, 42, 14)):
        cv.line(x0, y0, x1, y1, ramp("rust", 10))
        cv.line(x0, y0 + 1, x1, y1 + 1, ramp("rust", 2))
    return cv


def tex_steel_grate():
    cv = Canvas(T, T)
    # dark interior with faint pipes
    for y in range(T):
        for x in range(T):
            h = hash2(x, y, 131)
            step = 1 if h < 160 else 2
            cv.px(x, y, ramp("deep", step))
    for x0 in (12, 44):
        for y in range(6, 58):
            for i in range(4):
                cv.px(x0 + i, y, ramp("deep", 3 if i == 0 else 2 if i < 3 else 1))
    # steel outer frame
    for y in range(T):
        for x in range(T):
            e = min(x, y, T - 1 - x, T - 1 - y)
            if e >= 4:
                continue
            if e == 0:
                step = 1
            elif e == 3:
                step = 2
            elif x == e or y == e:
                step = 8
            else:
                step = 5 + (1 if hash2(x, y, 137) > 200 else 0)
            cv.px(x, y, ramp("steel", step))
    for (rx, ry) in ((2, 2), (60, 2), (2, 60), (60, 60), (31, 2), (2, 31), (60, 31), (31, 60)):
        _rivet(cv, rx, ry, light=12, mid=7, dark=1)
    # vertical bars every 8 px inside frame
    for bx in range(8, 60, 8):
        for y in range(4, 60):
            cv.px(bx, y, ramp("steel", 8))
            cv.px(bx + 1, y, ramp("steel", 6))
            cv.px(bx + 2, y, ramp("steel", 4))
            cv.px(bx + 3, y, ramp("steel", 2))
            if hash2(bx, y, 149) > 224:
                cv.px(bx + 1, y, ramp("rust", 5))
        # bar shadow on the opening to the right
        for y in range(4, 60):
            if (bx + 4) < 60:
                cv.px(bx + 4, y, ramp("deep", 0))
    # horizontal ties
    for ty in (20, 43):
        for x in range(4, 60):
            cv.px(x, ty, ramp("steel", 7))
            cv.px(x, ty + 1, ramp("steel", 3))
            cv.px(x, ty + 2, ramp("deep", 0))
    # verdigris drips from frame top
    for x in (11, 12, 28, 35, 51):
        for k in range(3 + hash2(x, 1, 151) % 5):
            cv.px(x, 4 + k, ramp("verdigris", 4 if k < 2 else 3))
    return cv


def tex_verdigris_tile():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            cv.px(x, y, ramp("char", 1 if hash2(x, y, 171) < 180 else 2))
    for ty in range(4):
        for tx in range(4):
            x0, y0 = tx * 16, ty * 16
            seed = tx * 5 + ty * 11 + 7
            base = 4 + hash2(tx, ty, 173) % 3
            for yy in range(y0 + 1, y0 + 16):
                for xx in range(x0 + 1, x0 + 16):
                    step = _mottle(base, xx, yy, seed)
                    if yy == y0 + 1 or xx == x0 + 1:
                        step = base + 2
                    elif yy == y0 + 15 or xx == x0 + 15:
                        step = base - 2
                    # grime toward the bottom of the tile
                    if yy >= y0 + 12 and hash2(xx, yy, 179) < 54:
                        step -= 1
                    cv.px(xx, yy, ramp("verdigris", clamp(step, 1, 13)))
            # glaze highlight diagonal
            for k in range(3):
                cv.px(x0 + 3 + k, y0 + 5 - k, ramp("verdigris", 12 if k == 1 else 10))
                cv.px(x0 + 4 + k, y0 + 6 - k, ramp("verdigris", 8))
            # a few chipped/cracked tiles
            if hash2(tx, ty, 181) < 22:
                cv.px(x0 + 15, y0 + 1, ramp("char", 1))
                cv.px(x0 + 14, y0 + 1, ramp("char", 2))
                cv.px(x0 + 15, y0 + 2, ramp("char", 2))
            if hash2(tx, ty, 183) < 35:
                _crack(cv, x0 + 4 + hash2(tx, ty, 184) % 6, y0 + 3, 8, "verdigris", 2, tx * 3 + ty)
    # rust bleed at grout crossings
    for (x, y) in ((16, 32), (33, 48), (48, 16), (0, 63)):
        cv.px(x % T, y % T, ramp("rust", 4))
        cv.px((x + 1) % T, y % T, ramp("rust", 3))
    return cv


def tex_moss_stone():
    cv = Canvas(T, T)
    # deep mortar
    for y in range(T):
        for x in range(T):
            cv.px(x, y, ramp("char", 1 if hash2(x, y, 201) < 170 else 2))
    row_patterns = [
        (0, [(0, 20), (20, 12), (32, 16), (48, 16)]),
        (8, [(0, 12), (12, 20), (32, 14), (46, 18)]),
        (0, [(0, 16), (16, 14), (30, 18), (48, 16)]),
        (8, [(0, 18), (18, 16), (34, 12), (46, 18)]),
    ]
    for r in range(4):
        y0 = r * 16
        offset, stones = row_patterns[r]
        for si, (sx, sw) in enumerate(stones):
            free = sw - 3
            seed = r * 19 + si * 7 + 5
            use_slate = hash2(si, r, 203) % 3 != 0
            rn = "slate" if use_slate else "stone"
            base = 3 + hash2(si, r, 205) % 2
            for yy in range(y0 + 1, y0 + 15):
                for k in range(free):
                    xx = (offset + sx + 2 + k) % T
                    # rounded corners remove one pixel at the four corners
                    if (yy in (y0 + 1, y0 + 14)) and (k == 0 or k == free - 1):
                        continue
                    step = _mottle(base, xx, yy, seed)
                    if yy == y0 + 1 or k == 0:
                        step = base + 2
                    elif yy == y0 + 14 or k == free - 1:
                        step = base - 1
                    cv.px(xx, yy, ramp(rn, clamp(step, 1, 12)))
    # moss: top-left drape plus seam creep
    for y in range(22):
        for x in range(26):
            d = (x / 26.0) ** 2 + (y / 22.0) ** 2
            if d < 0.55 + 0.35 * math.sin((x + y) * 0.5):
                dens = 1.0 - d
                if hash2(x, y, 211) / 255.0 < dens * 1.15:
                    step = 3 + (hash2(x, y, 213) % 4)
                    if (x + y) % 5 == 0:
                        step += 1
                    cv.px(x, y, ramp("moss", clamp(step, 1, 10)))
    for (x0, y0, rx, ry) in ((48, 44, 12, 13), (18, 56, 12, 6), (54, 10, 8, 8)):
        for y in range(max(0, y0 - ry), min(T, y0 + ry + 1)):
            for x in range(max(0, x0 - rx), min(T, x0 + rx + 1)):
                d = ((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2
                if d < 1.0 and hash2(x, y, 217) / 255.0 < (1.0 - d) * 1.2:
                    cv.px(x, y, ramp("moss", 2 + hash2(x, y, 219) % 5))
    # seam creep
    for y in range(T):
        for x in range(T):
            if (y % 16 == 0 or (x + y) % 17 == 0) and hash2(x, y, 221) > 190:
                cv.px(x, y, ramp("moss", 3 + hash2(x, y, 223) % 3))
    # lichen specks
    for (x, y) in ((40, 6), (41, 7), (9, 30), (10, 31), (58, 32), (30, 47), (31, 48)):
        cv.px(x, y, ramp("moss", 9))
        cv.px(x + 1, y, ramp("moss", 6))
    _crack(cv, 36, 19, 9, "slate", 1, 7, dx=1)
    _crack(cv, 8, 36, 8, "stone", 1, 9, dx=-1)
    return cv


def tex_signal_panel():
    cv = Canvas(T, T)
    # backplate
    for y in range(T):
        for x in range(T):
            step = 1 if (x % 3 == 0) else 2
            cv.px(x, y, ramp("char", step if hash2(x, y, 241) < 200 else step + 1))
    # steel frame
    _stone_frame(cv, "steel", 2)
    for (x, y) in ((1, 1), (61, 1), (1, 61), (61, 61), (31, 1), (1, 31), (61, 31), (31, 61)):
        _rivet(cv, x, y, light=12, mid=7, dark=1)
    # header strip with chevron tick line
    cv.rect(4, 4, 59, 11, ramp("deep", 1))
    cv.hline(4, 59, 4, ramp("steel", 5))
    cv.hline(4, 59, 11, ramp("steel", 2))
    for x in range(6, 58):
        phase = (x - 6) % 4
        y_off = (0, 1, 2, 1)[phase]
        cv.px(x, 6 + y_off, ramp("amber", 7 if phase == 2 else 5))
    # left gauge
    gcx, gcy, gr = 15, 25, 10
    for y in range(gcy - gr - 1, gcy + gr + 2):
        for x in range(gcx - gr - 1, gcx + gr + 2):
            d = math.hypot(x - gcx, y - gcy)
            if gr < d <= gr + 1:
                lit = (x - gcx) + (y - gcy) < -2
                cv.px(x, y, ramp("steel", 9 if lit else 3))
            elif d <= gr:
                cv.px(x, y, ramp("deep", 2 if d > 4 else 3))
    # gauge ticks and needle
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        tx = int(round(gcx + math.cos(a) * (gr - 2)))
        ty = int(round(gcy + math.sin(a) * (gr - 2)))
        cv.px(tx, ty, ramp("bone", 10))
    for ang in range(200, 261, 10):
        a = math.radians(ang)
        cv.px(int(round(gcx + math.cos(a) * (gr - 1))), int(round(gcy + math.sin(a) * (gr - 1))), ramp("crimson", 8))
    cv.line(gcx, gcy, gcx + 6, gcy - 5, ramp("amber", 11))
    cv.px(gcx, gcy, ramp("steel", 11))
    cv.px(gcx + 1, gcy, ramp("steel", 6))
    cv.px(gcx, gcy + 1, ramp("steel", 6))
    # gauge plate under
    cv.rect(6, 39, 26, 44, ramp("steel", 3))
    cv.hline(6, 26, 39, ramp("steel", 7))
    cv.hline(6, 26, 44, ramp("steel", 1))
    cv.rect(9, 41, 15, 42, ramp("amber", 8))
    cv.px(18, 41, ramp("signal", 8))
    cv.px(21, 41, ramp("crimson", 8))
    # indicator lamps
    for i, (lx, ly, rn) in enumerate(((40, 18, "amber"), (49, 18, "signal"), (57, 18, "crimson"))):
        cv.ellipse_fill(lx, ly, 3, 3, ramp("steel", 2))
        cv.ellipse_fill(lx, ly, 2, 2, ramp(rn, 8))
        cv.px(lx - 1, ly - 1, ramp(rn, 14))
        cv.px(lx, ly - 1, ramp(rn, 12))
        cv.px(lx + 1, ly + 1, ramp(rn, 4))
    # toggle switches
    for i in range(4):
        sx = 36 + i * 6
        cv.rect(sx, 25, sx + 3, 36, ramp("steel", 2))
        cv.hline(sx, sx + 3, 25, ramp("steel", 1))
        up = i in (0, 2)
        ky = 26 if up else 32
        cv.rect(sx + 1, ky, sx + 2, ky + 3, ramp("bone", 11))
        cv.px(sx + 2, ky + 3, ramp("bone", 6))
    # speaker / vent louvres lower right
    cv.rect(34, 41, 59, 56, ramp("deep", 1))
    cv.frame(34, 41, 59, 56, ramp("steel", 3))
    for y in range(43, 55, 3):
        cv.hline(36, 57, y, ramp("steel", 5))
        cv.hline(36, 57, y + 1, ramp("steel", 2))
        cv.hline(36, 57, y + 2, ramp("deep", 0))
    # conduit pipe bottom-left
    for y in range(49, 56):
        step = (2, 4, 8, 7, 4, 2, 1)[y - 49]
        cv.hline(4, 31, y, ramp("rust", step))
    for cx in (10, 25):
        cv.rect(cx, 48, cx + 1, 56, ramp("steel", 3))
        cv.vline(cx, 48, 56, ramp("steel", 8))
        cv.px(cx, 50, ramp("steel", 11))
        cv.px(cx + 1, 55, ramp("steel", 1))
    for x in (16, 17, 21):
        cv.px(x, 56, ramp("verdigris", 4))
    # status tick marks along bottom centre
    for i in range(6):
        cv.rect(38 + i * 4, 37, 39 + i * 4, 38, ramp("amber", 8 if i < 4 else 3))
    return cv


def tex_beacon_inset():
    cv = Canvas(T, T)
    # masonry surround
    for y in range(T):
        for x in range(T):
            e = min(x, y, T - 1 - x, T - 1 - y)
            if e < 2:
                step = 1
            elif e < 4:
                step = 9 if (x == e or y == e) else 4
            else:
                # cut stone blocks with mottle
                step = _mottle(6, x, y, 261)
                if (y % 16 == 0) or ((x + (16 if (y // 16) % 2 else 0)) % 32 == 0):
                    step = 2
                elif (y % 16 == 1) or ((x + (16 if (y // 16) % 2 else 0)) % 32 == 1):
                    step = 9
            cv.px(x, y, ramp("stone", clamp(step, 1, 12)))
    # corner bosses
    for (bx, by) in ((4, 4), (55, 4), (4, 55), (55, 55)):
        cv.rect(bx, by, bx + 4, by + 4, ramp("steel", 4))
        cv.hline(bx, bx + 4, by, ramp("steel", 9))
        cv.vline(bx, by, by + 4, ramp("steel", 9))
        cv.hline(bx, bx + 4, by + 4, ramp("steel", 1))
        cv.vline(bx + 4, by, by + 4, ramp("steel", 1))
        cv.px(bx + 2, by + 2, ramp("steel", 11))
    # dark recess
    for y in range(10, 54):
        for x in range(10, 54):
            d_edge = min(x - 10, y - 10, 53 - x, 53 - y)
            if d_edge == 0:
                cv.px(x, y, ramp("deep", 0))
            elif d_edge == 1:
                cv.px(x, y, ramp("slate", 2 if x + y < 64 else 4))
            else:
                cv.px(x, y, ramp("deep", 1 if hash2(x, y, 263) < 180 else 2))
    # inner bevel shadow
    for x in range(10, 54):
        cv.px(x, 10, ramp("deep", 0))
        cv.px(x, 53, ramp("slate", 5))
    for y in range(10, 54):
        cv.px(10, y, ramp("deep", 0))
        cv.px(53, y, ramp("slate", 5))
    # beacon lamp: radial amber glow
    cx, cy = 32, 31
    for y in range(14, 49):
        for x in range(15, 50):
            d = math.hypot(x - cx, y - cy)
            if d <= 14:
                if d <= 2.2:
                    c = WHITE
                elif d <= 4.5:
                    c = ramp("amber", 15)
                elif d <= 8:
                    c = ramp("amber", 13 if d < 6.5 else 12)
                elif d <= 10.5:
                    c = ramp("amber", 10 if d < 9.5 else 8)
                else:
                    c = ramp("amber", 6 if x + y < cx + cy else 4)
                # glass rings
                if 6.4 < d < 7.2 or 9.4 < d < 10.0:
                    c = ramp("amber", 11)
                # specular arc top-left
                if 7.5 < d < 9.2 and (x - cx) < 0 and (y - cy) < 0:
                    c = ramp("ice", 13) if (x + y) % 3 else WHITE
                cv.px(x, y, c)
    # steel bezel ring around lamp
    for ang in range(0, 360, 2):
        a = math.radians(ang)
        for rr in (14.6, 15.6):
            x = int(round(cx + math.cos(a) * rr))
            y = int(round(cy + math.sin(a) * rr))
            lit = (x - cx) + (y - cy) < -2
            cv.px(x, y, ramp("steel", 11 if lit else 4))
    # cage bars across lamp
    for bx in (25, 38):
        for y in range(17, 46):
            for dx in range(3):
                cv.px(bx + dx, y, ramp("steel", (8, 5, 2)[dx]))
        for y in (17, 18, 44, 45):
            cv.px(bx, y, ramp("steel", 11))
            cv.px(bx + 2, y, ramp("steel", 2))
    # glowing rays through the recess
    for i in range(8):
        ang = math.radians(i * 45 + 22)
        for r in range(16, 21):
            x = int(round(cx + math.cos(ang) * r))
            y = int(round(cy + math.sin(ang) * r))
            if hash2(x, y, 267) % 2 == 0:
                cv.px(x, y, ramp("amber", 5))
    # base plaque with chevron
    cv.rect(20, 55, 43, 60, ramp("steel", 3))
    cv.hline(20, 43, 55, ramp("steel", 7))
    cv.hline(20, 43, 60, ramp("steel", 1))
    for i in range(4):
        cv.px(31 - i, 58 - i, ramp("amber", 9))
        cv.px(32 + i, 58 - i, ramp("amber", 9))
        cv.px(31 - i, 59 - i, ramp("amber", 5))
        cv.px(32 + i, 59 - i, ramp("amber", 5))
    return cv


# ---------------------------------------------------------------------------
# Doors
# ---------------------------------------------------------------------------

def _door_jamb(cv, ramp_name="steel", bolts=True):
    # outer jamb: left/right 5 px, top 7 px; threshold bottom 4 px
    for y in range(T):
        for x in range(T):
            if x < 5 or x > 58 or y < 7:
                if x == 0 or y == 0 or x == 63:
                    step = 1
                elif x == 4 or y == 6:
                    step = 2
                elif x == 1 or y == 1:
                    step = 9
                elif x == 2 or y == 2:
                    step = 6
                else:
                    step = 4 + (1 if hash2(x // 2, y // 2, 301) > 180 else 0)
                cv.px(x, y, ramp(ramp_name, step))
            elif y >= 60:
                # threshold plate
                step = 3 + (1 if (x // 4 + y) % 2 else 0)
                cv.px(x, y, ramp("steel", 1 if y == 63 else step))
    if bolts:
        for (bx, by) in ((2, 10), (2, 22), (2, 34), (2, 46), (2, 58),
                         (61, 10), (61, 22), (61, 34), (61, 46), (61, 58),
                         (14, 3), (30, 3), (46, 3), (14, 61), (46, 61)):
            _rivet(cv, bx, by, light=12, mid=7, dark=1)
    # inner opening shadow bevel
    cv.vline(5, 7, 59, ramp("steel", 1))
    cv.hline(5, 58, 7, ramp("steel", 1))
    cv.vline(58, 7, 59, ramp("steel", 6))
    cv.hline(5, 58, 59, ramp("steel", 6))


def tex_door_iron():
    cv = Canvas(T, T)
    _door_jamb(cv, "steel")
    # door slab
    for y in range(8, 60):
        for x in range(6, 58):
            base = 3
            step = _mottle(base, x, y, 311)
            if hash2(x // 4, y // 4, 313) < 22:
                step -= 1
            cv.px(x, y, ramp("steel", clamp(step, 1, 10)))
    # two recessed panels
    for (px0, px1) in ((9, 28), (35, 54)):
        for (py0, py1) in ((13, 37), (43, 56)):
            for y in range(py0, py1 + 1):
                for x in range(px0, px1 + 1):
                    if y == py0 or x == px0:
                        cv.px(x, y, ramp("steel", 1))
                    elif y == py1 or x == px1:
                        cv.px(x, y, ramp("steel", 6))
                    elif y == py0 + 1 or x == px0 + 1:
                        cv.px(x, y, ramp("steel", 2))
            # panel inner plate
            cv.rect(px0 + 3, py0 + 3, px1 - 3, py1 - 3, ramp("steel", 4))
            cv.hline(px0 + 3, px1 - 3, py0 + 3, ramp("steel", 6))
            cv.hline(px0 + 3, px1 - 3, py1 - 3, ramp("steel", 2))
    # centre rib
    for y in range(8, 60):
        cv.px(30, y, ramp("steel", 8))
        cv.px(31, y, ramp("steel", 6))
        cv.px(32, y, ramp("steel", 4))
        cv.px(33, y, ramp("steel", 1))
    # horizontal rivet bands
    for by in (10, 40, 58):
        cv.hline(6, 57, by, ramp("steel", 5))
        cv.hline(6, 57, by + 1, ramp("steel", 1))
        for rx in range(9, 56, 8):
            cv.px(rx, by, ramp("steel", 11))
            cv.px(rx + 1, by + 1, ramp("steel", 2))
    # ring handle and lock plate
    cv.rect(38, 45, 44, 51, ramp("steel", 3))
    cv.frame(38, 45, 44, 51, ramp("steel", 7))
    cv.ellipse_outline(41, 48, 3, 3, ramp("steel", 11), thickness=1)
    cv.px(39, 46, ramp("steel", 13))
    cv.px(43, 50, ramp("steel", 2))
    cv.rect(24, 44, 29, 51, ramp("rust", 4))
    cv.frame(24, 44, 29, 51, ramp("rust", 8))
    cv.ellipse_fill(26, 47, 1, 1, INK)
    cv.rect(26, 47, 27, 50, INK)
    # amber status lamp above lintel centre
    cv.ellipse_fill(32, 12, 2, 2, ramp("steel", 2))
    cv.ellipse_fill(32, 12, 1, 1, ramp("amber", 11))
    cv.px(31, 11, ramp("amber", 15))
    # rust streaks & verdigris at bottom corners
    for x in (10, 11, 48, 49, 21, 42):
        for k in range(4 + hash2(x, 3, 317) % 5):
            cv.px(x, 50 + k, ramp("rust", 4))
    for (x, y) in ((7, 57), (8, 58), (55, 57), (56, 58), (7, 56), (56, 56)):
        cv.px(x, y, ramp("verdigris", 4))
    return cv


def _key_lock_shape(cv, kind):
    cx, cy = 32, 31
    rn = KEY_RAMP[kind]
    if kind == "amber":
        # diamond plate
        pts = [(cx, cy - 12), (cx + 12, cy), (cx, cy + 12), (cx - 12, cy)]
    elif kind == "verdigris":
        # round plate
        pts = [(cx + 12 * math.cos(math.radians(a)), cy + 12 * math.sin(math.radians(a)))
               for a in range(0, 360, 10)]
    elif kind == "cobalt":
        # hexagonal plate
        pts = [(cx + 12 * math.cos(math.radians(a)), cy + 12 * math.sin(math.radians(a)))
               for a in range(30, 390, 60)]
    elif kind == "ivory":
        # four-point star plate
        pts = []
        for i in range(8):
            a = math.radians(i * 45 - 90)
            r = 13 if i % 2 == 0 else 6
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    else:
        # chevron/shield plate
        pts = [(cx, cy - 13), (cx + 12, cy - 5), (cx + 10, cy + 8),
               (cx, cy + 13), (cx - 10, cy + 8), (cx - 12, cy - 5)]
    # dark rim
    cv.poly_fill([(px + (1 if px >= cx else -1), py + (1 if py >= cy else -1)) for px, py in pts], ramp("steel", 1))
    cv.shaded_poly(pts, rn, smin=4, smax=12, bias=0.08, dither=False)
    # steel rim highlight ring by tracing polygon edge
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cv.line(x0, y0, x1, y1, ramp("steel", 8 if (x0 + y0) < (cx + cy) else 3))
    # inner keyhole
    cv.ellipse_fill(cx, cy - 2, 3, 3, INK)
    cv.poly_fill([(cx - 1, cy), (cx + 1, cy), (cx + 2, cy + 7), (cx - 2, cy + 7)], INK)
    cv.px(cx - 1, cy - 4, WHITE)
    cv.px(cx - 2, cy - 2, ramp(rn, 13))
    # highlight
    for i in range(3):
        cv.px(cx - 7 + i, cy - 6 - i, ramp(rn, 14))
        cv.px(cx - 8 + i, cy - 5 - i, ramp(rn, 12))
    # small bottom latch
    cv.rect(24, 47, 39, 52, ramp("steel", 3))
    cv.hline(24, 39, 47, ramp("steel", 7))
    cv.hline(24, 39, 52, ramp("steel", 1))
    cv.rect(28, 49, 35, 50, ramp(rn, 9))


def tex_door_keyed(kind):
    cv = Canvas(T, T)
    rn = KEY_RAMP[kind]
    _door_jamb(cv, "steel")
    # slab in the key colour
    for y in range(8, 60):
        for x in range(6, 58):
            step = _mottle(5, x, y, 331 + len(kind))
            if hash2(x // 4, y // 4, 333) < 20:
                step -= 1
            if x == 6 or y == 8:
                step = 8
            if x == 57 or y == 59:
                step = 2
            cv.px(x, y, ramp(rn, clamp(step, 2, 10)))
    # raised edge frame and vertical ribs
    cv.frame(8, 10, 55, 57, ramp("steel", 4))
    cv.frame(9, 11, 54, 56, ramp(rn, 8))
    for rx in (15, 46):
        for y in range(12, 56):
            cv.px(rx, y, ramp(rn, 9))
            cv.px(rx + 1, y, ramp(rn, 3))
    # horizontal rivet bands
    for by in (13, 53):
        cv.hline(10, 53, by, ramp("steel", 4))
        cv.hline(10, 53, by + 1, ramp("steel", 1))
        for rx in range(12, 52, 7):
            cv.px(rx, by, ramp("steel", 11))
    # shape-coded lock plate
    _key_lock_shape(cv, kind)
    # glowing slits at corners
    for y in range(14, 52):
        if y % 5 < 3:
            cv.px(7, y, ramp(rn, 11))
            cv.px(56, y, ramp(rn, 8))
    # wear
    for (x, y) in ((10, 58), (11, 58), (52, 58), (53, 58), (10, 57), (53, 57)):
        cv.px(x, y, ramp("rust", 4))
    return cv


def tex_door_exit():
    cv = Canvas(T, T)
    _door_jamb(cv, "steel")
    # double steel leaves
    for y in range(8, 60):
        for x in range(6, 58):
            step = _mottle(4, x, y, 351)
            if hash2(x // 4, y // 4, 353) < 18:
                step -= 1
            if x == 6 or y == 8:
                step = 8
            elif x == 57 or y == 59:
                step = 2
            cv.px(x, y, ramp("steel", clamp(step, 1, 10)))
    # centre seam with light
    for y in range(10, 57):
        cv.px(31, y, ramp("steel", 1))
        cv.px(32, y, ramp("amber", 12 if 16 < y < 46 else 7))
        cv.px(33, y, ramp("steel", 2))
    # left/right panels
    for (x0, x1) in ((9, 27), (36, 54)):
        cv.rect(x0, 12, x1, 44, ramp("steel", 3))
        cv.frame(x0, 12, x1, 44, ramp("steel", 7))
        cv.frame(x0 + 1, 13, x1 - 1, 43, ramp("steel", 2))
        for y in range(16, 42, 5):
            cv.hline(x0 + 3, x1 - 3, y, ramp("steel", 6))
            cv.hline(x0 + 3, x1 - 3, y + 1, ramp("steel", 1))
    # hazard chevrons along the bottom
    for x in range(9, 26):
        for y in range(49, 57):
            diag = (x + y) % 8
            cv.px(x, y, ramp("amber", 9) if diag < 3 else ramp("char", 2))
            cv.px(63 - 1 - x - 1, y, ramp("amber", 9) if diag < 3 else ramp("char", 2))
    cv.hline(9, 54, 48, ramp("steel", 1))
    cv.hline(9, 54, 57, ramp("steel", 5))
    # beacon ring window at centre top
    cx, cy = 32, 28
    for y in range(cy - 11, cy + 12):
        for x in range(cx - 11, cx + 12):
            d = math.hypot(x - cx, y - cy)
            if d <= 8.5:
                if d <= 2.5:
                    c = WHITE
                elif d <= 5:
                    c = ramp("amber", 14)
                elif d <= 7:
                    c = ramp("amber", 11)
                else:
                    c = ramp("amber", 7)
                cv.px(x, y, c)
            elif 8.5 < d <= 10.5:
                lit = (x - cx) + (y - cy) < -2
                cv.px(x, y, ramp("steel", 11 if lit else 3))
    # cage bars on window
    for bx in (29, 34):
        for y in range(cy - 8, cy + 9):
            cv.px(bx, y, ramp("steel", 5))
            cv.px(bx + 1, y, ramp("steel", 2))
    # green ready lamp on lintel
    cv.ellipse_fill(32, 11, 2, 2, ramp("steel", 2))
    cv.ellipse_fill(32, 11, 1, 1, ramp("signal", 11))
    cv.px(31, 10, ramp("signal", 15))
    # light spill rays
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        for r in range(12, 16):
            x = int(round(cx + math.cos(a) * r))
            y = int(round(cy + math.sin(a) * r))
            if 7 < x < 57 and 8 < y < 58 and hash2(x, y, 357) % 2 == 0:
                cv.px(x, y, ramp("amber", 6))
    return cv


def tex_wall_beacon_brick():
    return tex_beacon_brick()


def tex_door_secret():
    cv = tex_beacon_brick()
    # subtle inset seam rectangle around the hidden panel
    for x in range(9, 55):
        cv.px(x, 9, ramp("stone", 2))
        cv.px(x, 10, ramp("stone", 10))
        cv.px(x, 54, ramp("stone", 2))
        cv.px(x, 53, ramp("stone", 9))
    for y in range(9, 55):
        cv.px(9, y, ramp("stone", 2))
        cv.px(10, y, ramp("stone", 10))
        cv.px(54, y, ramp("stone", 2))
        cv.px(53, y, ramp("stone", 9))
    # tiny hidden chevron sigil near lower-right
    for i in range(3):
        cv.px(48 - i, 49 - i, ramp("stone", 2))
        cv.px(49 + i, 49 - i, ramp("stone", 2))
        cv.px(48 - i, 50 - i, ramp("stone", 10))
        cv.px(49 + i, 50 - i, ramp("stone", 10))
    # dust/dither darkening inside the seam to hint at the panel
    for y in range(11, 53):
        for x in range(11, 53):
            if (x + y) % 7 == 0 and hash2(x, y, 371) < 60:
                cv.px(x, y, darken_px(cv.get(x, y), 1))
    return cv


def darken_px(idx, amount):
    if idx < 16:
        return idx
    from artlib import INDEX_RAMP
    name, step = INDEX_RAMP[idx]
    return ramp(name, max(1, step - amount))


# ---------------------------------------------------------------------------
# Floors
# ---------------------------------------------------------------------------

def tex_floor_slate():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            cv.px(x, y, ramp("char", 1 if hash2(x, y, 401) < 160 else 2))
    for r in range(2):
        y0 = r * 32
        offset = 16 if r else 0
        for b in range(-1, 3):
            bx0 = offset + b * 32
            seed = r * 37 + (b + 2) * 11 + 3
            base = 2 + hash2(b, r, 403) % 2
            for yy in range(y0 + 2, y0 + 32):
                for xx in range(bx0 + 2, bx0 + 32):
                    x = xx % T
                    step = _mottle(base, x, yy, seed)
                    if hash2(x // 6, yy // 5, seed + 5) < 20:
                        step -= 1
                    if yy == y0 + 2 or xx == bx0 + 2:
                        step = base + 2
                    elif yy == y0 + 31 or xx == bx0 + 31:
                        step = 1
                    # damp blue sheen
                    if hash2(x // 3, yy // 3, seed + 13) > 228:
                        step += 1
                    cv.px(x, yy, ramp("slate", clamp(step, 1, 9)))
    # wet puddle dithers and scratches
    for (px, py, rx, ry) in ((18, 14, 9, 4), (48, 44, 10, 5)):
        for y in range(py - ry, py + ry + 1):
            for x in range(px - rx, px + rx + 1):
                d = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2
                if d < 1 and hash2(x, y, 409) / 255.0 < (1 - d) * 0.9:
                    _wrapped(cv, x, y, ramp("deep", 3 if d < 0.5 else 2))
                    if d < 0.4 and (x + y) % 5 == 0:
                        _wrapped(cv, x, y, ramp("ice", 7))
    _crack(cv, 36, 6, 8, "slate", 1, 12, dx=1)
    _crack(cv, 10, 38, 7, "slate", 1, 15, dx=-1)
    return cv


def tex_floor_steel_plate():
    cv = Canvas(T, T)
    for py in (0, 32):
        for px in (0, 32):
            pid = (px // 32) + (py // 32) * 2
            base = 3 + hash2(pid, 1, 421) % 2
            for yy in range(py, py + 32):
                for xx in range(px, px + 32):
                    step = _mottle(base, xx, yy, 423 + pid)
                    if yy == py or xx == px:
                        step = 1
                    elif yy == py + 1 or xx == px + 1:
                        step = 6
                    elif yy == py + 31 or xx == px + 31:
                        step = 2
                    cv.px(xx, yy, ramp("steel", clamp(step, 1, 10)))
            # diamond tread studs (staggered 8 px grid)
            for gy in range(py + 6, py + 29, 8):
                for gx in range(px + 6 + (4 if ((gy - py) // 8) % 2 else 0), px + 29, 8):
                    for dy in range(-2, 3):
                        span = 2 - abs(dy)
                        for dx in range(-span, span + 1):
                            if dx == -span or dy == -2:
                                c = ramp("steel", 9)
                            elif dx == span or dy == 2:
                                c = ramp("steel", 2)
                            else:
                                c = ramp("steel", 6)
                            cv.px(gx + dx, gy + dy, c)
                    cv.px(gx + 2, gy + 3, ramp("deep", 1))
            # rivets at corners
            _rivet(cv, px + 3, py + 3, light=11, mid=6, dark=1)
            _rivet(cv, px + 27, py + 3, light=11, mid=6, dark=1)
            _rivet(cv, px + 3, py + 27, light=11, mid=6, dark=1)
            _rivet(cv, px + 27, py + 27, light=11, mid=6, dark=1)
            # rust/dirt
            for k in range(16):
                x = px + 3 + hash2(k, pid, 427) % 26
                y = py + 3 + hash2(k, pid, 429) % 26
                cv.px(x, y, ramp("rust", 3 if k % 2 else 4))
    return cv


def tex_floor_grate():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            cv.px(x, y, ramp("deep", 0 if hash2(x, y, 441) < 170 else 1))
    # faint pipes below
    for y in range(T):
        for x in range(T):
            if abs(((y + 12) % 64) - 32) < 2 and hash2(x // 2, y, 443) < 120:
                cv.px(x, y, ramp("deep", 2))
            if abs(((x + 20) % 64) - 32) < 2 and hash2(x, y // 2, 445) < 90:
                cv.px(x, y, ramp("deep", 2))
    # vertical bars (period 8, 3 px wide)
    for y in range(T):
        for x in range(T):
            m = x % 8
            if 2 <= m <= 4:
                step = (7, 4, 2)[m - 2]
                if hash2(x, y, 447) > 235:
                    step = 6 if step < 5 else 8
                cv.px(x, y, ramp("steel", step))
            elif m == 5:
                cv.px(x, y, ramp("deep", 0))
    # horizontal cross ties
    for ty in (7, 23, 39, 55):
        for x in range(T):
            cv.px(x, ty, ramp("steel", 6))
            cv.px(x, ty + 1, ramp("steel", 2))
            cv.px(x, ty + 2, ramp("deep", 0))
    # bolts on ties
    for ty in (7, 23, 39, 55):
        for x in range(2, T, 8):
            cv.px(x, ty, ramp("steel", 10))
            cv.px(x + 1, ty + 1, ramp("steel", 1))
    # verdigris drips
    for (x, y) in ((3, 12), (3, 13), (19, 30), (35, 48), (51, 10), (59, 44)):
        cv.px(x, y, ramp("verdigris", 3))
    return cv


def tex_floor_wet_stone():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            cv.px(x, y, ramp("char", 1 if hash2(x, y, 461) < 170 else 2))
    row_patterns = [
        (0, [(0, 20), (20, 12), (32, 16), (48, 16)]),
        (8, [(0, 12), (12, 20), (32, 14), (46, 18)]),
        (0, [(0, 16), (16, 14), (30, 18), (48, 16)]),
        (8, [(0, 18), (18, 16), (34, 12), (46, 18)]),
    ]
    for r in range(4):
        y0 = r * 16
        offset, stones = row_patterns[r]
        for si, (sx, sw) in enumerate(stones):
            free = sw - 3
            seed = r * 23 + si * 9 + 5
            base = 3 + hash2(si, r, 463) % 2
            for yy in range(y0 + 1, y0 + 15):
                for k in range(free):
                    xx = (offset + sx + 2 + k) % T
                    if (yy in (y0 + 1, y0 + 14)) and (k == 0 or k == free - 1):
                        continue
                    step = _mottle(base, xx, yy, seed)
                    if yy == y0 + 1 or k == 0:
                        step = base + 2
                    elif yy == y0 + 14 or k == free - 1:
                        step = 1
                    cv.px(xx, yy, ramp("slate", clamp(step, 1, 10)))
    # puddles with sky reflections
    for (px, py, rx, ry) in ((20, 18, 15, 8), (50, 48, 13, 9), (52, 12, 8, 5)):
        for y in range(py - ry, py + ry + 1):
            for x in range(px - rx, px + rx + 1):
                d = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2
                if d < 1.0:
                    if d < 0.78:
                        _wrapped(cv, x, y, ramp("deep", 2 if (x + y) % 4 else 3))
                        if 0.25 < d < 0.7 and hash2(x, y, 467) > 205:
                            _wrapped(cv, x, y, ramp("ice", 8))
                        if d < 0.3 and hash2(x, y, 469) > 235:
                            _wrapped(cv, x, y, ramp("ice", 12))
                    elif hash2(x, y, 471) < 170:
                        _wrapped(cv, x, y, ramp("slate", 1))
    return cv


# ---------------------------------------------------------------------------
# Ceilings
# ---------------------------------------------------------------------------

def tex_ceiling_timber():
    cv = Canvas(T, T)
    # four vertical planks
    for y in range(T):
        for x in range(T):
            plank = x // 16
            lx = x % 16
            seed = plank * 7 + 3
            base = 2 + hash2(plank, 1, 501) % 2
            step = base
            # grain
            g = hash2(lx, y // 2, seed)
            if g < 50:
                step -= 1
            elif g > 220:
                step += 1
            if lx == 0:
                step = 1
            elif lx == 1:
                step = base + 2
            elif lx == 15:
                step = 1
            cv.px(x, y, ramp("leather", clamp(step, 1, 9)))
    # knots
    for (kx, ky) in ((24, 12), (53, 46), (6, 52)):
        cv.ellipse_outline(kx, ky, 2, 3, ramp("leather", 1))
        cv.px(kx, ky, ramp("leather", 1))
    # iron nails near top and bottom of each plank
    for px in range(8, T, 16):
        for py in (5, 58):
            cv.px(px, py, ramp("steel", 9))
            cv.px(px + 1, py, ramp("steel", 4))
            cv.px(px, py + 1, ramp("steel", 2))
            cv.px(px, py + 2, ramp("rust", 4))
            cv.px(px, py + 3, ramp("rust", 3))
    # heavy cross beam
    for y in range(26, 36):
        for x in range(T):
            if y in (26, 27):
                step = 8 if y == 26 else 6
            elif y in (34, 35):
                step = 2 if y == 34 else 1
            else:
                step = _mottle(4, x, y, 511)
            cv.px(x, y, ramp("rust", clamp(step, 1, 11)))
    for x in range(T):
        cv.px(x, 36, ramp("deep", 0))
    for bx in range(6, T, 16):
        cv.rect(bx, 29, bx + 3, 32, ramp("steel", 4))
        cv.px(bx, 29, ramp("steel", 10))
        cv.px(bx + 1, 29, ramp("steel", 8))
        cv.px(bx + 3, 32, ramp("steel", 1))
    return cv


def tex_ceiling_vault():
    cv = Canvas(T, T)
    for py in (0, 32):
        for px in (0, 32):
            cx, cy = px + 16, py + 16
            for y in range(py, py + 32):
                for x in range(px, px + 32):
                    dx = x - cx
                    dy = y - cy
                    d = max(abs(dx), abs(dy))
                    if d >= 15:
                        # raised rib
                        lit = dx + dy <= 0
                        step = 8 if lit else 3
                        if d == 15:
                            step = 1 if dx + dy > 0 else 10
                        cv.px(x, y, ramp("stone", step))
                    elif d == 14:
                        cv.px(x, y, ramp("stone", 2 if dx + dy < 0 else 6))
                    elif d == 13:
                        cv.px(x, y, ramp("slate", 2))
                    else:
                        step = _mottle(2, x, y, 523)
                        if d <= 3:
                            step = 1
                        cv.px(x, y, ramp("slate", clamp(step, 1, 5)))
            # central stone boss
            cv.ellipse_fill(cx, cy, 6, 6, ramp("slate", 2))
            cv.ellipse_outline(cx, cy, 6, 6, ramp("stone", 8), thickness=1)
            cv.ellipse_fill(cx, cy, 3, 3, ramp("stone", 5))
            cv.ellipse_outline(cx, cy, 3, 3, ramp("stone", 1), thickness=1)
            cv.px(cx - 1, cy - 1, ramp("stone", 12))
            cv.px(cx + 1, cy + 1, ramp("stone", 2))
            # small rivets on rib corners
            for (rx, ry) in ((px + 2, py + 2), (px + 29, py + 2), (px + 2, py + 29), (px + 29, py + 29)):
                cv.px(rx, ry, ramp("steel", 8))
                cv.px(rx + 1, ry + 1, ramp("steel", 2))
            # cracks
            if px == 0 and py == 0:
                _crack(cv, 20, 2, 6, "stone", 2, 21, dx=1)
    return cv


def tex_ceiling_grate():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            mx = x % 16
            my = y % 16
            if mx < 5 or my < 5:
                # steel bar
                if mx < 5:
                    if my < 5:
                        lit = mx + my < 5
                        step = 8 if lit else 4
                        if mx == 0 or my == 0:
                            step = 1 if not lit else 9
                        elif mx == 4 or my == 4:
                            step = 2
                    else:
                        step = (8, 6, 4, 2, 1)[mx]
                else:
                    step = (8, 6, 4, 2, 1)[my]
                if hash2(x, y, 541) > 238:
                    step = 5
                cv.px(x, y, ramp("steel", clamp(step, 1, 10)))
            else:
                # dark opening with greenish depth
                h = hash2(x, y, 543)
                step = 1 if h < 150 else 2
                if (x + y * 2) % 16 < 2 and h > 170:
                    step = 3
                cv.px(x, y, ramp("verdigris", 1 if step == 1 else 2))
            # rivets at bar intersections
            if mx == 2 and my == 2:
                cv.px(x, y, ramp("steel", 12))
                cv.px(x + 1, y + 1, ramp("steel", 2))
    # drips
    for (x, y) in ((2, 12), (2, 13), (18, 30), (34, 12), (50, 46), (6, 44)):
        cv.px(x, y, ramp("verdigris", 4))
    return cv


def tex_ceiling_skylight():
    cv = Canvas(T, T)
    # steel mullion grid 4px, panes 28x28
    for y in range(T):
        for x in range(T):
            mx = x % 32
            my = y % 32
            if mx < 4 or my < 4:
                if mx < 4 and my < 4:
                    lit = mx + my < 4
                    step = 8 if lit else 4
                    if mx == 0 or my == 0:
                        step = 10 if lit else 1
                    elif mx == 3 or my == 3:
                        step = 2
                elif mx < 4:
                    step = (10, 7, 4, 2)[mx]
                else:
                    step = (10, 7, 4, 2)[my]
                cv.px(x, y, ramp("steel", step))
            else:
                # frosted glass pane
                cx = (mx - 4) / 27.0 - 0.5
                cy = (my - 4) / 27.0 - 0.5
                d = math.hypot(cx * 1.15, cy)
                v = clamp(1.0 - d * 1.2, 0.0, 1.0)
                s = 7 + v * 7
                # diagonal glints
                if (mx + my * 2) % 19 < 2 and v > 0.2:
                    s += 1.5
                if (mx - my) % 13 == 0 and v > 0.35:
                    s -= 1.5
                s += (BAYER4[y & 3][x & 3] / 16.0 - 0.5) * 1.6
                cv.px(x, y, ramp("ice", clamp(int(round(s)), 2, 15)))
    # leaded chevron in centre of each pane
    for py in (4, 36):
        for px in (4, 36):
            cx, cy = px + 13, py + 14
            for i in range(5):
                cv.px(cx - i, cy + i - 2, ramp("steel", 4))
                cv.px(cx + i, cy + i - 2, ramp("steel", 4))
                cv.px(cx - i, cy + i - 1, ramp("ice", 13))
                cv.px(cx + i, cy + i - 1, ramp("ice", 13))
    # rivets at grid intersections
    for gy in (1, 33):
        for gx in (1, 33):
            _rivet(cv, gx, gy, light=12, mid=7, dark=1)
    return cv


WALL_TEXTURES = {
    "wall_beacon_brick.png": tex_beacon_brick,
    "wall_slate_block.png": tex_slate_block,
    "wall_rust_plate.png": tex_rust_plate,
    "wall_steel_grate.png": tex_steel_grate,
    "wall_verdigris_tile.png": tex_verdigris_tile,
    "wall_moss_stone.png": tex_moss_stone,
    "wall_signal_panel.png": tex_signal_panel,
    "wall_beacon_inset.png": tex_beacon_inset,
}

DOOR_TEXTURES = {
    "door_iron.png": tex_door_iron,
    "door_key_amber.png": lambda: tex_door_keyed("amber"),
    "door_key_verdigris.png": lambda: tex_door_keyed("verdigris"),
    "door_key_crimson.png": lambda: tex_door_keyed("crimson"),
    "door_exit.png": tex_door_exit,
    "door_secret.png": tex_door_secret,
}

FLOOR_TEXTURES = {
    "floor_slate.png": tex_floor_slate,
    "floor_steel_plate.png": tex_floor_steel_plate,
    "floor_grate.png": tex_floor_grate,
    "floor_wet_stone.png": tex_floor_wet_stone,
}

CEILING_TEXTURES = {
    "ceiling_timber.png": tex_ceiling_timber,
    "ceiling_vault.png": tex_ceiling_vault,
    "ceiling_grate.png": tex_ceiling_grate,
    "ceiling_skylight.png": tex_ceiling_skylight,
}
