"""Phase 2 Redoubt expansion source textures (Undercroft + Beacon Spire sets).

Original, deterministic 64x64 indexed textures drawn from scratch for Keel
with the shared Redoubt 256-colour palette. New walls cover the Undercroft
forge/sluice/garrison/vault themes and the Beacon Spire themes; new doors add
the cobalt and ivory key doors plus the beacon lockdown shutter.

Pure Python standard library; same inputs give byte-identical output.
"""

from __future__ import annotations

import math

from artlib import Canvas, INK, WHITE, CREAM, AMBER, ramp, hash2, BAYER4, clamp
import textures as TX

T = 64


# ---------------------------------------------------------------------------
# Shared helpers (wrapped so patterns tile seamlessly)
# ---------------------------------------------------------------------------

def _brick_field(cv, ramp_name, base_step, mortar, bw, bh, seed, offset_rows=True,
                 vary=2):
    for y in range(T):
        row = y // bh
        for x in range(T):
            ox = (bw // 2) if (offset_rows and row % 2) else 0
            lx = (x + ox) % bw
            ly = y % bh
            if ly == 0 or lx == 0:
                cv.px(x, y, mortar)
                continue
            step = base_step + (hash2((x + ox) // bw, row, seed) % (vary * 2 + 1)) - vary
            if hash2(x, y, seed + 11) < 26:
                step -= 1
            elif hash2(x, y, seed + 13) > 238:
                step += 1
            cv.px(x, y, ramp(ramp_name, clamp(step, 1, 13)))


def _rivet_ring(cv, x, y, c_hi=None, c_lo=None):
    c_hi = ramp("steel", 12) if c_hi is None else c_hi
    c_lo = ramp("steel", 2) if c_lo is None else c_lo
    cv.px(x - 1, y, c_lo)
    cv.px(x, y - 1, c_lo)
    cv.px(x + 1, y + 1, c_lo)
    cv.px(x, y + 1, c_lo)
    cv.px(x, y, c_hi)
    cv.px(x - 1, y - 1, WHITE)


def _glow_dot(cv, x, y, ramp_name, step):
    cv.px(x, y, ramp(ramp_name, step))
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        cv.px(x + ox, y + oy, ramp(ramp_name, max(2, step - 3)))


def _drip(cv, x, y0, length, ramp_name, step, seed=0, wrap=True):
    for k in range(length):
        y = y0 + k
        if wrap:
            y %= T
        if 0 <= y < T:
            cv.px(x % T, y, ramp(ramp_name, step))
            if hash2(x, y, seed) < 70 and 0 <= (x + 1) % T < T:
                cv.px((x + 1) % T, y, ramp(ramp_name, max(1, step - 2)))


# ---------------------------------------------------------------------------
# Undercroft set (sluice, foundry, barracks, reliquary)
# ---------------------------------------------------------------------------

def tex_forge_brick():
    cv = Canvas(T, T)
    _brick_field(cv, "stone", 3, ramp("char", 1), 16, 8, 501, vary=1)
    # soot staining
    for y in range(T):
        for x in range(T):
            if hash2(x // 2, y // 2, 503) < 44:
                cv.px(x, y, ramp("char", clamp(2 + (hash2(x, y, 505) % 3), 1, 5)))
    # glowing mortar seams: embers behind cracked joints
    for y in range(0, T, 8):
        for x in range(T):
            if hash2(x, y, 507) < 70:
                cv.px(x, y, ramp("amber", 5 + (hash2(x, y, 509) % 5)))
                cv.px(x, (y - 1) % T, ramp("rust", 4))
    for row in range(0, T // 8):
        for x in range(8 if row % 2 else 0, T, 16):
            for k in range(4):
                yy = (row * 8 + 2 + k) % T
                cv.px(x, yy, ramp("amber", 7 + (hash2(x, k, 511) % 5)))
                cv.px((x + 1) % T, yy, ramp("rust", 5))
                cv.px((x - 1) % T, yy, ramp("char", 2))
    # a few hot spots
    for (x, y) in ((12, 30), (44, 14), (30, 52), (56, 38)):
        _glow_dot(cv, x, y, "amber", 11)
    return cv


def tex_undercroft_soot_brick():
    cv = Canvas(T, T)
    _brick_field(cv, "char", 3, ramp("char", 0), 16, 8, 521, vary=2)
    # cool slate highlights on select bricks
    for y in range(T):
        for x in range(T):
            if hash2(x // 4, y // 4, 523) < 30:
                cv.px(x, y, ramp("slate", 3 + (hash2(x, y, 525) % 3)))
    # soot drip streaks
    for x in range(3, T, 9):
        _drip(cv, x, hash2(x, 1, 527) % 20, 12 + hash2(x, 2, 529) % 16, "char", 1, seed=531)
    # iron tie plate across the centre
    cv.rect(20, 28, 43, 35, ramp("steel", 3))
    cv.hline(20, 43, 28, ramp("steel", 8))
    cv.hline(20, 43, 35, ramp("steel", 1))
    cv.vline(20, 28, 35, ramp("steel", 6))
    cv.vline(43, 28, 35, ramp("steel", 1))
    for rx in (23, 31, 40):
        _rivet_ring(cv, rx, 31)
    # rust bleed under the plate
    for x in range(22, 42, 5):
        _drip(cv, x, 36, 6 + hash2(x, 3, 533) % 6, "rust", 4, seed=535)
    return cv


def tex_sluice_tile():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            lx, ly = x % 16, y % 16
            if lx == 0 or ly == 0:
                cv.px(x, y, ramp("char", 2))
                continue
            if lx == 1 or ly == 1:
                cv.px(x, y, ramp("verdigris", 8))
                continue
            if lx == 15 or ly == 15:
                cv.px(x, y, ramp("verdigris", 2))
                continue
            tile = (x // 16) + (y // 16) * 4
            step = 5 + (hash2(tile, 0, 541) % 3) - 1
            if hash2(x, y, 543) < 24:
                step = 4
            elif hash2(x, y, 545) > 244:
                step = 8
            cv.px(x, y, ramp("verdigris", clamp(step, 2, 9)))
    # waterline staining and drips
    for x in range(T):
        if hash2(x, 0, 547) < 150:
            for y in range(46, 56):
                cv.px(x, y, ramp("deep", 3 if y < 50 else 2))
        if hash2(x, 6, 549) < 60:
            _drip(cv, x, 4, 10 + hash2(x, 7, 551) % 16, "deep", 3, seed=553)
    # algae growth in a few grout seams
    for (x, y) in ((16, 20), (31, 17), (48, 33), (15, 49), (32, 35), (47, 50)):
        cv.px(x, y, ramp("moss", 5))
        cv.px(x + 1, y, ramp("moss", 4))
        cv.px(x, y + 1, ramp("moss", 3))
    # small wet glints
    for (x, y) in ((6, 9), (37, 7), (21, 22), (53, 24), (10, 39), (42, 40)):
        cv.px(x, y, ramp("ice", 9))
    return cv


def tex_canal_grille():
    cv = Canvas(T, T)
    _brick_field(cv, "slate", 3, ramp("deep", 1), 16, 8, 561, vary=1)
    # arch opening
    cx, cy, rx, ry = 32, 40, 20, 24
    for y in range(6, 60):
        for x in range(T):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 if y <= cy else 0.0
            inside = (y > cy and 12 <= x <= 52) or (y <= cy and d <= 1.0)
            if not inside:
                continue
            # deep culvert darkness with faint water glow
            step = 1 + (hash2(x, y, 563) % 3)
            if y > 46:
                step = 2 + (hash2(x, y, 565) % 3)
            cv.px(x, y, ramp("deep", clamp(step, 0, 4)))
    # arch rim stone voussoirs
    for ang in range(180, 361, 15):
        a = math.radians(ang)
        bx = int(round(cx + math.cos(a) * rx))
        by = int(round(cy + math.sin(a) * ry))
        cv.rect(bx - 2, by - 2, bx + 2, by + 2, ramp("slate", 6))
        cv.px(bx - 1, by - 2, ramp("slate", 9))
        cv.px(bx + 2, by + 2, ramp("deep", 0))
    for y in range(cy, 60):
        cv.vline(11, y, y, ramp("slate", 6))
        cv.vline(52, y, y, ramp("slate", 6))
    # iron grille bars
    for gx in (18, 26, 34, 42, 50):
        cv.vline(gx, 10 if gx in (26, 34, 42) else 16, 58, ramp("steel", 3))
        cv.vline(gx + 1, 10 if gx in (26, 34, 42) else 16, 58, ramp("steel", 6))
        cv.vline(gx + 2, 10 if gx in (26, 34, 42) else 16, 58, ramp("steel", 1))
    for gy in (26, 38, 50):
        cv.hline(11, 52, gy, ramp("steel", 3))
        cv.hline(11, 52, gy + 1, ramp("steel", 5))
        cv.hline(11, 52, gy + 2, ramp("steel", 1))
    # water glint and sluice spill
    for x in range(13, 52, 3):
        cv.px(x, 56, ramp("ice", 7))
        cv.px(x + 1, 57, ramp("deep", 5))
    for (x, y) in ((14, 12), (50, 22), (12, 34)):
        cv.px(x, y, ramp("verdigris", 4))
    return cv


def tex_boiler_plate():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            step = 4 + (hash2(x // 4, y // 4, 571) % 2)
            if hash2(x, y, 573) < 26:
                step = 3
            if x in (0, 32) or y in (0, 32):
                step = 1
            elif x in (1, 33) or y in (1, 33):
                step = 8
            cv.px(x, y, ramp("steel", clamp(step, 1, 9)))
    # pressure seam rivets
    for y in (4, 16, 28, 36, 48, 60):
        for x in (4, 12, 20, 28, 36, 44, 52, 60):
            if (x in (0, 32)) or (y in (0, 32)):
                continue
            _rivet_ring(cv, x, y)
    # centre pressure gauge
    cx, cy = 32, 18
    cv.shaded_ellipse(cx, cy, 11.0, 11.0, "steel", smin=2, smax=11, dither=True)
    cv.ellipse_outline(cx, cy, 11.0, 11.0, ramp("steel", 1), thickness=1)
    cv.ellipse_fill(cx, cy, 8.2, 8.2, ramp("bone", 9))
    cv.ellipse_fill(cx, cy, 7.4, 7.4, ramp("bone", 10))
    cv.ellipse_outline(cx, cy, 8.2, 8.2, ramp("char", 2), thickness=1)
    for i in range(11):
        a = math.radians(150 + i * 24)
        r0 = 5.4 if i % 2 else 4.8
        r1 = 7.2
        col = ramp("crimson", 8) if i >= 9 else ramp("char", 3)
        cv.line(cx + math.cos(a) * r0, cy + math.sin(a) * r0,
                cx + math.cos(a) * r1, cy + math.sin(a) * r1, col)
    # needle pointing toward the hot (right) side
    cv.line(cx, cy, cx + 5, cy - 3, ramp("crimson", 9), width=1)
    cv.px(cx, cy, ramp("char", 1))
    cv.px(cx - 1, cy - 1, WHITE)
    # rust bleed and verdigris drips from seams
    for x in (7, 23, 41, 55):
        _drip(cv, x, 34, 8 + hash2(x, 4, 575) % 12, "rust", 4, seed=577)
    for x in (13, 47, 37):
        _drip(cv, x, 4, 6 + hash2(x, 5, 579) % 8, "verdigris", 5, seed=581)
    return cv


def tex_furnace_grate():
    cv = Canvas(T, T)
    # furnace interior glow
    for y in range(T):
        for x in range(T):
            dy = abs(y - 34) / 34.0
            base = 6.0 - dy * 4.0 + (hash2(x // 2, y // 2, 591) % 3) - 1
            if hash2(x, y, 593) < 40:
                base -= 2
            cv.px(x, y, ramp("amber", clamp(int(round(base)), 1, 9)))
    # darker top and bottom flue bands
    for y in range(T):
        if y < 5 or y > 58:
            for x in range(T):
                cv.px(x, y, ramp("char", 2 + (hash2(x, y, 595) % 2)))
    # cast-iron vertical bars
    for bx in range(4, T, 8):
        for y in range(4, 60):
            cv.px(bx, y, ramp("steel", 1))
            cv.px(bx + 1, y, ramp("steel", 4))
            cv.px(bx + 2, y, ramp("steel", 6))
            cv.px(bx + 3, y, ramp("steel", 2))
        # bar collars
        for y in (4, 40, 58):
            cv.rect(bx - 1, y, bx + 4, y + 1, ramp("steel", 5))
            cv.hline(bx - 1, bx + 4, y, ramp("steel", 9))
    # horizontal cross ties
    for y in (14, 44):
        cv.hline(0, T - 1, y, ramp("steel", 4))
        cv.hline(0, T - 1, y + 1, ramp("steel", 1))
        for rx in (8, 24, 40, 56):
            _rivet_ring(cv, rx, y)
    # embers and ash
    for (x, y) in ((10, 30), (27, 24), (45, 33), (58, 28), (34, 52), (19, 48)):
        _glow_dot(cv, x, y, "amber", 13)
    for x in range(0, T, 5):
        cv.px(x, 60, ramp("char", 6))
        cv.px((x + 2) % T, 61, ramp("char", 4))
    return cv


def tex_garrison_plaster():
    cv = Canvas(T, T)
    # plaster over stone base
    for y in range(T):
        for x in range(T):
            step = 10 + (hash2(x // 3, y // 3, 601) % 3) - 1
            if hash2(x, y, 603) < 30:
                step -= 1
            cv.px(x, y, ramp("bone", clamp(step, 5, 13)))
    # flaked patches exposing brick/stone underneath
    for (px, py, rw, rh) in ((8, 10, 12, 8), (42, 28, 14, 10), (20, 48, 16, 9)):
        for y in range(py, py + rh):
            for x in range(px, px + rw):
                d = hash2(x % T, y % T, 605)
                if d < 190:
                    edge = (x in (px, px + rw - 1)) or (y in (py, py + rh - 1))
                    col = ramp("slate", 2) if edge else ramp("slate", 4 + (d % 3))
                    cv.px(x, y, col)
    # hairline cracks
    for (x0, y0, length, seed) in ((14, 4, 12, 607), (50, 14, 14, 609), (28, 36, 10, 611)):
        TX._crack(cv, x0, y0, length, "char", step=3, seed=seed)
    # stencilled chevron unit mark (amber, worn)
    for i in range(5):
        cv.px(30 - i, 20 + i, ramp("amber", 7))
        cv.px(31 + i, 20 + i, ramp("amber", 7))
        cv.px(30 - i, 21 + i, ramp("amber", 4))
        cv.px(31 + i, 21 + i, ramp("amber", 4))
    for i in range(3):
        cv.px(30 - i, 26 + i, ramp("amber", 6))
        cv.px(31 + i, 26 + i, ramp("amber", 6))
    # timber lath strip near floor
    for x in range(T):
        cv.px(x, 58, ramp("leather", 2))
        cv.px(x, 59, ramp("leather", 5))
        cv.px(x, 60, ramp("leather", 3))
        if x % 6 == 0:
            cv.px(x, 59, ramp("steel", 8))
    # grime at edges / drip
    for x in range(3, T, 11):
        _drip(cv, x, 0, 6 + hash2(x, 8, 613) % 10, "slate", 4, seed=615)
    return cv


def tex_reliquary_brick():
    cv = Canvas(T, T)
    _brick_field(cv, "slate", 2, ramp("char", 1), 16, 8, 621, vary=2)
    # dark vault soot
    for y in range(T):
        for x in range(T):
            if hash2(x // 2, y // 2, 623) < 40:
                cv.px(x, y, ramp("char", 2))
    # central ivory seal niche with amber votive glow
    cv.shaded_ellipse(32, 30, 17.0, 17.0, "steel", smin=2, smax=9, dither=True)
    cv.ellipse_outline(32, 30, 17.0, 17.0, ramp("steel", 1), thickness=1)
    cv.ellipse_fill(32, 30, 13.6, 13.6, ramp("bone", 3))
    cv.ellipse_fill(32, 30, 12.4, 12.4, ramp("bone", 5))
    cv.ellipse_outline(32, 30, 13.6, 13.6, ramp("bone", 1), thickness=1)
    # ivory chevron tiers
    for k, (yy, w) in enumerate(((20, 7), (26, 5), (32, 3))):
        for i in range(w + 1):
            cv.px(32 - i, yy + i, ramp("bone", 14 - k * 2))
            cv.px(32 + i, yy + i, ramp("bone", 14 - k * 2))
            cv.px(32 - i, yy + i + 1, ramp("bone", 9 - k))
            cv.px(32 + i, yy + i + 1, ramp("bone", 9 - k))
    # amber votive glow at the top of the seal
    _glow_dot(cv, 32, 18, "amber", 12)
    cv.px(32, 17, WHITE)
    # gold trim hooks and corner studs
    for (x, y) in ((19, 18), (45, 18), (19, 42), (45, 42)):
        cv.px(x, y, ramp("amber", 9))
        cv.px(x + 1, y + 1, ramp("rust", 5))
    # small side niches
    for nx in (5, 53):
        cv.rect(nx, 26, nx + 5, 35, ramp("char", 1))
        cv.frame(nx, 26, nx + 5, 35, ramp("steel", 3))
        cv.px(nx + 2, 32, ramp("amber", 8))
        cv.px(nx + 3, 32, ramp("amber", 6))
    return cv


# ---------------------------------------------------------------------------
# Beacon Spire set (ramparts, beacon works, warden arena)
# ---------------------------------------------------------------------------

def tex_spire_marble():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            row = y // 16
            lx = (x + (16 if row % 2 else 0)) % 64
            lx_in = lx % 32
            ly = y % 16
            if lx_in == 0 or ly == 0:
                cv.px(x, y, ramp("slate", 3))
                continue
            if lx_in == 1 or ly == 1:
                cv.px(x, y, ramp("bone", 14))
                continue
            if lx_in == 31 or ly == 15:
                cv.px(x, y, ramp("bone", 5))
                continue
            step = 9 + (hash2(x // 5, y // 5, 631) % 3) - 1
            if hash2(x, y, 633) < 30:
                step -= 1
            cv.px(x, y, ramp("bone", clamp(step, 5, 13)))
    # grey marble veins
    for (x0, y0, length, seed) in ((6, 8, 16, 635), (38, 22, 20, 637), (18, 42, 18, 639), (48, 52, 12, 641)):
        TX._crack(cv, x0, y0, length, "slate", step=6, seed=seed, dx=1)
    # verdigris inlay chevron band across the middle
    for y in range(28, 36):
        cv.px(0, y, ramp("verdigris", 4))
    for x in range(T):
        cv.px(x, 28, ramp("verdigris", 5))
        cv.px(x, 35, ramp("verdigris", 3))
        if x % 16 < 8:
            cv.px(x, 31, ramp("verdigris", 8))
            cv.px(x, 32, ramp("verdigris", 6))
    for cx in (16, 48):
        for i in range(4):
            cv.px(cx - i, 33 + i, ramp("amber", 8))
            cv.px(cx + i, 33 + i, ramp("amber", 8))
    return cv


def tex_spire_brick():
    cv = Canvas(T, T)
    _brick_field(cv, "slate", 4, ramp("bone", 3), 16, 8, 651, vary=2)
    # storm-washed streaks
    for y in range(T):
        for x in range(T):
            if (x + y * 2) % 19 == 0 and hash2(x, y, 653) < 180:
                cv.px(x, y, ramp("ice", 5))
            if (x - y) % 23 == 0 and hash2(x, y, 655) < 120:
                cv.px(x, y, ramp("deep", 3))
    # pale lichen / salt bloom
    for (x, y) in ((8, 14), (26, 6), (44, 22), (12, 38), (52, 46), (34, 54), (58, 12)):
        for ox, oy in ((0, 0), (1, 0), (0, 1), (-1, 0), (1, 1)):
            if hash2(x + ox, y + oy, 657) < 150:
                cv.px((x + ox) % T, (y + oy) % T, ramp("bone", 9))
    # iron tie plates at seam crossings
    for (x, y) in ((0, 16), (32, 32), (16, 48)):
        cv.rect(x, y, x + 5, y + 3, ramp("steel", 3))
        cv.hline(x, x + 5, y, ramp("steel", 7))
        cv.hline(x, x + 5, y + 3, ramp("steel", 1))
        _rivet_ring(cv, x + 2, y + 1)
    # carved chevrons in pale stone
    for i in range(3):
        cv.px(48 - i, 4 + i, ramp("bone", 12))
        cv.px(49 + i, 4 + i, ramp("bone", 12))
    return cv


def tex_observatory_panel():
    cv = Canvas(T, T)
    for y in range(T):
        for x in range(T):
            step = 3 + (hash2(x // 4, y // 4, 661) % 2)
            if hash2(x, y, 663) < 24:
                step = 2
            if x in (0, 63) or y in (0, 63):
                step = 1
            elif x in (1, 62) or y in (1, 62):
                step = 8
            cv.px(x, y, ramp("steel", clamp(step, 1, 9)))
    # horizontal brass rail
    for x in range(T):
        cv.px(x, 40, ramp("rust", 9))
        cv.px(x, 41, ramp("amber", 6))
        cv.px(x, 42, ramp("rust", 3))
    # left brass dial with tick marks and needle
    cx, cy = 21, 22
    cv.shaded_ellipse(cx, cy, 14.0, 14.0, "steel", smin=2, smax=11, dither=True)
    cv.ellipse_outline(cx, cy, 14.0, 14.0, ramp("steel", 1), thickness=1)
    cv.ellipse_fill(cx, cy, 10.6, 10.6, ramp("deep", 1))
    cv.ellipse_fill(cx, cy, 9.6, 9.6, ramp("deep", 2))
    for i in range(12):
        a = math.radians(i * 30)
        r0 = 6.4 if i % 3 else 5.6
        col = ramp("amber", 12 if i % 3 == 0 else 8)
        cv.line(cx + math.cos(a) * r0, cy + math.sin(a) * r0,
                cx + math.cos(a) * 9.4, cy + math.sin(a) * 9.4, col)
    cv.line(cx, cy, cx + 5, cy - 5, ramp("amber", 14), width=1)
    cv.px(cx, cy, WHITE)
    # right star chart
    sx, sy = 46, 22
    cv.rect(sx - 12, sy - 12, sx + 12, sy + 12, ramp("deep", 1))
    cv.frame(sx - 12, sy - 12, sx + 12, sy + 12, ramp("rust", 7))
    cv.frame(sx - 11, sy - 11, sx + 11, sy + 11, ramp("rust", 3))
    for i in range(-8, 9, 4):
        cv.hline(sx - 10, sx + 10, sy + i, ramp("deep", 4))
        cv.vline(sx + i, sy - 10, sy + 10, ramp("deep", 4))
    # constellation: chevron stars
    for (dx, dy) in ((-5, 3), (-1, -2), (3, 2), (6, -5), (-6, -6), (1, 6)):
        cv.px(sx + dx, sy + dy, WHITE)
        cv.px(sx + dx - 1, sy + dy, ramp("ice", 10))
        cv.px(sx + dx, sy + dy - 1, ramp("ice", 10))
    cv.line(sx - 5, sy + 3, sx - 1, sy - 2, ramp("cyan" if False else "ice", 6))
    # indicator lamps along the rail
    for i, (lx, rn, st) in enumerate(((8, "signal", 12), (14, "amber", 11), (20, "crimson", 8))):
        cv.ellipse_fill(lx, 50, 2, 2, ramp("steel", 2))
        cv.ellipse_fill(lx, 50, 1, 1, ramp(rn, st))
    # toggle switches bottom right
    for tx in (42, 50, 58):
        cv.rect(tx - 1, 48, tx + 1, 56, ramp("steel", 2))
        cv.vline(tx, 49, 54, ramp("steel", 10))
        cv.px(tx, 49, ramp("amber", 11))
    # rivets
    for (rx, ry) in ((4, 4), (60, 4), (4, 60), (60, 60)):
        _rivet_ring(cv, rx, ry)
    return cv


def tex_spire_window_slit():
    cv = Canvas(T, T)
    # stone block surround
    for y in range(T):
        for x in range(T):
            row = y // 16
            ox = 16 if row % 2 else 0
            lx = (x + ox) % 32
            ly = y % 16
            if lx == 0 or ly == 0:
                cv.px(x, y, ramp("slate", 2))
            else:
                step = 6 + (hash2((x + ox) // 32, row, 671) % 2)
                if hash2(x, y, 673) < 26:
                    step -= 1
                cv.px(x, y, ramp("slate", clamp(step, 2, 10)))
    # vertical arrow-slit embrasure (x 24-39)
    for y in range(5, 59):
        for x in range(24, 40):
            t = (y - 5) / 53.0
            if x in (24, 39) or y in (5, 58):
                cv.px(x, y, ramp("deep", 0))
                continue
            if t < 0.55:
                # stormy sky glow outside
                v = 6.0 - t * 4.0 + (hash2(x // 2, y // 2, 675) % 3) - 1
                col = ramp("deep", clamp(int(round(v)), 1, 8))
                if hash2(x, y, 677) < 30:
                    col = ramp("violet", 5)
                elif hash2(x, y, 679) > 244:
                    col = ramp("ice", 9)
                cv.px(x, y, col)
            else:
                # rain-slick interior shaft
                v = 2 + (hash2(x, y, 681) % 2)
                if (x + y) % 9 == 0:
                    v = 4
                cv.px(x, y, ramp("slate", v))
    # iron mullion bars across the slit
    for my in (20, 34, 48):
        cv.hline(24, 39, my, ramp("steel", 2))
        cv.hline(24, 39, my + 1, ramp("steel", 6))
        cv.hline(24, 39, my + 2, ramp("steel", 1))
    cv.vline(31, 5, 58, ramp("steel", 2))
    cv.vline(32, 5, 58, ramp("steel", 7))
    cv.vline(33, 5, 58, ramp("steel", 1))
    # carved sill with chevron
    cv.rect(20, 58, 43, 63, ramp("steel", 4))
    cv.hline(20, 43, 58, ramp("steel", 9))
    cv.hline(20, 43, 63, ramp("steel", 1))
    for i in range(4):
        cv.px(31 - i, 60 + (i // 2), ramp("amber", 9))
        cv.px(32 + i, 60 + (i // 2), ramp("amber", 9))
    # rain streaks on stone
    for x in (8, 16, 48, 54):
        _drip(cv, x, 2, 8 + hash2(x, 9, 683) % 12, "deep", 3, seed=685)
    return cv


def tex_warden_relief():
    cv = Canvas(T, T)
    _brick_field(cv, "slate", 2, ramp("deep", 1), 16, 8, 691, vary=1)
    # carved stone frame
    cv.rect(8, 6, 55, 59, ramp("char", 2))
    cv.frame(8, 6, 55, 59, ramp("slate", 6))
    cv.frame(9, 7, 54, 58, ramp("deep", 1))
    cv.frame(10, 8, 53, 57, ramp("slate", 4))
    # Warden mask (pale bone stone)
    cv.shaded_ellipse(32, 27, 15.0, 16.0, "bone", smin=3, smax=11, dither=True)
    cv.ellipse_outline(32, 27, 15.0, 16.0, ramp("stone", 2), thickness=1)
    # crown spikes
    for i, dx in enumerate((-12, -6, 0, 6, 12)):
        h = 10 if i % 2 == 0 else 7
        cv.poly_fill([(32 + dx - 3, 13), (32 + dx, 13 - h), (32 + dx + 3, 13)],
                     ramp("steel", 5 if i % 2 == 0 else 3))
        cv.line(32 + dx, 13 - h, 32 + dx + 2, 13, ramp("steel", 9))
        cv.px(32 + dx, 14 - h, ramp("amber", 9))
    # visor recess
    cv.rect(19, 22, 45, 30, ramp("char", 1))
    cv.hline(19, 45, 22, ramp("deep", 0))
    cv.hline(19, 45, 30, ramp("steel", 5))
    # glowing visor slit
    for x in range(22, 43):
        if hash2(x, 0, 693) < 210:
            cv.px(x, 25, ramp("crimson", 9 + (x % 3)))
            cv.px(x, 26, ramp("crimson", 12))
        if 27 <= x <= 37:
            cv.px(x, 25, ramp("amber", 13))
            cv.px(x, 26, WHITE)
    # nose ridge and mouth grille
    cv.vline(32, 30, 40, ramp("stone", 9))
    cv.vline(33, 30, 40, ramp("stone", 3))
    for gx in range(25, 41, 3):
        cv.vline(gx, 42, 47, ramp("char", 2))
        cv.vline(gx + 1, 42, 47, ramp("stone", 9))
    cv.hline(24, 40, 41, ramp("char", 1))
    cv.hline(24, 40, 48, ramp("stone", 3))
    # chevron brow marks
    for side in (-1, 1):
        for i in range(4):
            cv.px(32 + side * (8 + i), 18 - (i // 2), ramp("amber", 9))
            cv.px(32 + side * (8 + i), 19 - (i // 2), ramp("rust", 6))
    # carved chevron beneath the mask
    for i in range(5):
        cv.px(32 - i, 51 + i, ramp("amber", 7))
        cv.px(32 + i, 51 + i, ramp("amber", 7))
    # cracks and set seam
    TX._crack(cv, 46, 10, 12, "deep", step=2, seed=695)
    TX._crack(cv, 14, 44, 10, "deep", step=2, seed=697)
    return cv


def tex_reactor_pipework():
    cv = Canvas(T, T)
    # dark steel backing
    for y in range(T):
        for x in range(T):
            step = 2 + (hash2(x // 4, y // 4, 701) % 2)
            if hash2(x, y, 703) < 30:
                step = 1
            cv.px(x, y, ramp("steel", clamp(step, 1, 6)))
    # copper pipes (wrapped vertically/horizontally)
    for px in (8, 22, 40, 54):
        r = 4 if px in (8, 54) else 3
        for y in range(T):
            for dx in range(-r, r + 1):
                x = (px + dx) % T
                if abs(dx) == r:
                    col = ramp("rust", 2)
                elif dx <= -r + 2:
                    col = ramp("rust", 11 - abs(dx))
                elif dx >= r - 1:
                    col = ramp("rust", 3)
                else:
                    col = ramp("rust", 7 + (hash2(x, y // 3, 705) % 2))
                cv.px(x, y, col)
        # pressure bands
        for by in (10, 38, 62):
            for dx in range(-r - 1, r + 2):
                x = (px + dx) % T
                cv.px(x, by % T, ramp("steel", 8))
                cv.px(x, (by + 1) % T, ramp("steel", 3))
                cv.px(x, (by + 2) % T, ramp("steel", 1))
    # valve wheel between pipes
    cx, cy = 31, 24
    cv.shaded_ellipse(cx, cy, 9.0, 9.0, "crimson", smin=2, smax=9, dither=True)
    cv.ellipse_outline(cx, cy, 9.0, 9.0, ramp("char", 1), thickness=1)
    cv.ellipse_fill(cx, cy, 5.2, 5.2, ramp("steel", 3))
    cv.ellipse_outline(cx, cy, 5.2, 5.2, ramp("steel", 8), thickness=1)
    for ang in (0, 60, 120):
        a = math.radians(ang)
        cv.line(cx - math.cos(a) * 8, cy - math.sin(a) * 8,
                cx + math.cos(a) * 8, cy + math.sin(a) * 8, ramp("char", 1))
        cv.line(cx - math.cos(a) * 8, cy - math.sin(a) * 8 + 1,
                cx + math.cos(a) * 8, cy + math.sin(a) * 8 + 1, ramp("crimson", 11))
    cv.px(cx, cy, WHITE)
    # verdigris patina on pipe joints
    for (x, y) in ((11, 18), (25, 28), (37, 44), (51, 58), (57, 20), (5, 48)):
        cv.px(x, y, ramp("verdigris", 6))
        cv.px(x + 1, y + 1, ramp("verdigris", 4))
        cv.px(x - 1, y, ramp("verdigris", 3))
    # hazard chevrons at bottom
    for x in range(T):
        if (x // 4) % 2 == 0:
            cv.px(x, 60, ramp("amber", 7))
            cv.px(x, 61, ramp("amber", 5))
    return cv


def tex_catwalk_backwall():
    cv = Canvas(T, T)
    # open storm sky above the parapet
    for y in range(0, 42):
        t = y / 41.0
        for x in range(T):
            if t < 0.35:
                col = ramp("deep", clamp(int(1 + t * 8) + (hash2(x // 3, y // 3, 711) % 2), 1, 5))
            elif t < 0.72:
                col = ramp("slate", clamp(int(2 + (t - 0.35) * 8), 1, 6))
            else:
                col = ramp("steel", clamp(int(2 + (t - 0.72) * 14), 1, 6))
            if hash2(x, y, 713) < 26:
                col = ramp("deep", 2)
            if (x + y) % 17 == 0 and hash2(x, y, 715) < 170:
                col = ramp("ice", 5)
            cv.px(x, y, col)
    # storm cloud wisps
    for (cx, cy, rx, ry) in ((14, 12, 12, 4), (46, 20, 14, 4), (30, 6, 10, 3)):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and hash2(x, y, 717) < 150:
                    cv.px(x % T, y, ramp("slate", 3))
    # stone parapet wall
    for y in range(42, T):
        ry = (y - 42) // 8
        for x in range(T):
            ox = 12 if ry % 2 else 0
            lx = (x + ox) % 24
            ly = (y - 42) % 8
            if lx == 0 or ly == 0:
                cv.px(x, y, ramp("deep", 1))
            else:
                step = 4 + (hash2((x + ox) // 24, ry, 719) % 2)
                if hash2(x, y, 721) < 28:
                    step -= 1
                cv.px(x, y, ramp("slate", clamp(step, 2, 8)))
    # coping stones on top of the parapet
    for x in range(T):
        cv.px(x, 42, ramp("bone", 9))
        cv.px(x, 43, ramp("slate", 7))
        cv.px(x, 44, ramp("slate", 2))
    # iron rail posts and top rail
    for px in (8, 32, 56):
        for y in range(6, 42):
            cv.px(px, y, ramp("steel", 2))
            cv.px(px + 1, y, ramp("steel", 7))
            cv.px(px + 2, y, ramp("steel", 2))
        cv.rect(px - 1, 40, px + 3, 42, ramp("steel", 4))
        cv.hline(px - 1, px + 3, 40, ramp("steel", 9))
        _glow_dot(cv, px + 1, 42, "amber", 8)
    for x in range(T):
        cv.px(x, 9, ramp("steel", 1))
        cv.px(x, 10, ramp("steel", 9))
        cv.px(x, 11, ramp("steel", 5))
        cv.px(x, 12, ramp("steel", 1))
    # diagonal brace every 24 px
    for bx in (8, 32, 56):
        for k in range(20):
            cv.px((bx + k) % T, 20 + k, ramp("steel", 3))
            cv.px((bx + k) % T, 21 + k, ramp("steel", 6))
    return cv


def tex_reactor_coil():
    cv = Canvas(T, T)
    # dark containment frame
    for y in range(T):
        for x in range(T):
            step = 2 + (hash2(x // 4, y // 4, 731) % 2)
            cv.px(x, y, ramp("steel", clamp(step, 1, 5)))
    for x in range(T):
        cv.px(x, 0, ramp("steel", 1))
        cv.px(x, 1, ramp("steel", 8))
        cv.px(x, 62, ramp("steel", 2))
        cv.px(x, 63, ramp("steel", 1))
    # side containment columns
    for cx in (6, 57):
        for y in range(2, 62):
            cv.px(cx, y, ramp("steel", 6))
            cv.px(cx + 1, y, ramp("steel", 2))
    for y in (14, 32, 50):
        for x in range(T):
            cv.px(x, y, ramp("steel", 1))
            cv.px(x, y + 1, ramp("steel", 7))
            cv.px(x, y + 2, ramp("steel", 3))
    # glowing core rod in the centre
    for y in range(4, 60):
        for x in range(27, 38):
            dx = abs(x - 32.5)
            if dx > 4.5:
                continue
            if dx < 1.4:
                col = WHITE if hash2(x, y, 733) < 180 else ramp("amber", 15)
            elif dx < 2.6:
                col = ramp("amber", 14)
            elif dx < 3.6:
                col = ramp("amber", 10)
            else:
                col = ramp("rust", 6)
            cv.px(x, y, col)
    # copper coil windings across the rod
    for y in range(6, 60, 6):
        for x in range(22, 43):
            if x in (22, 42):
                cv.px(x, y, ramp("rust", 4))
                cv.px(x, y + 1, ramp("rust", 2))
            else:
                cv.px(x, y, ramp("rust", 10))
                cv.px(x, y + 1, ramp("rust", 7))
                cv.px(x, y + 2, ramp("rust", 2))
        for x in (24, 40):
            cv.px(x, y, ramp("verdigris", 4))
    # amber halo dither around the core
    for y in range(4, 60):
        for x in range(T):
            d = abs(x - 32.5)
            if 5 <= d <= 12 and hash2(x, y, 735) < int((13 - d) * 9):
                cv.px(x, y, ramp("amber", 4 if d > 8 else 6))
    # warning lamps on the frame columns
    for ly in (10, 54):
        _glow_dot(cv, 7, ly, "signal", 11)
        _glow_dot(cv, 57, ly, "signal", 11)
    # hazard ticks at base
    for x in range(12, 53, 4):
        cv.px(x, 60, ramp("amber", 7))
        cv.px(x + 1, 61, ramp("amber", 5))
    return cv


# ---------------------------------------------------------------------------
# Door: beacon lockdown shutter
# ---------------------------------------------------------------------------

def tex_door_beacon_shutter():
    cv = Canvas(T, T)
    TX._door_jamb(cv, "steel")
    # horizontal steel shutter slats
    for y in range(8, 60):
        for x in range(6, 58):
            slat = (y - 8) // 4
            ly = (y - 8) % 4
            step = 4
            if ly == 0:
                step = 8
            elif ly == 1:
                step = 6
            elif ly == 3:
                step = 2
            if hash2(x // 3, slat, 741) < 40:
                step = max(1, step - 1)
            cv.px(x, y, ramp("steel", clamp(step, 1, 9)))
    # central vertical joining seam
    for y in range(8, 60):
        cv.px(31, y, ramp("steel", 1))
        cv.px(32, y, ramp("steel", 7))
        cv.px(33, y, ramp("steel", 2))
    # hazard chevron warning band
    for y in range(34, 44):
        for x in range(8, 56):
            if y in (34, 43):
                cv.px(x, y, ramp("char", 2))
                continue
            if (x + y) % 10 < 5:
                cv.px(x, y, ramp("amber", 9))
                cv.px(x, y, ramp("amber", 7 if y % 2 else 9))
            else:
                cv.px(x, y, ramp("char", 2))
    # beacon ring window at the top centre
    cx, cy = 32, 21
    for y in range(cy - 10, cy + 11):
        for x in range(cx - 10, cx + 11):
            d = math.hypot(x - cx, y - cy)
            if d <= 7.4:
                if d <= 2.2:
                    col = WHITE
                elif d <= 4.4:
                    col = ramp("amber", 14)
                elif d <= 6.2:
                    col = ramp("amber", 11)
                else:
                    col = ramp("amber", 7)
                cv.px(x, y, col)
            elif d <= 9.4:
                lit = (x - cx) + (y - cy) < -2
                cv.px(x, y, ramp("steel", 11 if lit else 3))
    # shutter lock bars across the window and hazard band
    for bx in (24, 40):
        for y in range(12, 50):
            if 12 < y < 30 or not (34 <= y <= 43):
                cv.px(bx, y, ramp("steel", 5))
                cv.px(bx + 1, y, ramp("steel", 2))
    # red lockdown lamp and amber ready lamp on lintel
    cv.ellipse_fill(20, 12, 2, 2, ramp("steel", 2))
    cv.ellipse_fill(20, 12, 1, 1, ramp("crimson", 12))
    cv.ellipse_fill(44, 12, 2, 2, ramp("steel", 2))
    cv.ellipse_fill(44, 12, 1, 1, ramp("amber", 12))
    # bottom threshold rollers
    for rx in (10, 24, 40, 54):
        cv.rect(rx, 55, rx + 3, 58, ramp("steel", 3))
        cv.hline(rx, rx + 3, 55, ramp("steel", 9))
        cv.px(rx + 1, 57, ramp("steel", 10))
    # grime and wear
    for x in range(9, 55, 8):
        _drip(cv, x, 10, 4 + hash2(x, 11, 743) % 6, "rust", 4, seed=745)
    return cv


# ---------------------------------------------------------------------------
# Registries consumed by generate_art.py
# ---------------------------------------------------------------------------

EXP_WALL_TEXTURES = {
    "wall_forge_brick.png": tex_forge_brick,
    "wall_undercroft_soot_brick.png": tex_undercroft_soot_brick,
    "wall_sluice_tile.png": tex_sluice_tile,
    "wall_canal_grille.png": tex_canal_grille,
    "wall_boiler_plate.png": tex_boiler_plate,
    "wall_furnace_grate.png": tex_furnace_grate,
    "wall_garrison_plaster.png": tex_garrison_plaster,
    "wall_reliquary_brick.png": tex_reliquary_brick,
    "wall_spire_marble.png": tex_spire_marble,
    "wall_spire_brick.png": tex_spire_brick,
    "wall_observatory_panel.png": tex_observatory_panel,
    "wall_spire_window_slit.png": tex_spire_window_slit,
    "wall_warden_relief.png": tex_warden_relief,
    "wall_reactor_pipework.png": tex_reactor_pipework,
    "wall_catwalk_backwall.png": tex_catwalk_backwall,
    "wall_reactor_coil.png": tex_reactor_coil,
}

EXP_DOOR_TEXTURES = {
    "door_key_cobalt.png": lambda: TX.tex_door_keyed("cobalt"),
    "door_key_ivory.png": lambda: TX.tex_door_keyed("ivory"),
    "door_beacon_shutter.png": tex_door_beacon_shutter,
}

EXP_WALL_DESC = {
    "wall_forge_brick": "Undercroft forge firebrick: soot-stained running bond with ember-glow cracks in the mortar.",
    "wall_undercroft_soot_brick": "Blackened Undercroft soot brick with slate flecks, iron tie plate and rust bleed.",
    "wall_sluice_tile": "Sluice Gallery damp verdigris canal tile: glazed 16 px tiles, waterline stain, algae and drips.",
    "wall_canal_grille": "Undercroft culvert arch in slate brick with barred iron grille and wet spill glints.",
    "wall_boiler_plate": "Foundry boiler bulkhead: riveted steel plates with pressure seam, gauge dial and patina drips.",
    "wall_furnace_grate": "Cast-iron furnace grate over a glowing amber ember bed with riveted bars and ash.",
    "wall_garrison_plaster": "Garrison block cracked bone plaster over slate, flaked patches, timber lath and chevron mark.",
    "wall_reliquary_brick": "Reliquary vault brick with ivory chevron seal niche, amber votive glow and side lamps.",
    "wall_spire_marble": "Beacon Spire pale bone marble blocks with slate veins and verdigris inlay chevrons.",
    "wall_spire_brick": "Beacon Spire storm-washed slate brick with ice rain streaks, salt bloom and iron ties.",
    "wall_observatory_panel": "Spire observatory instrument panel: brass dial, star-chart window, indicator lamps and toggles.",
    "wall_spire_window_slit": "Stone arrow-slit embrasure with storm-sky glow, iron mullion bars and carved chevron sill.",
    "wall_warden_relief": "Warden's Crown carved stone mask relief: crown spikes, crimson/amber visor slit and chevron.",
    "wall_reactor_pipework": "Beacon Works reactor pipework: copper pipes, crimson valve wheel, pressure bands and patina.",
    "wall_catwalk_backwall": "Spire Ramparts open catwalk backwall: storm sky above a slate parapet with iron rail and braces.",
    "wall_reactor_coil": "Beacon Works reactor coil: copper windings around a white-hot amber core rod with halo and signal lamps.",
}

EXP_DOOR_DESC = {
    "door_key_cobalt": "Cobalt-keyed door with hexagonal hex lock plate and cobalt-blue slits (shape code: hex).",
    "door_key_ivory": "Ivory-keyed door with four-point star lock plate and ivory slits (shape code: star).",
    "door_beacon_shutter": "Beacon lockdown shutter: steel slats, beacon ring window, hazard chevron band, lock bars and red/amber lamps.",
}
