"""Phase 2 Redoubt expansion sprites: weapons, enemies, items, mechanisms, FX.

Original, deterministic pixel-art frames drawn from scratch for Keel with the
shared Redoubt 256-colour palette. Frame sizes follow the W1C conventions:
weapons 64x64; enemies 48x48/48x56/48x64/64x64; items and mechanisms 32x32
(tall mechanisms 32x48, gates 48x48); FX 16x16 (explosion 32x32); HUD key
icons 16x16. Index 0 is the transparent key for every sprite.

Pure Python standard library; same inputs give byte-identical output.
"""

from __future__ import annotations

import math

from artlib import Canvas, WHITE, INK, CREAM, AMBER, ramp, hash2, BAYER4, clamp
import sprites as S

LIGHT = (-0.55, -0.75, 0.45)


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------

def _sparks(cv, pts, rn="crimson", seed=0):
    for i, (x, y) in enumerate(pts):
        cv.px(x, y, ramp(rn, 11))
        cv.px(x - 1, y, ramp(rn, 7))
        cv.px(x, y - 1, WHITE if i % 2 == 0 else ramp(rn, 14))
        cv.px(x + 1, y + 1, ramp(rn, 5))


def _bolt_ring(cv, cx, cy, r, rn, step=10):
    for ang in range(0, 360, 24):
        a = math.radians(ang)
        x = int(round(cx + math.cos(a) * r))
        y = int(round(cy + math.sin(a) * r))
        cv.px(x, y, ramp(rn, step))
        cv.px(x - 1, y, ramp(rn, max(2, step - 4)))


def _round_corners(cv):
    w, h = cv.w - 1, cv.h - 1
    for (x, y) in ((0, 0), (1, 0), (0, 1), (w, 0), (w - 1, 0), (w, 1),
                   (0, h), (1, h), (0, h - 1), (w, h), (w - 1, h), (w, h - 1)):
        cv.px(x, y, 0)


# ===========================================================================
# First-person weapons (64x64, 4 frames each)
# ===========================================================================

def _weapon_arclance_body(oy):
    b = Canvas(64, 64)
    S._hands(b, left=True)
    S._hands(b, left=False)
    # receiver housing (narrow precision rail)
    pts = [(25, 42 + oy), (39, 42 + oy), (44, 52 + oy), (40, 62 + oy),
           (24, 62 + oy), (20, 52 + oy)]
    b.shaded_poly(pts, "steel", smin=3, smax=11, dither=True, bias=0.0)
    b.line(25, 42 + oy, 20, 52 + oy, ramp("steel", 1))
    b.line(39, 42 + oy, 44, 52 + oy, ramp("steel", 2))
    b.rect(26, 47 + oy, 38, 58 + oy, ramp("steel", 3))
    b.frame(26, 47 + oy, 38, 58 + oy, ramp("steel", 7))
    # verdigris grip canister on the left
    b.shaded_ellipse(21, 53 + oy, 3.2, 5.2, "verdigris", smin=2, smax=8, dither=True)
    b.ellipse_outline(21, 53 + oy, 3.2, 5.2, ramp("steel", 1), thickness=1)
    b.px(20, 50 + oy, ramp("verdigris", 12))
    # cell vial on the right (cyan/ice glow)
    b.rect(41, 47 + oy, 46, 57 + oy, ramp("deep", 1))
    b.frame(41, 47 + oy, 46, 57 + oy, ramp("steel", 4))
    for i in range(3):
        yy = 55 + oy - i * 3
        b.rect(42, yy, 45, yy + 1, ramp("ice", 11 if i < 2 else 5))
    b.px(42, 48 + oy, WHITE)
    # long slender rail barrel
    b.shaded_capsule(32, 44 + oy, 32, 16 + oy, 3.2, 1.8, "steel", smin=2, smax=12,
                     dither=True, bias=0.02)
    b.vline(30, 22 + oy, 41 + oy, ramp("steel", 12))
    b.vline(31, 24 + oy, 41 + oy, ramp("ice", 8))
    b.vline(34, 22 + oy, 41 + oy, ramp("steel", 2))
    # copper coil rings along the rail
    for ry in (38, 32, 26, 21):
        w = 4 if ry > 28 else 3
        b.rect(32 - w, ry + oy, 32 + w, ry + 1 + oy, ramp("rust", 5))
        b.hline(32 - w, 32 + w, ry + oy, ramp("rust", 11))
        b.hline(32 - w, 32 + w, ry + 1 + oy, ramp("rust", 2))
        b.px(32 - w + 1, ry + oy, ramp("amber", 10))
    # charge window
    b.rect(30, 35 + oy, 34, 40 + oy, ramp("deep", 2))
    b.frame(30, 35 + oy, 34, 40 + oy, ramp("steel", 5))
    b.px(31, 37 + oy, ramp("ice", 13))
    b.px(32, 38 + oy, WHITE)
    # twin arc prongs at muzzle
    for side in (-1, 1):
        b.shaded_capsule(32 + side * 5, 20 + oy, 32 + side * 7, 10 + oy, 1.6, 1.0,
                         "steel", smin=3, smax=12, dither=False)
        b.px(32 + side * 7, 9 + oy, ramp("ice", 13))
        b.px(32 + side * 6, 11 + oy, ramp("ice", 8))
    # sight chevron
    for i in range(3):
        b.px(32 - i, 14 + oy + i, ramp("steel", 10))
        b.px(32 + i, 14 + oy + i, ramp("steel", 10))
    S._fingers(b, 22, 27, 55 + oy)
    S._fingers(b, 37, 42, 55 + oy)
    return b


def _arclance_flash(out, oy, frame):
    mx, my = 32, 12 + oy
    if frame == "fire_00":
        S._star_burst(out, mx, my, 15, 5.5, "ice", points=8, step_outer=9, step_mid=13,
                      core=WHITE, jitter=2, seed=201)
        out.poly_fill([(mx - 2, my + 2), (mx, 0), (mx + 2, my + 2)], ramp("ice", 14))
        out.ellipse_fill(mx, my - 2, 3.0, 3.0, WHITE)
        for (sx, sy) in ((18, 8), (46, 8), (10, 20), (54, 20), (22, 2), (42, 2)):
            out.px(sx, sy, ramp("ice", 11))
            out.px(sx + 1, sy + 1, ramp("deep", 5))
        # ionised air streak along the rail
        for y in range(18 + oy, 46 + oy):
            if y % 2 == 0:
                out.px(31, y, ramp("ice", 7))
                out.px(33, y, ramp("ice", 5))
    elif frame == "fire_01":
        S._star_burst(out, mx, my, 9, 3.5, "ice", points=6, step_outer=7, step_mid=10,
                      core=ramp("ice", 15), jitter=1, seed=207)
        _bolt_ring(out, mx, my, 9, "ice", 9)
        for (sx, sy) in ((16, 14), (48, 12), (22, 4), (42, 4), (8, 28), (56, 30)):
            out.px(sx, sy, ramp("ice", 8))
        S._smoke_puff(out, 14, 26, 5, 4, seed=211, density=0.35)
        S._smoke_puff(out, 50, 24, 5, 4, seed=213, density=0.35)
    elif frame == "recover_00":
        S._smoke_puff(out, 28, 10, 4, 3, seed=217, density=0.4)
        S._smoke_puff(out, 37, 8, 4, 3, seed=219, density=0.35)
        out.px(24, 14, ramp("ice", 8))
        out.px(41, 12, ramp("ice", 7))
        out.px(32, 20 + oy, ramp("ice", 9))


def _weapon_flenser_body(oy):
    b = Canvas(64, 64)
    S._hands(b, left=True)
    S._hands(b, left=False)
    # wide stock / receiver
    pts = [(14, 48 + oy), (50, 48 + oy), (54, 60 + oy), (48, 64 + oy),
           (16, 64 + oy), (10, 60 + oy)]
    b.shaded_poly(pts, "leather", smin=1, smax=7, dither=True, bias=-0.03)
    b.line(14, 48 + oy, 10, 60 + oy, ramp("leather", 1))
    b.line(50, 48 + oy, 54, 60 + oy, ramp("leather", 1))
    # steel breech block
    b.rect(20, 46 + oy, 44, 57 + oy, ramp("steel", 4))
    b.frame(20, 46 + oy, 44, 57 + oy, ramp("steel", 8))
    b.hline(21, 43, 47 + oy, ramp("steel", 1))
    for rx in (23, 41):
        b.px(rx, 54 + oy, ramp("steel", 11))
        b.px(rx + 1, 55 + oy, ramp("steel", 1))
    # central crimson shell drum
    b.shaded_ellipse(32, 52 + oy, 6.4, 5.2, "rust", smin=3, smax=10, dither=False)
    b.ellipse_outline(32, 52 + oy, 6.4, 5.2, ramp("steel", 1), thickness=1)
    b.rect(28, 50 + oy, 36, 52 + oy, ramp("crimson", 8))
    b.px(29, 50 + oy, WHITE)
    # five fanned emitter prongs
    tips = [(11, 20), (20, 14), (32, 11), (44, 14), (53, 20)]
    bases = [(16, 48), (22, 48), (32, 48), (42, 48), (48, 48)]
    for i, ((bx_, by_), (tx_, ty_)) in enumerate(zip(bases, tips)):
        r0 = 3.6 if i in (1, 2, 3) else 3.0
        r1 = 2.2 if i in (1, 2, 3) else 1.8
        b.shaded_capsule(bx_, by_ + oy, tx_, ty_ + oy, r0, r1, "steel", smin=2, smax=11,
                         dither=True, bias=0.0)
        b.line(bx_ - 1, by_ + oy, tx_ - 1, ty_ + oy, ramp("steel", 12))
        b.line(bx_ + 1, by_ + oy, tx_ + 1, ty_ + oy, ramp("steel", 2))
        # rust collar near the tip
        cx_ = int(round((bx_ + tx_ * 2) / 3.0))
        cy_ = int(round((by_ + ty_ * 2) / 3.0)) + oy
        b.rect(cx_ - 2, cy_ - 1, cx_ + 2, cy_ + 1, ramp("rust", 5))
        b.hline(cx_ - 2, cx_ + 2, cy_ - 1, ramp("rust", 10))
        b.px(tx_, ty_ + oy, ramp("rust", 12))
        b.px(tx_, ty_ - 1 + oy, ramp("deep", 0))
        if i in (1, 2, 3):
            b.px(tx_, ty_ + 2 + oy, ramp("amber", 10))
    # top sight ribs
    b.rect(30, 42 + oy, 34, 47 + oy, ramp("steel", 3))
    b.vline(31, 43 + oy, 46 + oy, ramp("steel", 9))
    b.px(32, 41 + oy, ramp("amber", 12))
    # loose shells in loops
    for sx in (12, 15):
        b.shaded_capsule(sx, 52 + oy, sx, 59 + oy, 2.2, 2.0, "crimson", smin=4, smax=9, dither=False)
        b.rect(sx - 2, 59 + oy, sx + 2, 60 + oy, ramp("amber", 8))
    S._fingers(b, 14, 20, 56 + oy)
    S._fingers(b, 44, 50, 56 + oy)
    return b


def _flenser_flash(out, oy, frame):
    tips = [(11, 20), (20, 14), (32, 11), (44, 14), (53, 20)]
    if frame == "fire_00":
        for i, (tx, ty) in enumerate(tips):
            S._star_burst(out, tx, ty + oy, 7.0, 2.6, "amber", points=6, step_outer=8,
                          step_mid=12, jitter=1, seed=231 + i)
        # broad cone of shot
        out.poly_fill([(8, 24 + oy), (32, -2 + oy), (56, 24 + oy), (32, 28 + oy)], ramp("amber", 9))
        out.poly_fill([(16, 22 + oy), (32, 2 + oy), (48, 22 + oy), (32, 24 + oy)], ramp("amber", 13))
        out.poly_fill([(26, 20 + oy), (32, 8 + oy), (38, 20 + oy), (32, 22 + oy)], WHITE)
        for (sx, sy) in ((4, 12), (60, 12), (8, 32), (56, 32), (26, 2), (38, 2)):
            out.px(sx, sy, ramp("amber", 10))
        S._smoke_puff(out, 10, 28, 6, 4, seed=237, density=0.45)
        S._smoke_puff(out, 54, 28, 6, 4, seed=239, density=0.45)
    elif frame == "fire_01":
        for i, (tx, ty) in enumerate(tips):
            if i % 2 == 0:
                S._star_burst(out, tx, ty + oy, 4.4, 1.6, "amber", points=6, step_outer=6,
                              step_mid=9, core=ramp("amber", 15), jitter=0, seed=241 + i)
        S._smoke_puff(out, 12, 16, 8, 5, seed=251, density=0.5)
        S._smoke_puff(out, 52, 16, 8, 5, seed=253, density=0.5)
        S._smoke_puff(out, 32, 4, 9, 4, seed=257, density=0.42)
        for (sx, sy) in ((18, 6), (44, 4), (8, 34), (56, 36), (24, 12), (42, 11)):
            out.px(sx, sy, ramp("amber", 8))
        for ex in (48, 54):
            out.rect(ex, 40, ex + 4, 42, ramp("crimson", 6))
            out.hline(ex, ex + 4, 42, ramp("amber", 9))
            out.px(ex, 40, ramp("crimson", 11))
    elif frame == "recover_00":
        S._smoke_puff(out, 22, 12, 7, 4, seed=263, density=0.5)
        S._smoke_puff(out, 42, 11, 7, 4, seed=269, density=0.5)
        S._smoke_puff(out, 32, 7, 5, 3, seed=271, density=0.4)
        for ex in (47, 53):
            out.rect(ex, 46, ex + 4, 48, ramp("crimson", 5))
            out.hline(ex, ex + 4, 48, ramp("amber", 8))


def _weapon_hailcaster_body(oy):
    b = Canvas(64, 64)
    S._hands(b, left=True)
    S._hands(b, left=False)
    # heavy receiver / base
    pts = [(18, 44 + oy), (46, 44 + oy), (52, 56 + oy), (46, 64 + oy),
           (18, 64 + oy), (12, 56 + oy)]
    b.shaded_poly(pts, "steel", smin=2, smax=10, dither=True, bias=-0.02)
    b.line(18, 44 + oy, 12, 56 + oy, ramp("steel", 1))
    b.line(46, 44 + oy, 52, 56 + oy, ramp("steel", 2))
    b.rect(22, 48 + oy, 42, 59 + oy, ramp("steel", 3))
    b.frame(22, 48 + oy, 42, 59 + oy, ramp("steel", 7))
    # leather cheek pad
    b.rect(24, 50 + oy, 40, 53 + oy, ramp("leather", 4))
    b.hline(24, 40, 50 + oy, ramp("leather", 8))
    # mortar tube (wide short barrel)
    b.shaded_capsule(32, 44 + oy, 32, 18 + oy, 9.5, 8.0, "steel", smin=2, smax=11,
                     dither=True, bias=0.02)
    b.vline(24, 22 + oy, 42 + oy, ramp("steel", 12))
    b.vline(25, 24 + oy, 42 + oy, ramp("steel", 9))
    b.vline(40, 22 + oy, 42 + oy, ramp("steel", 2))
    b.vline(39, 24 + oy, 42 + oy, ramp("steel", 4))
    # rust bands and warning chevrons
    for by_ in (36, 28):
        b.rect(23, by_ + oy, 41, by_ + 3 + oy, ramp("rust", 5))
        b.hline(23, 41, by_ + oy, ramp("rust", 11))
        b.hline(23, 41, by_ + 3 + oy, ramp("rust", 2))
        for cx_ in (26, 32, 38):
            b.px(cx_, by_ + 1 + oy, ramp("amber", 11))
    # muzzle collar and bore
    b.rect(21, 15 + oy, 43, 21 + oy, ramp("steel", 5))
    b.hline(21, 43, 15 + oy, ramp("steel", 12))
    b.hline(21, 43, 21 + oy, ramp("steel", 1))
    b.ellipse_fill(32, 18 + oy, 7.4, 3.4, ramp("steel", 1))
    b.ellipse_fill(32, 18 + oy, 5.6, 2.3, ramp("deep", 0))
    # loaded charge shell peeking from the muzzle
    b.ellipse_fill(32, 17 + oy, 3.0, 2.4, ramp("rust", 6))
    b.ellipse_fill(31, 16 + oy, 1.4, 1.1, ramp("amber", 14))
    b.px(30, 15 + oy, WHITE)
    # side charge rack (two spare shells)
    for i, sx in enumerate((47, 52)):
        b.shaded_ellipse(sx, 46 + oy + i * 4, 3.0, 3.4, "rust", smin=3, smax=10, dither=False)
        b.ellipse_outline(sx, 46 + oy + i * 4, 3.0, 3.4, ramp("steel", 1), thickness=1)
        b.px(sx - 1, 44 + oy + i * 4, ramp("amber", 10))
    # pressure gauge on the left
    b.shaded_ellipse(15, 49 + oy, 4.6, 4.6, "steel", smin=2, smax=9, dither=False)
    b.ellipse_fill(15, 49 + oy, 3.2, 3.2, ramp("bone", 9))
    b.line(15, 49 + oy, 17, 47 + oy, ramp("crimson", 9))
    b.px(15, 49 + oy, ramp("char", 1))
    # sight ladder
    b.rect(30, 9 + oy, 34, 14 + oy, ramp("steel", 4))
    b.hline(29, 35, 9 + oy, ramp("steel", 10))
    b.px(32, 8 + oy, ramp("amber", 12))
    S._fingers(b, 20, 26, 56 + oy)
    S._fingers(b, 38, 44, 56 + oy)
    return b


def _hailcaster_flash(out, oy, frame):
    mx, my = 32, 12 + oy
    if frame == "fire_00":
        S._star_burst(out, mx, my, 22, 9, "amber", points=10, step_outer=8, step_mid=12,
                      jitter=3, seed=281)
        out.ellipse_fill(mx, my, 8.0, 8.0, ramp("amber", 12))
        out.ellipse_fill(mx, my, 5.4, 5.4, ramp("amber", 15))
        out.ellipse_fill(mx, my, 3.0, 3.0, WHITE)
        out.poly_fill([(mx - 6, my + 4), (mx, 0), (mx + 6, my + 4), (mx, my + 10)], ramp("amber", 12))
        out.poly_fill([(mx - 2, my + 2), (mx, 2), (mx + 2, my + 2), (mx, my + 6)], WHITE)
        for (sx, sy) in ((8, 8), (56, 8), (4, 28), (60, 26), (18, 0), (46, 0), (12, 38), (52, 38)):
            out.px(sx, sy, ramp("amber", 11))
            out.px(sx + 1, sy + 1, ramp("rust", 5))
        S._smoke_puff(out, 8, 34, 8, 5, seed=283, density=0.5)
        S._smoke_puff(out, 55, 34, 8, 5, seed=285, density=0.5)
    elif frame == "fire_01":
        S._star_burst(out, mx, my, 13, 5, "amber", points=8, step_outer=7, step_mid=10,
                      core=ramp("amber", 15), jitter=2, seed=287)
        S._smoke_puff(out, 10, 22, 10, 6, seed=291, density=0.55)
        S._smoke_puff(out, 53, 22, 10, 6, seed=293, density=0.55)
        S._smoke_puff(out, 32, 8, 12, 6, seed=297, density=0.5)
        S._smoke_puff(out, 20, 42, 9, 5, seed=301, density=0.45)
        S._smoke_puff(out, 46, 42, 9, 5, seed=303, density=0.45)
        for (sx, sy) in ((14, 4), (48, 4), (4, 36), (58, 38), (28, 14), (38, 12)):
            out.px(sx, sy, ramp("amber", 8))
    elif frame == "recover_00":
        S._smoke_puff(out, 26, 10, 9, 5, seed=307, density=0.5)
        S._smoke_puff(out, 40, 8, 8, 5, seed=311, density=0.45)
        S._smoke_puff(out, 32, 20, 7, 4, seed=313, density=0.35)
        out.px(18, 18, ramp("amber", 7))
        out.px(47, 16, ramp("amber", 7))
        out.px(32, 2, ramp("amber", 6))


WEAPON_BUILDERS = {
    "arclance": (_weapon_arclance_body, _arclance_flash),
    "flenser": (_weapon_flenser_body, _flenser_flash),
    "hailcaster": (_weapon_hailcaster_body, _hailcaster_flash),
}
WEAPON_OY = {
    "arclance": {"idle_00": 0, "fire_00": 2, "fire_01": 1, "recover_00": 1},
    "flenser": {"idle_00": 0, "fire_00": 3, "fire_01": 2, "recover_00": 1},
    "hailcaster": {"idle_00": 0, "fire_00": 4, "fire_01": 3, "recover_00": 1},
}
WEAPON_FRAMES = ["idle_00", "fire_00", "fire_01", "recover_00"]


def weapon_frame(name, frame):
    body_fn, flash_fn = WEAPON_BUILDERS[name]
    oy = WEAPON_OY[name][frame]
    body = body_fn(oy)
    body.outline(INK)
    out = Canvas(64, 64)
    out.blit(body, 0, 0)
    if frame != "idle_00":
        flash_fn(out, oy, frame)
    return out


# ===========================================================================
# Enemy 3: Emplacement (stationary armoured burst gun, 48x48)
# ===========================================================================

def _emplacement_standing(pose):
    body = Canvas(48, 48)
    bob = pose.get("bob", 0)
    lean = pose.get("lean", 0)
    optic = pose.get("optic", 8)
    glow = pose.get("muzzle_glow", 0)
    crack = pose.get("crack", False)
    tilt = pose.get("tilt", 0)

    # floor mounting plate
    body.shaded_ellipse(24, 43, 19, 4.4, "steel", smin=2, smax=9, dither=True)
    body.ellipse_outline(24, 43, 19, 4.4, ramp("steel", 1), thickness=1)
    for rx in (8, 24, 40):
        body.px(rx, 44, ramp("steel", 11))
        body.px(rx + 1, 45, ramp("steel", 2))
    # sandbag / armour skirt around the base
    for (sx, sy, rw, rh) in ((5, 37, 12, 7), (18, 36, 14, 8), (32, 37, 11, 7)):
        body.shaded_ellipse(sx + rw / 2.0, sy + rh / 2.0, rw / 2.0, rh / 2.0,
                            "rust", smin=2, smax=8, dither=True)
        body.ellipse_outline(sx + rw / 2.0, sy + rh / 2.0, rw / 2.0, rh / 2.0,
                             ramp("rust", 1), thickness=1)
    # turret pivot
    body.rect(18, 32, 30, 38, ramp("steel", 3))
    body.hline(18, 30, 32, ramp("steel", 8))
    body.hline(18, 30, 38, ramp("steel", 1))

    cx = 24 + lean
    cy = 22 + bob + tilt
    # turret dome
    body.shaded_ellipse(cx, cy, 15.0, 14.0, "steel", smin=2, smax=12, dither=True, bias=-0.02)
    body.ellipse_outline(cx, cy, 15.0, 14.0, ramp("steel", 1), thickness=1)
    # rusted front armour plate
    plate = [(cx - 12, cy - 3), (cx + 12, cy - 3), (cx + 10, cy + 10),
             (cx - 10, cy + 10)]
    body.shaded_poly(plate, "rust", smin=2, smax=8, dither=True, bias=0.0)
    body.line(cx - 12, cy - 3, cx - 10, cy + 10, ramp("rust", 1))
    body.line(cx + 12, cy - 3, cx + 10, cy + 10, ramp("rust", 1))
    body.hline(cx - 11, cx + 11, cy - 3, ramp("rust", 9))
    for rx in (-8, 0, 8):
        body.px(cx + rx, cy + 7, ramp("steel", 10))
        body.px(cx + rx + 1, cy + 8, ramp("steel", 2))
    # chevron marking
    for i in range(4):
        body.px(cx - i, cy + 1 + i, ramp("amber", 10))
        body.px(cx + i, cy + 1 + i, ramp("amber", 10))
    # twin burst gun muzzles above the plate
    muzzles = []
    for mx in (cx - 7, cx + 7):
        body.shaded_ellipse(mx, cy - 4, 4.6, 4.2, "steel", smin=2, smax=11, dither=False)
        body.ellipse_outline(mx, cy - 4, 4.6, 4.2, ramp("steel", 1), thickness=1)
        body.ellipse_fill(mx, cy - 4, 2.6, 2.3, ramp("deep", 0))
        if glow > 0:
            body.ellipse_fill(mx, cy - 4, 2.0, 1.8, ramp("amber", clamp(glow, 3, 15)))
            if glow >= 11:
                body.px(mx, cy - 4, WHITE)
        else:
            body.px(mx, cy - 4, ramp("rust", 5))
        muzzles.append((mx, cy - 4))
    # top sensor housing and slit eye
    sx_, sy_ = cx, cy - 10
    body.rect(sx_ - 6, sy_ - 2, sx_ + 6, sy_ + 2, ramp("steel", 2))
    body.hline(sx_ - 6, sx_ + 6, sy_ - 2, ramp("steel", 1))
    body.hline(sx_ - 5, sx_ + 5, sy_ + 2, ramp("steel", 5))
    if optic > 0:
        body.hline(sx_ - 4, sx_ + 4, sy_, ramp("amber", clamp(optic, 4, 12)))
        body.hline(sx_ - 2, sx_ + 2, sy_, ramp("amber", clamp(optic + 2, 6, 15)))
        if optic >= 12:
            body.hline(sx_ - 1, sx_ + 1, sy_, WHITE)
    else:
        body.hline(sx_ - 4, sx_ + 4, sy_, ramp("steel", 1))
    # antenna
    body.vline(cx + 11, cy - 16, cy - 8, ramp("steel", 5))
    body.px(cx + 11, cy - 17, ramp("amber", 9 if optic < 12 else 14))
    # rivets on the dome shoulders
    for (rx, ry) in ((cx - 12, cy + 2), (cx + 12, cy + 2), (cx - 9, cy - 10), (cx + 9, cy - 10)):
        body.px(rx, ry, ramp("steel", 11))
        body.px(rx + 1, ry + 1, ramp("steel", 2))
    if crack:
        body.line(cx - 5, cy - 11, cx - 1, cy - 5, ramp("deep", 0))
        body.line(cx - 1, cy - 5, cx - 4, cy + 1, ramp("deep", 0))
        body.px(cx + 6, cy + 2, ramp("crimson", 8))
    return body, (cx, cy, optic, muzzles)


def emplacement_frame(kind):
    if kind in ("death_01", "death_02"):
        return _emplacement_wreck(kind)
    poses = {
        "idle_00": dict(bob=0, optic=8),
        "idle_01": dict(bob=1, optic=10),
        "alert_00": dict(bob=-1, optic=14, lean=1),
        "attack_00": dict(bob=0, optic=12, muzzle_glow=7),
        "attack_01": dict(bob=1, lean=-1, optic=15, muzzle_glow=14),
        "hurt_00": dict(bob=0, lean=-2, optic=4, tilt=2, crack=True),
        "death_00": dict(bob=2, lean=1, optic=2, tilt=6, crack=True),
    }
    pose = poses[kind]
    body, (cx, cy, optic, muzzles) = _emplacement_standing(pose)
    body.outline(INK)
    out = Canvas(48, 48)
    out.blit(body, 0, 0)
    if kind == "alert_00":
        for (sx, sy) in ((cx - 13, cy - 13), (cx + 13, cy - 13), (cx, cy - 19)):
            S._spark_px(out, sx, sy, "amber")
    if kind == "attack_00":
        for (mx, my) in muzzles:
            _bolt_ring(out, mx, my, 6, "amber", 10)
    if kind == "attack_01":
        for i, (mx, my) in enumerate(muzzles):
            S._star_burst(out, mx, my, 10, 4, "amber", points=8, step_outer=8, step_mid=12,
                          jitter=1, seed=331 + i)
            out.px(mx, my, WHITE)
        for (sx, sy) in ((8, 12), (40, 12), (4, 24), (44, 24), (16, 4), (32, 4)):
            out.px(sx, sy, ramp("amber", 10))
            out.px(sx + 1, sy, ramp("amber", 6))
        S._smoke_puff(out, 12, 14, 6, 4, seed=337, density=0.5)
        S._smoke_puff(out, 36, 14, 6, 4, seed=339, density=0.5)
    if kind == "hurt_00":
        _sparks(out, ((14, 20), (33, 16), (38, 28), (10, 30)), "crimson")
    if kind == "death_00":
        _sparks(out, ((16, 26), (30, 22), (34, 32)), "amber")
        S._smoke_puff(out, 20, 16, 5, 4, seed=341, density=0.45)
    return out


def _emplacement_wreck(kind):
    out = Canvas(48, 48)
    b = Canvas(48, 48)
    # crushed base and tilted dome
    b.shaded_ellipse(24, 42, 18, 4.6, "steel", smin=1, smax=7, dither=True)
    b.shaded_ellipse(21, 36, 13, 7.5, "steel", smin=2, smax=8, dither=True)
    b.shaded_ellipse(30, 39, 8, 5, "rust", smin=2, smax=7, dither=True)
    b.poly_fill([(10, 34), (20, 28), (24, 34), (16, 38)], ramp("rust", 4))
    b.line(10, 34, 20, 28, ramp("rust", 8))
    for (rx, ry) in ((15, 33), (27, 35), (34, 39)):
        b.px(rx, ry, ramp("steel", 9))
    # dark dead sensor
    b.rect(19, 31, 26, 34, ramp("char", 2))
    b.hline(20, 25, 32, ramp("char", 4) if kind == "death_02" else ramp("steel", 2))
    b.outline(INK)
    out.blit(b, 0, 0)
    if kind == "death_01":
        _sparks(out, ((14, 24), (32, 30), (36, 22)), "amber")
        S._smoke_puff(out, 24, 22, 7, 5, seed=347, density=0.4)
    else:
        for (x, y) in ((12, 38), (22, 40), (33, 37), (28, 42)):
            out.px(x, y, ramp("amber", 11))
            out.px(x + 1, y, ramp("amber", 7))
        S._smoke_puff(out, 22, 22, 9, 5, seed=349, density=0.5)
        S._smoke_puff(out, 34, 26, 6, 4, seed=353, density=0.35)
    return out


# ===========================================================================
# Enemy 4: Striker (fast flanker, 48x64)
# ===========================================================================

def _striker_standing(pose):
    body = Canvas(48, 64)
    bob = pose.get("bob", 0)
    lean = pose.get("lean", 0)
    optic = pose.get("optic", 9)
    legs = pose.get("legs", (0, 0, 0, 0))
    arm_dx = pose.get("arm_dx", 0)
    arm_dy = pose.get("arm_dy", 0)
    crouch = pose.get("crouch", 0)
    muzzle = pose.get("muzzle_glow", 0)

    bx = 24 + lean
    by = bob + crouch
    # tattered rust cloak / half-skirt behind legs
    body.shaded_poly([(16 + lean, 40 + by), (32 + lean, 40 + by), (35 + lean, 57 + by),
                      (29 + lean, 54 + by), (24 + lean, 59 + by), (19 + lean, 54 + by),
                      (13 + lean, 58 + by)], "char", smin=1, smax=5, dither=False, bias=0.05)
    # digitigrade legs
    ll_dx, ll_rise, lr_dx, lr_rise = legs
    for (side, dx, rise) in ((-1, ll_dx, ll_rise), (1, lr_dx, lr_rise)):
        hip = (24 + lean + side * 5, 40 + by)
        knee = (24 + lean + side * (8 + dx), 48 + by - max(0, rise) // 2)
        foot = (24 + lean + side * (6 + dx), 58 + by - rise)
        body.shaded_capsule(hip[0], hip[1], knee[0], knee[1], 3.4, 2.8, "steel",
                            smin=2, smax=9, dither=True, bias=-0.05)
        body.shaded_capsule(knee[0], knee[1], foot[0], foot[1], 2.8, 2.0, "rust",
                            smin=2, smax=9, dither=True, bias=-0.02)
        body.shaded_ellipse(knee[0], knee[1], 2.8, 2.4, "steel", smin=3, smax=10, dither=False)
        body.shaded_ellipse(foot[0], foot[1] + 2, 4.2, 2.6, "rust", smin=2, smax=8, dither=False)
        body.px(foot[0] - 1, foot[1] + 1, ramp("steel", 9))
    # narrow torso
    torso = [(16 + bx - 24 + lean, 21 + by), (32 + bx - 24 + lean, 21 + by),
             (35 + bx - 24 + lean, 32 + by), (31 + bx - 24 + lean, 42 + by),
             (17 + bx - 24 + lean, 42 + by), (13 + bx - 24 + lean, 32 + by)]
    body.shaded_poly(torso, "rust", smin=2, smax=9, dither=True, bias=-0.02)
    body.line(16 + lean, 22 + by, 13 + lean, 32 + by, ramp("rust", 1))
    body.line(32 + lean, 22 + by, 35 + lean, 32 + by, ramp("rust", 2))
    # steel rib plates
    for ry in (25, 30, 35):
        body.hline(16 + lean, 32 + lean, ry + by, ramp("steel", 5))
        body.hline(16 + lean, 32 + lean, ry + 1 + by, ramp("steel", 2))
    for rx in (18, 30):
        body.px(rx + lean, 26 + by, ramp("steel", 11))
        body.px(rx + lean, 31 + by, ramp("steel", 10))
    # chest crimson chevron
    for i in range(3):
        body.px(24 + lean - i, 28 + by + i, ramp("crimson", 11))
        body.px(24 + lean + i, 28 + by + i, ramp("crimson", 11))
    # waist
    body.rect(16 + lean, 40 + by, 32 + lean, 44 + by, ramp("char", 3))
    body.hline(16 + lean, 32 + lean, 40 + by, ramp("char", 6))
    body.rect(22 + lean, 40 + by, 26 + lean, 44 + by, ramp("steel", 5))
    body.px(23 + lean, 41 + by, ramp("amber", 11))
    # arms with burst carbines
    for side in (-1, 1):
        sh = (24 + lean + side * 10, 24 + by)
        el = (24 + lean + side * 13 + arm_dx, 33 + by + arm_dy)
        hand = (24 + lean + side * 7 + arm_dx, 35 + by + arm_dy)
        body.shaded_capsule(sh[0], sh[1], el[0], el[1], 3.2, 2.6, "steel",
                            smin=2, smax=9, dither=True, bias=-0.04)
        body.shaded_capsule(el[0], el[1], hand[0], hand[1], 2.6, 2.2, "rust",
                            smin=2, smax=8, dither=True, bias=-0.02)
        body.shaded_ellipse(hand[0], hand[1], 2.6, 2.2, "leather", smin=2, smax=7, dither=False)
        # short burst carbine pointing forward/down
        g0 = (hand[0] + side * 2, hand[1])
        g1 = (hand[0] + side * 1, hand[1] + 8)
        body.shaded_capsule(g0[0], g0[1], g1[0], g1[1], 2.2, 1.6, "steel",
                            smin=2, smax=10, dither=False)
        body.px(g1[0], g1[1] + 1, WHITE if muzzle >= 10 else ramp("deep", 0))
        if muzzle > 0:
            body.px(g1[0], g1[1] + 1, ramp("amber", clamp(muzzle, 4, 15)))
    # shoulder fins
    for side in (-1, 1):
        fx_ = 24 + lean + side * 11
        body.poly_fill([(fx_, 22 + by), (fx_ + side * 5, 16 + by), (fx_ + side * 2, 25 + by)],
                       ramp("steel", 5))
        body.line(fx_ + side * 2, 25 + by, fx_ + side * 5, 16 + by, ramp("steel", 11))
        body.px(fx_ + side * 4, 17 + by, ramp("crimson", 10))
    # wedge head with crimson visor
    hcx = bx
    hcy = 14 + by
    body.shaded_poly([(hcx - 7, hcy - 3), (hcx + 7, hcy - 3), (hcx + 5, hcy + 5),
                      (hcx, hcy + 8), (hcx - 5, hcy + 5)], "steel", smin=2, smax=12,
                     dither=True, bias=-0.02)
    body.line(hcx - 7, hcy - 3, hcx - 5, hcy + 5, ramp("steel", 1))
    body.line(hcx + 7, hcy - 3, hcx + 5, hcy + 5, ramp("steel", 2))
    # swept crest
    body.poly_fill([(hcx, hcy - 10), (hcx + 4, hcy - 3), (hcx - 4, hcy - 3)], ramp("crimson", 5))
    body.line(hcx, hcy - 9, hcx + 3, hcy - 4, ramp("crimson", 11))
    # visor slit
    if optic > 0:
        body.hline(hcx - 4, hcx + 4, hcy, ramp("crimson", clamp(optic, 4, 12)))
        body.hline(hcx - 2, hcx + 2, hcy, ramp("crimson", clamp(optic + 2, 6, 15)))
        if optic >= 12:
            body.hline(hcx - 1, hcx + 1, hcy, WHITE)
    else:
        body.hline(hcx - 4, hcx + 4, hcy, ramp("steel", 1))
    # jaw vents
    for gx in (-2, 0, 2):
        body.px(hcx + gx, hcy + 4, ramp("steel", 1))
    return body, (hcx, hcy, optic)


def striker_frame(kind):
    if kind in ("death_01", "death_02"):
        return _striker_wreck(kind)
    poses = {
        "idle_00": dict(bob=0, optic=9, legs=(0, 0, 0, 0)),
        "walk_00": dict(bob=0, lean=1, optic=9, legs=(-2, 3, 2, 0), arm_dx=0, arm_dy=1),
        "walk_01": dict(bob=-1, lean=-1, optic=9, legs=(2, 0, -2, 3), arm_dx=0, arm_dy=0),
        "alert_00": dict(bob=-1, optic=15, arm_dy=-1, arm_dx=1, legs=(0, 0, 0, 0)),
        "attack_00": dict(bob=1, optic=14, arm_dy=1, arm_dx=-1, muzzle_glow=8, crouch=1),
        "attack_01": dict(bob=2, lean=-2, optic=15, arm_dy=2, arm_dx=-1, muzzle_glow=14),
        "hurt_00": dict(bob=0, lean=-2, optic=5, arm_dx=-1, arm_dy=2, legs=(1, 0, -1, 0)),
        "death_00": dict(bob=0, crouch=9, optic=3, lean=1, legs=(2, 2, -2, 2), arm_dy=5),
    }
    pose = poses[kind]
    body, (hcx, hcy, optic) = _striker_standing(pose)
    body.outline(INK)
    out = Canvas(48, 64)
    out.blit(body, 0, 0)
    if kind == "alert_00":
        for (sx, sy) in ((hcx - 9, hcy - 6), (hcx + 9, hcy - 6), (hcx, hcy - 13)):
            S._spark_px(out, sx, sy, "crimson")
    if kind == "attack_01":
        for mx in (hcx - 9, hcx + 9):
            S._star_burst(out, mx, 45, 8, 3.2, "amber", points=6, step_outer=8,
                          step_mid=12, jitter=1, seed=361 + mx)
        for (sx, sy) in ((8, 26), (40, 24), (12, 50), (37, 50), (22, 18), (28, 18)):
            out.px(sx, sy, ramp("amber", 10))
            out.px(sx + 1, sy, ramp("amber", 6))
        S._smoke_puff(out, 12, 54, 6, 4, seed=367, density=0.45)
        S._smoke_puff(out, 36, 54, 6, 4, seed=369, density=0.45)
    if kind == "hurt_00":
        _sparks(out, ((14, 26), (32, 22), (35, 34), (12, 36)), "crimson")
    if kind == "death_00":
        _sparks(out, ((16, 38), (30, 34), (34, 46)), "amber")
        S._smoke_puff(out, 22, 30, 5, 4, seed=371, density=0.45)
    return out


def _striker_wreck(kind):
    b = Canvas(48, 64)
    # folded legs and slumped torso
    b.shaded_ellipse(15, 57, 7, 4, "rust", smin=2, smax=7, dither=True)
    b.shaded_ellipse(32, 58, 7, 4, "steel", smin=2, smax=7, dither=True)
    b.shaded_ellipse(24, 52, 12, 6, "rust", smin=2, smax=8, dither=True)
    b.poly_fill([(14, 48), (22, 42), (34, 44), (36, 52), (26, 56), (15, 55)], ramp("steel", 4))
    b.line(14, 48, 22, 42, ramp("steel", 9))
    # dropped carbine
    b.shaded_capsule(34, 56, 42, 60, 2.0, 1.6, "steel", smin=2, smax=8, dither=False)
    b.px(42, 60, ramp("amber", 8))
    # cracked head
    b.shaded_ellipse(21, 42, 6.0, 5.0, "steel", smin=2, smax=8, dither=True)
    b.hline(17, 25, 42, ramp("char", 3) if kind == "death_02" else ramp("crimson", 5))
    b.line(18, 40, 22, 44, ramp("deep", 0))
    b.outline(INK)
    out = Canvas(48, 64)
    out.blit(b, 0, 0)
    if kind == "death_01":
        _sparks(out, ((18, 36), (32, 44), (28, 30)), "crimson")
        S._smoke_puff(out, 23, 34, 7, 5, seed=373, density=0.45)
    else:
        for (x, y) in ((16, 52), (28, 50), (36, 54), (24, 58)):
            out.px(x, y, ramp("amber", 11))
            out.px(x + 1, y, ramp("amber", 7))
        S._smoke_puff(out, 22, 34, 9, 5, seed=379, density=0.5)
        S._smoke_puff(out, 34, 38, 6, 4, seed=383, density=0.4)
    return out


# ===========================================================================
# Enemy 5: Mortar (long-range area-denial, 48x56)
# ===========================================================================

def _mortar_standing(pose):
    body = Canvas(48, 56)
    charge = pose.get("charge", 0)
    optic = pose.get("optic", 8)
    recoil = pose.get("recoil", 0)
    broken = pose.get("broken", False)
    # tripod legs
    feet = [(8, 53), (24, 53), (40, 53)]
    hub = (24, 39 + recoil)
    for i, (fx, fy) in enumerate(feet):
        body.shaded_capsule(hub[0], hub[1], fx, fy, 2.8, 2.2, "steel",
                            smin=2, smax=9, dither=True, bias=-0.04)
        body.shaded_ellipse(fx, fy + 1, 4.4, 2.2, "rust", smin=2, smax=8, dither=False)
        body.px(fx, fy, ramp("steel", 10))
        # brace strut
        body.line(hub[0], hub[1] + 2, fx, fy - 4, ramp("steel", 4))
    # traverse base
    body.shaded_ellipse(hub[0], hub[1], 10.0, 4.2, "steel", smin=2, smax=9, dither=True)
    body.ellipse_outline(hub[0], hub[1], 10.0, 4.2, ramp("steel", 1), thickness=1)
    # shell crate beside the base
    body.rect(33, 44, 43, 52, ramp("leather", 4))
    body.frame(33, 44, 43, 52, ramp("leather", 8))
    body.hline(34, 42, 46, ramp("rust", 6))
    for sx in (36, 39):
        body.ellipse_fill(sx, 43, 1.8, 1.8, ramp("rust", 8))
        body.px(sx - 1, 42, ramp("amber", 10))
    # mortar tube angled up-right
    bx_, by_ = 22, 38 + recoil
    tx_, ty_ = 36, 14 + recoil
    if broken:
        tx_, ty_ = 32, 26
    body.shaded_capsule(bx_, by_, tx_, ty_, 5.4, 4.6, "steel", smin=2, smax=11,
                        dither=True, bias=0.02)
    body.line(bx_ - 4, by_ - 2, tx_ - 4, ty_ + 3, ramp("steel", 12))
    body.line(bx_ + 4, by_ + 2, tx_ + 4, ty_ - 4, ramp("steel", 2))
    # rust bands along the tube
    for t in (0.25, 0.55, 0.82):
        cx_ = bx_ + (tx_ - bx_) * t
        cy_ = by_ + (ty_ - by_) * t
        body.rect(int(cx_) - 5, int(cy_) - 2, int(cx_) + 5, int(cy_) + 1, ramp("rust", 5))
        body.hline(int(cx_) - 5, int(cx_) + 5, int(cy_) - 2, ramp("rust", 10))
        body.px(int(cx_) - 3, int(cy_) - 1, ramp("amber", 10))
    # muzzle collar
    body.ellipse_fill(tx_, ty_, 6.0, 4.4, ramp("steel", 4))
    body.ellipse_outline(tx_, ty_, 6.0, 4.4, ramp("steel", 1), thickness=1)
    body.ellipse_fill(tx_, ty_, 3.8, 2.6, ramp("deep", 0))
    if charge > 0:
        body.ellipse_fill(tx_, ty_, 3.0, 2.2, ramp("amber", clamp(charge, 3, 15)))
        if charge >= 11:
            body.px(tx_, ty_, WHITE)
    # front sensor housing on the hub
    body.rect(15, 33 + recoil, 24, 38 + recoil, ramp("steel", 2))
    body.hline(15, 24, 33 + recoil, ramp("steel", 1))
    body.hline(16, 23, 38 + recoil, ramp("steel", 5))
    if optic > 0:
        body.hline(17, 23, 36 + recoil, ramp("amber", clamp(optic, 4, 12)))
        body.hline(19, 21, 36 + recoil, ramp("amber", clamp(optic + 2, 6, 15)))
        if optic >= 12:
            body.px(20, 36 + recoil, WHITE)
    else:
        body.hline(17, 23, 36 + recoil, ramp("steel", 1))
    # warning lamp and elevation strut
    body.vline(26, 26 + recoil, 36 + recoil, ramp("steel", 4))
    body.px(26, 25 + recoil, ramp("crimson", 11 if charge > 0 else 5))
    body.line(26, 30 + recoil, 16, 36 + recoil, ramp("steel", 5))
    if broken:
        body.line(26, 30, 32, 40, ramp("deep", 0))
        body.px(28, 34, ramp("amber", 8))
    return body, (tx_, ty_, optic)


def mortar_frame(kind):
    if kind in ("death_01", "death_02"):
        return _mortar_wreck(kind)
    poses = {
        "idle_00": dict(charge=0, optic=8),
        "idle_01": dict(charge=0, optic=10, recoil=1),
        "alert_00": dict(charge=3, optic=14, recoil=0),
        "telegraph_00": dict(charge=7, optic=13, recoil=1),
        "telegraph_01": dict(charge=13, optic=15, recoil=2),
        "attack_00": dict(charge=15, optic=15, recoil=3),
        "attack_01": dict(charge=4, optic=12, recoil=5),
        "hurt_00": dict(charge=0, optic=4, recoil=2, broken=True),
        "death_00": dict(charge=0, optic=2, recoil=7, broken=True),
    }
    pose = poses[kind]
    body, (tx_, ty_, optic) = _mortar_standing(pose)
    body.outline(INK)
    out = Canvas(48, 56)
    out.blit(body, 0, 0)
    if kind == "alert_00":
        S._spark_px(out, 36, 8, "amber")
        S._spark_px(out, 42, 16, "amber")
    if kind == "telegraph_00":
        _bolt_ring(out, tx_, ty_, 8, "amber", 9)
    if kind == "telegraph_01":
        _bolt_ring(out, tx_, ty_, 10, "amber", 12)
        _bolt_ring(out, tx_, ty_, 6, "amber", 8)
        for (sx, sy) in ((42, 4), (30, 4), (44, 18), (26, 12)):
            out.px(sx, sy, ramp("amber", 10))
    if kind == "attack_00":
        S._star_burst(out, tx_, ty_, 15, 6, "amber", points=8, step_outer=8, step_mid=12,
                      jitter=2, seed=401)
        out.ellipse_fill(tx_, ty_, 4.2, 4.2, WHITE)
        for (sx, sy) in ((42, 8), (28, 6), (44, 30), (22, 22), (34, 4)):
            out.px(sx, sy, ramp("amber", 11))
            out.px(sx + 1, sy, ramp("amber", 7))
        S._smoke_puff(out, 38, 22, 6, 4, seed=403, density=0.5)
    if kind == "attack_01":
        S._smoke_puff(out, 36, 12, 8, 5, seed=409, density=0.55)
        S._smoke_puff(out, 42, 20, 5, 4, seed=411, density=0.45)
        for (sx, sy) in ((30, 8), (44, 26), (26, 16)):
            out.px(sx, sy, ramp("amber", 8))
    if kind == "hurt_00":
        _sparks(out, ((16, 34), (28, 28), (32, 40), (12, 44)), "crimson")
    if kind == "death_00":
        _sparks(out, ((18, 32), (30, 26), (34, 42)), "amber")
        S._smoke_puff(out, 24, 26, 6, 4, seed=413, density=0.5)
    return out


def _mortar_wreck(kind):
    b = Canvas(48, 56)
    # collapsed tube lying on the ground and splayed legs
    b.shaded_capsule(10, 48, 34, 38, 4.6, 3.8, "steel", smin=2, smax=7, dither=True)
    b.line(10, 46, 32, 36, ramp("steel", 10))
    b.shaded_capsule(14, 46, 6, 54, 2.2, 1.8, "rust", smin=2, smax=7, dither=False)
    b.shaded_capsule(26, 44, 38, 54, 2.2, 1.8, "rust", smin=2, smax=7, dither=False)
    b.shaded_ellipse(34, 40, 5.0, 3.8, "steel", smin=2, smax=7, dither=False)
    b.ellipse_fill(36, 38, 2.6, 1.8, ramp("deep", 0))
    # scattered shell
    b.ellipse_fill(40, 50, 2.6, 2.2, ramp("rust", 7))
    b.px(39, 49, ramp("amber", 10))
    b.outline(INK)
    out = Canvas(48, 56)
    out.blit(b, 0, 0)
    if kind == "death_01":
        _sparks(out, ((18, 38), (32, 34), (36, 46)), "amber")
        S._smoke_puff(out, 24, 34, 7, 5, seed=419, density=0.45)
    else:
        for (x, y) in ((16, 44), (28, 40), (38, 36), (22, 50)):
            out.px(x, y, ramp("amber", 11))
            out.px(x + 1, y, ramp("amber", 7))
        S._smoke_puff(out, 22, 32, 9, 5, seed=421, density=0.5)
        S._smoke_puff(out, 34, 28, 6, 4, seed=431, density=0.4)
    return out


# ===========================================================================
# Enemy 6: Warden boss (64x64, phase/telegraph frames)
# ===========================================================================

WARDEN_FRAMES = [
    "idle_00", "idle_01", "alert_00", "phase1_00", "phase2_00", "phase3_00",
    "telegraph_00", "telegraph_01", "attack_00", "attack_01", "sweep_00",
    "charge_00", "summon_00", "hurt_00", "death_00", "death_01", "death_02",
]


def _warden_standing(pose):
    body = Canvas(64, 64)
    phase = pose.get("phase", 1)
    bob = pose.get("bob", 0)
    lean = pose.get("lean", 0)
    crouch = pose.get("crouch", 0)
    core_glow = pose.get("core_glow", 9)
    visor = pose.get("visor", 11)
    arm_l = pose.get("arm_l", 0)
    arm_r = pose.get("arm_r", 0)
    exposed = pose.get("exposed", False)
    summon = pose.get("summon", False)
    crown_broken = pose.get("crown_broken", False)
    sweep = pose.get("sweep", 0)

    bx = 32 + lean
    by = bob + crouch
    core_rn = {1: "amber", 2: "crimson", 3: "ice"}[phase]

    # summoning ring at the feet
    if summon:
        for ang in range(0, 360, 18):
            a = math.radians(ang)
            rx = 32 + math.cos(a) * 22
            ry = 58 + math.sin(a) * 5.5
            body.px(int(round(rx)), int(round(ry)), ramp("violet", 10))
            body.px(int(round(rx)) + 1, int(round(ry)) - 1, ramp("violet", 6))
        for (dx, dy) in ((-14, 0), (14, 0), (0, -6), (0, 6)):
            body.px(32 + dx, 58 + dy, ramp("crimson", 11))

    # tattered cloak behind
    cloak_rn = "deep" if phase < 3 else "char"
    body.shaded_poly([(18 + bx - 32, 24 + by), (46 + bx - 32, 24 + by),
                      (54 + bx - 32, 58 + by), (46 + bx - 32, 54 + by),
                      (40 + bx - 32, 62 + by), (32 + bx - 32, 56 + by),
                      (24 + bx - 32, 62 + by), (18 + bx - 32, 54 + by),
                      (10 + bx - 32, 58 + by)], cloak_rn, smin=1, smax=6,
                     dither=True, bias=0.04)
    for x in (22, 30, 38, 44):
        body.line(x + lean, 28 + by, x - 2 + lean, 54 + by, ramp(cloak_rn, 1))
        body.line(x + 1 + lean, 29 + by, x - 1 + lean, 52 + by, ramp(cloak_rn, 4))

    # armoured legs
    for side in (-1, 1):
        hip = (32 + lean + side * 8, 44 + by)
        knee = (32 + lean + side * 11, 52 + by)
        foot = (32 + lean + side * 10, 60 + by)
        body.shaded_capsule(hip[0], hip[1], knee[0], knee[1], 6.0, 5.0, "steel",
                            smin=2, smax=10, dither=True, bias=-0.05)
        body.shaded_capsule(knee[0], knee[1], foot[0], foot[1], 4.8, 4.0, "steel",
                            smin=2, smax=9, dither=True, bias=-0.04)
        body.shaded_ellipse(knee[0], knee[1], 4.6, 4.0, "steel", smin=3, smax=11, dither=False)
        body.ellipse_outline(knee[0], knee[1], 4.6, 4.0, ramp("steel", 1), thickness=1)
        body.px(knee[0] - 1, knee[1] - 1, ramp("steel", 13))
        body.shaded_ellipse(foot[0], foot[1] + 2, 7.0, 3.6, "steel", smin=2, smax=9, dither=False)
        body.hline(foot[0] - 5, foot[0] + 5, int(foot[1] + 4), ramp("steel", 1))
        body.px(foot[0], foot[1] - 1, ramp("verdigris", 6))
    # tasset plates with chevrons
    for side in (-1, 1):
        tx_ = 32 + lean + side * 9
        body.shaded_poly([(tx_ - 5, 42 + by), (tx_ + 5, 42 + by),
                          (tx_ + 4, 50 + by), (tx_, 53 + by), (tx_ - 4, 50 + by)],
                         "verdigris", smin=2, smax=8, dither=True)
        body.line(tx_ - 5, 42 + by, tx_ - 4, 50 + by, ramp("verdigris", 1))
        for i in range(3):
            body.px(tx_ - i, 45 + by + i, ramp("amber", 10))
            body.px(tx_ + i, 45 + by + i, ramp("amber", 10))

    # tabard and broad torso
    body.rect(27 + lean, 38 + by, 37 + lean, 54 + by, ramp("deep", 2))
    body.vline(27 + lean, 38 + by, 54 + by, ramp("steel", 3))
    body.vline(37 + lean, 38 + by, 54 + by, ramp("deep", 0))
    for i in range(4):
        body.px(32 + lean - i, 44 + by + i, ramp("amber", 8))
        body.px(32 + lean + i, 44 + by + i, ramp("amber", 8))
    torso = [(17 + bx - 32, 24 + by), (47 + bx - 32, 24 + by), (50 + bx - 32, 36 + by),
             (44 + bx - 32, 46 + by), (20 + bx - 32, 46 + by), (14 + bx - 32, 36 + by)]
    body.shaded_poly(torso, "steel", smin=2, smax=12, dither=True, bias=-0.02)
    body.line(17 + lean, 25 + by, 14 + lean, 36 + by, ramp("steel", 1))
    body.line(47 + lean, 25 + by, 50 + lean, 36 + by, ramp("steel", 2))
    # bone chest plate
    chest = [(23 + lean, 27 + by), (41 + lean, 27 + by), (43 + lean, 37 + by),
             (32 + lean, 44 + by), (21 + lean, 37 + by)]
    body.shaded_poly(chest, "bone", smin=3, smax=11, dither=True, bias=0.0)
    body.line(23 + lean, 27 + by, 21 + lean, 37 + by, ramp("bone", 5))
    body.line(41 + lean, 27 + by, 43 + lean, 37 + by, ramp("bone", 1))
    body.line(21 + lean, 37 + by, 32 + lean, 44 + by, ramp("bone", 1))
    body.line(43 + lean, 37 + by, 32 + lean, 44 + by, ramp("bone", 1))
    # chest chevron
    for i in range(5):
        body.px(32 + lean - i, 30 + by + i, ramp("amber", 12))
        body.px(32 + lean + i, 30 + by + i, ramp("amber", 12))
        body.px(32 + lean - i, 31 + by + i, ramp("amber", 7))
        body.px(32 + lean + i, 31 + by + i, ramp("amber", 7))

    # central core (phase-coloured)
    core_x, core_y = 32 + lean, 38 + by
    if exposed:
        # cracked-open chest revealing the exposed core
        body.shaded_ellipse(core_x, core_y, 8.6, 8.0, "char", smin=0, smax=4, dither=False)
        body.ellipse_outline(core_x, core_y, 8.6, 8.0, ramp("char", 6), thickness=1)
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            body.line(core_x + math.cos(a) * 6, core_y + math.sin(a) * 6,
                      core_x + math.cos(a) * 10, core_y + math.sin(a) * 10,
                      ramp("crimson", 8))
    body.shaded_ellipse(core_x, core_y, 5.6, 5.4, "deep", smin=0, smax=4, dither=False)
    body.ellipse_outline(core_x, core_y, 5.6, 5.4, ramp("steel", 7), thickness=1)
    gr = clamp(core_glow, 3, 15)
    body.ellipse_fill(core_x, core_y, 4.0, 3.8, ramp(core_rn, gr))
    body.ellipse_fill(core_x, core_y, 2.2, 2.1, ramp(core_rn, min(15, gr + 3)))
    if core_glow >= 11:
        body.ellipse_fill(core_x, core_y, 1.0, 1.0, WHITE)
    if exposed:
        for (dx, dy) in ((-4, -3), (4, 2), (-2, 4), (3, -4)):
            body.px(core_x + dx, core_y + dy, WHITE if core_glow >= 12 else ramp(core_rn, 15))

    # pauldrons with spikes
    for side, arm in ((-1, arm_l), (1, arm_r)):
        px_ = 32 + lean + side * 19
        py_ = 26 + by
        body.shaded_ellipse(px_, py_, 8.6, 7.4, "steel", smin=2, smax=12, dither=True)
        body.ellipse_outline(px_, py_, 8.6, 7.4, ramp("steel", 1), thickness=1)
        body.shaded_ellipse(px_, py_ + 1, 6.2, 4.8, "verdigris", smin=2, smax=8, dither=True)
        for i in range(3):
            body.px(px_ + side * (4 + i), py_ - 2 - i, ramp("amber", 9))
        # spike on top
        body.poly_fill([(px_ - 2, py_ - 6), (px_ + side * 1, py_ - 14), (px_ + 2, py_ - 6)],
                       ramp("steel", 7))
        body.line(px_ + side * 1, py_ - 13, px_ + side * 1, py_ - 6, ramp("steel", 12))
        body.px(px_ + side * 1, py_ - 14, ramp(core_rn, 12))

    # arms
    for side, arm in ((-1, arm_l), (1, arm_r)):
        sh = (32 + lean + side * 19, 28 + by)
        el = (32 + lean + side * (23 + arm), 37 + by + abs(arm) * 0.4)
        hand = (32 + lean + side * (16 + arm), 42 + by - abs(arm) * 0.2)
        body.shaded_capsule(sh[0], sh[1], el[0], el[1], 4.8, 4.0, "steel",
                            smin=2, smax=10, dither=True, bias=-0.04)
        body.shaded_capsule(el[0], el[1], hand[0], hand[1], 4.0, 3.4, "steel",
                            smin=2, smax=10, dither=True, bias=-0.02)
        body.shaded_ellipse(hand[0], hand[1], 4.4, 3.8, "steel", smin=3, smax=11, dither=False)
        body.ellipse_outline(hand[0], hand[1], 4.4, 3.8, ramp("steel", 1), thickness=1)
    # right arm barrage cannon (3 barrels)
    rc_x = 32 + lean + 16 + arm_r
    rc_y = 44 + by
    for i, off in enumerate((-3, 0, 3)):
        body.shaded_capsule(rc_x + off, rc_y, rc_x + off, rc_y + 7, 1.8, 1.4, "steel",
                            smin=2, smax=11, dither=False)
        body.px(rc_x + off, rc_y + 8, ramp("amber", 12 if pose.get("muzzle", 0) > 6 else 5))
    # left arm sweep blade
    lb_x = 32 + lean - 16 - arm_l
    lb_y = 42 + by
    if sweep:
        angle = math.radians(-150 + sweep * 16)
    else:
        angle = math.radians(115)
    tip_x = lb_x + math.cos(angle) * 15
    tip_y = lb_y + math.sin(angle) * 15
    body.poly_fill([(lb_x - 2, lb_y - 2), (tip_x, tip_y), (lb_x + 2, lb_y + 3)],
                   ramp("steel", 8))
    body.line(lb_x, lb_y, tip_x, tip_y, ramp("crimson", 11))
    body.line(lb_x + 1, lb_y, tip_x, tip_y + 1, ramp("steel", 12))

    # head and bone mask
    hcx = bx
    hcy = 17 + by
    body.shaded_ellipse(hcx, hcy, 9.0, 9.4, "steel", smin=2, smax=12, dither=True)
    body.ellipse_outline(hcx, hcy, 9.0, 9.4, ramp("steel", 1), thickness=1)
    body.shaded_ellipse(hcx, hcy + 1, 6.8, 7.2, "bone", smin=3, smax=12, dither=True)
    body.ellipse_outline(hcx, hcy + 1, 6.8, 7.2, ramp("bone", 2), thickness=1)
    # crown spikes
    crown = [(-8, 9), (-4, 13), (0, 15), (4, 13), (8, 9)] if not crown_broken else [(-8, 7), (-4, 5), (4, 8), (8, 6)]
    for i, (dx, h) in enumerate(crown):
        body.poly_fill([(hcx + dx - 2, hcy - 7), (hcx + dx, hcy - 7 - h), (hcx + dx + 2, hcy - 7)],
                       ramp("steel", 6 if i % 2 == 0 else 4))
        body.line(hcx + dx, hcy - 7 - h, hcx + dx + 1, hcy - 7, ramp("steel", 12))
        if not crown_broken or i in (1, 3):
            body.px(hcx + dx, hcy - 8 - h, ramp("amber", 11))
    # visor slit
    if visor > 0:
        body.hline(hcx - 5, hcx + 5, hcy, ramp("crimson", clamp(visor, 4, 11)))
        body.hline(hcx - 4, hcx + 4, hcy + 1, ramp("crimson", clamp(visor + 1, 5, 13)))
        body.hline(hcx - 2, hcx + 2, hcy, ramp("crimson", clamp(visor + 3, 8, 15)))
        if visor >= 12:
            body.hline(hcx - 1, hcx + 1, hcy, WHITE)
    else:
        body.hline(hcx - 5, hcx + 5, hcy, ramp("char", 2))
    # mouth grille / mask seam
    for gx in range(-3, 4, 2):
        body.vline(hcx + gx, hcy + 4, hcy + 6, ramp("char", 2))
    body.hline(hcx - 4, hcx + 4, hcy + 3, ramp("bone", 3))
    body.px(hcx - 3, hcy - 2, WHITE)
    return body, (hcx, hcy, visor, core_x, core_y)


def warden_frame(kind):
    if kind in ("death_01", "death_02"):
        return _warden_wreck(kind)
    poses = {
        "idle_00": dict(phase=1, bob=0, core_glow=9, visor=11),
        "idle_01": dict(phase=1, bob=1, core_glow=11, visor=10),
        "alert_00": dict(phase=1, bob=-1, core_glow=13, visor=15),
        "phase1_00": dict(phase=1, bob=0, core_glow=12, visor=13, arm_r=2),
        "phase2_00": dict(phase=2, bob=1, core_glow=12, visor=12, arm_l=3),
        "phase3_00": dict(phase=3, bob=-1, core_glow=15, visor=14, exposed=True, crown_broken=True),
        "telegraph_00": dict(phase=2, bob=0, crouch=1, core_glow=10, visor=13, arm_r=-1),
        "telegraph_01": dict(phase=2, bob=-1, core_glow=15, visor=15, arm_r=-2, arm_l=-1),
        "attack_00": dict(phase=1, bob=1, core_glow=14, visor=14, arm_r=3, muzzle=14),
        "attack_01": dict(phase=2, bob=0, core_glow=13, visor=15, arm_l=4, sweep=2),
        "sweep_00": dict(phase=2, bob=1, lean=-2, core_glow=13, visor=13, arm_l=4, sweep=6),
        "charge_00": dict(phase=3, bob=1, crouch=2, lean=2, core_glow=15, visor=15, exposed=True, crown_broken=True),
        "summon_00": dict(phase=3, bob=0, core_glow=14, visor=14, exposed=True, crown_broken=True, summon=True),
        "hurt_00": dict(phase=2, bob=0, lean=-2, core_glow=7, visor=5, arm_l=-1, arm_r=-1),
        "death_00": dict(phase=2, bob=2, crouch=8, core_glow=4, visor=2, crown_broken=True, exposed=True),
    }
    pose = poses[kind]
    body, (hcx, hcy, visor, core_x, core_y) = _warden_standing(pose)
    body.outline(INK)
    out = Canvas(64, 64)
    out.blit(body, 0, 0)
    phase = pose.get("phase", 1)
    core_rn = {1: "amber", 2: "crimson", 3: "ice"}[phase]
    if kind == "alert_00":
        for (sx, sy) in ((hcx - 11, hcy - 8), (hcx + 11, hcy - 8), (hcx, hcy - 18)):
            S._spark_px(out, sx, sy, "amber")
    if kind == "telegraph_00":
        _bolt_ring(out, core_x, core_y, 12, core_rn, 10)
    if kind == "telegraph_01":
        _bolt_ring(out, core_x, core_y, 14, core_rn, 13)
        _bolt_ring(out, core_x, core_y, 9, core_rn, 9)
        for (sx, sy) in ((4, 12), (60, 12), (4, 52), (60, 52), (32, 2)):
            out.px(sx, sy, ramp(core_rn, 11))
            out.px(sx + 1, sy, ramp(core_rn, 7))
    if kind == "attack_00":
        for off in (-5, 0, 5):
            mx = 32 + pose.get("lean", 0) + 16 + pose.get("arm_r", 0) + off
            S._star_burst(out, mx, 53, 7.5, 3.0, "amber", points=6, step_outer=8,
                          step_mid=12, jitter=1, seed=441 + off)
        S._smoke_puff(out, 50, 56, 7, 4, seed=443, density=0.45)
    if kind == "attack_01" or kind == "sweep_00":
        # cone sweep arc in front of the left blade
        cx_, cy_ = 22, 44
        for ang in range(140, 240, 10):
            a = math.radians(ang)
            col = ramp("crimson", 12) if ang % 20 == 0 else ramp("amber", 10)
            for r in (14, 17, 20):
                out.px(int(round(cx_ + math.cos(a) * r)), int(round(cy_ + math.sin(a) * r)), col)
        for (sx, sy) in ((4, 30), (6, 44), (10, 56), (8, 24)):
            out.px(sx, sy, ramp("crimson", 9))
    if kind == "charge_00":
        for sy in range(20, 58, 4):
            out.hline(2, 8, sy, ramp("ice", 7))
            out.hline(56, 61, sy, ramp("ice", 6))
        _sparks(out, ((12, 30), (52, 34), (16, 50)), "ice")
    if kind == "summon_00":
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            x = int(round(32 + math.cos(a) * 26))
            y = int(round(58 + math.sin(a) * 6.5))
            out.px(x, y, ramp("violet", 13))
            out.px(x, y - 1, WHITE if ang % 90 == 0 else ramp("violet", 9))
        for (sx, sy) in ((6, 18), (58, 18), (6, 40), (58, 40)):
            out.px(sx, sy, ramp("violet", 9))
    if kind == "hurt_00":
        _sparks(out, ((20, 26), (44, 22), (48, 38), (14, 40), (32, 34)), "crimson")
    if kind == "death_00":
        _sparks(out, ((22, 44), (42, 40), (48, 52)), "amber")
        S._smoke_puff(out, 30, 36, 7, 5, seed=447, density=0.5)
    return out


def _warden_wreck(kind):
    b = Canvas(64, 64)
    # fallen cloak mound
    b.shaded_poly([(8, 58), (20, 48), (44, 48), (56, 58), (48, 62), (16, 62)],
                  "deep" if kind == "death_01" else "char", smin=1, smax=5, dither=True)
    # collapsed chest and pauldrons
    b.shaded_ellipse(32, 52, 20, 8, "steel", smin=2, smax=8, dither=True)
    b.shaded_ellipse(15, 54, 7, 5, "steel", smin=2, smax=7, dither=False)
    b.shaded_ellipse(49, 55, 7, 5, "steel", smin=2, smax=7, dither=False)
    b.shaded_poly([(24, 48), (40, 48), (38, 58), (26, 58)], "bone", smin=2, smax=7, dither=True)
    # dead core
    b.shaded_ellipse(32, 52, 4.6, 4.0, "char", smin=0, smax=4, dither=False)
    b.px(32, 52, ramp("crimson", 5) if kind == "death_01" else ramp("char", 6))
    # cracked mask and fallen crown spikes
    b.shaded_ellipse(44, 50, 6.0, 5.4, "bone", smin=2, smax=8, dither=True)
    b.hline(40, 48, 50, ramp("char", 2))
    b.line(42, 47, 45, 52, ramp("deep", 0))
    for (x, y) in ((12, 50), (18, 46), (54, 48)):
        b.poly_fill([(x, y), (x + 2, y - 5), (x + 4, y)], ramp("steel", 5))
        b.px(x + 2, y - 6, ramp("amber", 6 if kind == "death_02" else 8))
    # fallen sweep blade
    b.shaded_capsule(8, 56, 22, 60, 2.2, 1.6, "steel", smin=2, smax=8, dither=False)
    b.line(10, 56, 22, 60, ramp("crimson", 7))
    b.outline(INK)
    out = Canvas(64, 64)
    out.blit(b, 0, 0)
    if kind == "death_01":
        _sparks(out, ((20, 44), (44, 42), (50, 52)), "amber")
        S._smoke_puff(out, 30, 38, 9, 6, seed=449, density=0.45)
    else:
        for (x, y) in ((16, 54), (30, 48), (46, 56), (54, 50), (24, 58)):
            out.px(x, y, ramp("amber", 11))
            out.px(x + 1, y, ramp("amber", 7))
            out.px(x, y - 1, ramp("crimson", 6))
        S._smoke_puff(out, 28, 34, 12, 7, seed=457, density=0.5)
        S._smoke_puff(out, 44, 36, 8, 5, seed=461, density=0.4)
    return out


ENEMY_BUILDERS = {
    "emplacement": emplacement_frame,
    "striker": striker_frame,
    "mortar": mortar_frame,
    "warden": warden_frame,
}
ENEMY_SET_FRAMES = {
    "emplacement": ["idle_00", "idle_01", "alert_00", "attack_00", "attack_01",
                    "hurt_00", "death_00", "death_01", "death_02"],
    "striker": ["idle_00", "walk_00", "walk_01", "alert_00", "attack_00", "attack_01",
                "hurt_00", "death_00", "death_01", "death_02"],
    "mortar": ["idle_00", "idle_01", "alert_00", "telegraph_00", "telegraph_01",
               "attack_00", "attack_01", "hurt_00", "death_00", "death_01", "death_02"],
    "warden": WARDEN_FRAMES,
}
ENEMY_SET_SIZE = {
    "emplacement": (48, 48),
    "striker": (48, 64),
    "mortar": (48, 56),
    "warden": (64, 64),
}


# ===========================================================================
# Items / pickups (32x32: _00 idle, _01 hover + glint)
# ===========================================================================

def item_key_cobalt(hover=False):
    return S.item_key("cobalt", hover)


def item_key_ivory(hover=False):
    return S.item_key("ivory", hover)


def item_ammo_cell(hover=False):
    b = Canvas(32, 32)
    # steel tray
    b.rect(4, 22, 27, 28, ramp("steel", 4))
    b.frame(4, 22, 27, 28, ramp("steel", 8))
    b.hline(5, 26, 23, ramp("steel", 1))
    b.rect(7, 24, 24, 25, ramp("verdigris", 5))
    # three arc cells standing in the tray
    for i, cx in enumerate((9, 16, 23)):
        b.shaded_capsule(cx, 21, cx, 9, 3.2, 2.8, "steel", smin=2, smax=11, dither=True)
        # glowing cell window (cobalt/deep blue with ice core)
        b.rect(cx - 1, 12, cx + 1, 19, ramp("deep", 2))
        b.vline(cx, 12, 19, ramp("ice", 12))
        b.px(cx, 12, WHITE)
        b.px(cx, 15, ramp("deep", 8))
        # terminal cap and amber band
        b.rect(cx - 2, 7, cx + 2, 9, ramp("steel", 5))
        b.hline(cx - 2, cx + 2, 7, ramp("steel", 11))
        b.px(cx, 6, ramp("amber", 11))
        b.rect(cx - 3, 17, cx + 3, 18, ramp("rust", 5))
        b.hline(cx - 3, cx + 3, 17, ramp("rust", 9))
    b.px(8, 9, WHITE)
    return S._finish_item(b, (27, 5) if hover else (27, 6), "ice", hover)


def item_ammo_charge(hover=False):
    b = Canvas(32, 32)
    # crate
    b.rect(4, 17, 27, 28, ramp("leather", 4))
    b.frame(4, 17, 27, 28, ramp("leather", 8))
    b.hline(5, 26, 18, ramp("leather", 10))
    b.hline(5, 26, 27, ramp("leather", 1))
    b.rect(13, 19, 18, 26, ramp("steel", 4))
    b.frame(13, 19, 18, 26, ramp("steel", 8))
    b.px(15, 21, ramp("amber", 11))
    b.px(16, 23, ramp("amber", 9))
    # three round charge shells on top
    for i, cx in enumerate((10, 16, 22)):
        cy = 11
        b.shaded_ellipse(cx, cy, 3.8, 3.8, "rust", smin=3, smax=11, dither=True)
        b.ellipse_outline(cx, cy, 3.8, 3.8, ramp("steel", 1), thickness=1)
        b.rect(cx - 1, cy - 1, cx + 1, cy + 1, ramp("amber", 11))
        b.px(cx, cy, WHITE)
        b.px(cx - 2, cy - 2, ramp("rust", 13))
        # fuse nub
        b.px(cx, cy - 5, ramp("steel", 8))
        b.px(cx, cy - 6, ramp("amber", 9))
    return S._finish_item(b, (27, 4) if hover else (27, 5), "amber", hover)


def item_weapon_arclance(hover=False):
    b = Canvas(32, 32)
    # diagonal mini Arc Lance
    b.shaded_capsule(22, 25, 27, 29, 3.8, 3.2, "leather", smin=1, smax=6, dither=True)
    b.shaded_poly([(13, 16), (22, 16), (26, 22), (23, 27), (15, 25), (11, 20)], "steel",
                  smin=3, smax=11, dither=True)
    b.shaded_capsule(14, 16, 5, 5, 2.2, 1.4, "steel", smin=2, smax=11, dither=True)
    b.line(15, 15, 6, 5, ramp("steel", 12))
    # coil rings and ice glow
    b.rect(9, 10, 12, 12, ramp("rust", 5))
    b.hline(9, 12, 10, ramp("rust", 10))
    b.rect(18, 19, 21, 23, ramp("deep", 2))
    b.vline(19, 20, 22, ramp("ice", 12))
    b.px(19, 20, WHITE)
    # twin prongs
    b.px(4, 3, ramp("ice", 13))
    b.px(7, 3, ramp("ice", 10))
    b.px(5, 2, WHITE)
    # verdigris canister
    b.shaded_ellipse(15, 22, 2.2, 3.2, "verdigris", smin=2, smax=8, dither=False)
    return S._finish_item(b, (26, 4) if hover else (26, 5), "ice", hover)


def item_weapon_flenser(hover=False):
    b = Canvas(32, 32)
    # stock
    b.shaded_poly([(10, 22), (21, 22), (23, 29), (10, 29)], "leather", smin=1, smax=6, dither=True)
    b.line(10, 22, 10, 29, ramp("leather", 1))
    # receiver
    b.rect(9, 17, 23, 24, ramp("steel", 4))
    b.frame(9, 17, 23, 24, ramp("steel", 8))
    b.ellipse_fill(16, 20, 2.6, 2.2, ramp("rust", 6))
    b.px(15, 19, WHITE)
    # five fanned emitter prongs
    for (tx, ty) in ((4, 8), (10, 5), (16, 4), (22, 5), (28, 8)):
        b.shaded_capsule(16, 17, tx, ty, 2.0, 1.4, "steel", smin=2, smax=10, dither=True)
        b.px(tx, ty, ramp("rust", 11))
        b.px(tx, ty + 1, ramp("amber", 9))
    b.rect(15, 14, 17, 16, ramp("amber", 10))
    b.px(16, 14, WHITE)
    return S._finish_item(b, (26, 4) if hover else (26, 5), "amber", hover)


def item_weapon_hailcaster(hover=False):
    b = Canvas(32, 32)
    # receiver
    b.shaded_poly([(9, 21), (23, 21), (25, 28), (21, 30), (11, 30), (7, 28)], "steel",
                  smin=2, smax=10, dither=True)
    b.line(9, 21, 7, 28, ramp("steel", 1))
    b.line(23, 21, 25, 28, ramp("steel", 2))
    b.rect(12, 23, 20, 27, ramp("steel", 3))
    b.frame(12, 23, 20, 27, ramp("steel", 7))
    # wide mortar tube
    b.shaded_capsule(16, 21, 16, 9, 5.0, 4.2, "steel", smin=2, smax=11, dither=True)
    b.vline(12, 11, 20, ramp("steel", 12))
    b.vline(20, 11, 20, ramp("steel", 2))
    b.rect(11, 17, 21, 19, ramp("rust", 5))
    b.hline(11, 21, 17, ramp("rust", 10))
    # muzzle and loaded shell
    b.ellipse_fill(16, 9, 4.2, 2.2, ramp("steel", 1))
    b.ellipse_fill(16, 9, 2.8, 1.5, ramp("deep", 0))
    b.ellipse_fill(16, 8, 1.8, 1.3, ramp("rust", 7))
    b.px(15, 7, ramp("amber", 13))
    # spare shell
    b.ellipse_fill(24, 18, 2.2, 2.2, ramp("rust", 7))
    b.px(23, 17, ramp("amber", 11))
    # gauge
    b.ellipse_fill(8, 19, 2.2, 2.2, ramp("bone", 9))
    b.px(9, 18, ramp("crimson", 9))
    return S._finish_item(b, (26, 4) if hover else (26, 5), "amber", hover)


EXP_ITEM_FUNCS = {
    "item_key_cobalt": item_key_cobalt,
    "item_key_ivory": item_key_ivory,
    "item_ammo_cell": item_ammo_cell,
    "item_ammo_charge": item_ammo_charge,
    "item_weapon_arclance": item_weapon_arclance,
    "item_weapon_flenser": item_weapon_flenser,
    "item_weapon_hailcaster": item_weapon_hailcaster,
}


# ===========================================================================
# Mechanism sprites (transparent billboards)
# ===========================================================================

def mechanism_switch(frame):
    cv = Canvas(32, 32)
    # wall backplate
    cv.rect(5, 4, 26, 28, ramp("steel", 3))
    cv.frame(5, 4, 26, 28, ramp("steel", 7))
    cv.frame(6, 5, 25, 27, ramp("steel", 2))
    for (rx, ry) in ((7, 6), (24, 6), (7, 26), (24, 26)):
        cv.px(rx, ry, ramp("steel", 11))
        cv.px(rx + 1, ry, ramp("steel", 2))
    cv.rect(9, 8, 22, 14, ramp("deep", 1))
    cv.frame(9, 8, 22, 14, ramp("steel", 4))
    # lever slot and handle
    cv.rect(14, 10, 17, 24, ramp("char", 2))
    if frame == 0:
        hy = 12
        lamp_rn, lamp_step = "crimson", 7
    else:
        hy = 20
        lamp_rn, lamp_step = "signal", 12
    cv.shaded_capsule(16, 16, 16, hy, 2.2, 1.8, "steel", smin=2, smax=10, dither=False)
    cv.ellipse_fill(16, hy, 3.2, 2.8, ramp("crimson", 8))
    cv.ellipse_outline(16, hy, 3.2, 2.8, ramp("char", 1), thickness=1)
    cv.px(15, hy - 1, WHITE)
    cv.ellipse_fill(12, 11, 1.6, 1.6, ramp(lamp_rn, lamp_step))
    cv.px(11, 10, WHITE if frame else ramp("crimson", 10))
    # chevron direction cue
    if frame == 0:
        for i in range(3):
            cv.px(21 - i, 18 + i, ramp("steel", 5))
            cv.px(21 + i, 18 + i, ramp("steel", 5))
    else:
        for i in range(3):
            cv.px(21 - i, 22 - i, ramp("signal", 9))
            cv.px(21 + i, 22 - i, ramp("signal", 9))
    # label plate
    cv.rect(11, 25, 21, 27, ramp("steel", 2))
    cv.hline(12, 20, 26, ramp("amber", 8 if frame else 4))
    cv.outline(INK)
    out = Canvas(32, 32)
    out.blit(cv, 0, 0)
    return out


def mechanism_plate(frame):
    cv = Canvas(32, 32)
    # floor plate in 3/4 view
    pressed = frame == 1
    top = 11 if pressed else 9
    cv.shaded_poly([(4, 22), (16, top - 2), (28, 22), (16, 29)], "steel",
                   smin=2, smax=9, dither=True, bias=0.05)
    cv.line(4, 22, 16, top - 2, ramp("steel", 10))
    cv.line(28, 22, 16, top - 2, ramp("steel", 3))
    cv.line(4, 22, 16, 29, ramp("steel", 2))
    cv.line(28, 22, 16, 29, ramp("steel", 1))
    # inset tread plate and amber chevron border
    cv.poly_fill([(9, 22), (16, top + 2), (23, 22), (16, 26)], ramp("steel", 4))
    for i in range(3):
        cv.px(16, 20 + i, ramp("amber", 10 if not pressed else 13))
        cv.px(15 - i, 21 + i, ramp("amber", 7 if not pressed else 10))
        cv.px(17 + i, 21 + i, ramp("amber", 7 if not pressed else 10))
    # corner bolts
    for (x, y) in ((7, 22), (25, 22), (16, top + 1)):
        cv.px(x, y, ramp("steel", 11))
        cv.px(x + 1, y, ramp("steel", 2))
    # indicator lamp at the rim
    cv.ellipse_fill(16, 28, 2.0, 1.4, ramp("signal", 11 if pressed else 4))
    if pressed:
        cv.ellipse_fill(16, 27, 1.0, 0.8, WHITE)
    cv.outline(INK)
    out = Canvas(32, 32)
    out.blit(cv, 0, 0)
    return out


def mechanism_keg(frame):
    cv = Canvas(32, 32)
    # barrel body
    cv.shaded_ellipse(16, 19, 8.6, 10.4, "leather", smin=2, smax=10, dither=True, bias=0.02)
    cv.ellipse_outline(16, 19, 8.6, 10.4, ramp("char", 1), thickness=1)
    # stave lines
    for x in (10, 13, 16, 19, 22):
        cv.vline(x, 10, 29, ramp("leather", 3))
        cv.vline(x + 1, 12, 27, ramp("leather", 9))
    # steel hoops
    for hy in (11, 18, 26):
        cv.hline(8, 24, hy, ramp("steel", 4))
        cv.hline(9, 23, hy + 1, ramp("steel", 8))
        cv.hline(9, 23, hy + 2, ramp("steel", 1))
    # top rim and hazard band
    cv.ellipse_fill(16, 10, 7.4, 2.6, ramp("rust", 5))
    cv.ellipse_outline(16, 10, 7.4, 2.6, ramp("steel", 7), thickness=1)
    cv.rect(11, 21, 21, 23, ramp("amber", 9))
    for x in range(11, 22, 3):
        cv.px(x, 22, ramp("char", 2))
        cv.px(x + 1, 22, ramp("char", 2))
    # danger symbol (flame/cross) on the front
    cv.px(16, 13, ramp("crimson", 11))
    cv.px(15, 14, ramp("crimson", 9))
    cv.px(17, 14, ramp("crimson", 9))
    cv.px(16, 15, ramp("amber", 12))
    # fuse
    if frame == 0:
        cv.line(16, 10, 19, 5, ramp("steel", 5))
        cv.px(19, 4, ramp("rust", 7))
    else:
        cv.line(16, 10, 19, 5, ramp("steel", 5))
        cv.px(19, 4, ramp("amber", 13))
        cv.px(20, 3, WHITE)
        S._spark_px(cv, 20, 3, "amber")
    cv.outline(INK)
    out = Canvas(32, 32)
    out.blit(cv, 0, 0)
    return out


def mechanism_pylon(frame):
    cv = Canvas(32, 48)
    alarm = frame == 1
    # base pedestal
    cv.rect(8, 38, 24, 45, ramp("steel", 4))
    cv.hline(8, 24, 38, ramp("steel", 8))
    cv.hline(8, 24, 45, ramp("steel", 1))
    cv.rect(10, 40, 22, 42, ramp("verdigris", 5))
    cv.rect(11, 34, 21, 39, ramp("steel", 3))
    cv.frame(11, 34, 21, 39, ramp("steel", 7))
    # mast
    cv.rect(14, 14, 18, 36, ramp("steel", 4))
    cv.vline(14, 14, 36, ramp("steel", 8))
    cv.vline(18, 14, 36, ramp("steel", 1))
    for ly in (20, 27, 33):
        cv.hline(13, 19, ly, ramp("steel", 6))
        cv.hline(13, 19, ly + 1, ramp("steel", 2))
    # horn dishes
    cv.shaded_ellipse(9, 20, 5.0, 6.4, "steel", smin=2, smax=10, dither=True)
    cv.ellipse_outline(9, 20, 5.0, 6.4, ramp("steel", 1), thickness=1)
    cv.shaded_ellipse(23, 20, 5.0, 6.4, "steel", smin=2, smax=10, dither=True)
    cv.ellipse_outline(23, 20, 5.0, 6.4, ramp("steel", 1), thickness=1)
    cv.ellipse_fill(9, 20, 2.6, 3.4, ramp("deep", 1))
    cv.ellipse_fill(23, 20, 2.6, 3.4, ramp("deep", 1))
    if alarm:
        cv.ellipse_fill(9, 20, 1.8, 2.4, ramp("crimson", 12))
        cv.ellipse_fill(23, 20, 1.8, 2.4, ramp("crimson", 12))
        cv.px(8, 18, WHITE)
        cv.px(22, 18, WHITE)
    # top lamp
    cv.ellipse_fill(16, 10, 4.4, 4.0, ramp("steel", 3))
    cv.ellipse_outline(16, 10, 4.4, 4.0, ramp("steel", 8), thickness=1)
    lamp_rn = "crimson" if alarm else "amber"
    cv.ellipse_fill(16, 10, 2.8, 2.6, ramp(lamp_rn, 12 if alarm else 7))
    if alarm:
        cv.px(15, 9, WHITE)
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            cv.px(int(round(16 + math.cos(a) * 7)), int(round(10 + math.sin(a) * 7)),
                  ramp("crimson", 10))
    # chevron badge
    for i in range(3):
        cv.px(16 - i, 26 + i, ramp("amber", 10 if alarm else 6))
        cv.px(16 + i, 26 + i, ramp("amber", 10 if alarm else 6))
    cv.outline(INK)
    out = Canvas(32, 48)
    out.blit(cv, 0, 0)
    return out


def mechanism_core(frame):
    cv = Canvas(32, 48)
    warm = frame  # 0 cold, 1 warming, 2 ready
    # pedestal
    cv.rect(5, 36, 27, 46, ramp("steel", 4))
    cv.hline(5, 27, 36, ramp("steel", 9))
    cv.hline(5, 27, 46, ramp("steel", 1))
    cv.rect(8, 38, 24, 40, ramp("verdigris", 5))
    for rx in (8, 23):
        cv.px(rx, 43, ramp("steel", 11))
    # cage uprights
    for bx in (6, 24):
        cv.vline(bx, 14, 36, ramp("steel", 3))
        cv.vline(bx + 1, 14, 36, ramp("steel", 7))
        cv.vline(bx + 2, 14, 36, ramp("steel", 1))
    cv.rect(6, 11, 26, 14, ramp("steel", 4))
    cv.hline(6, 26, 11, ramp("steel", 9))
    cv.hline(6, 26, 14, ramp("steel", 1))
    # top ring finial
    cv.shaded_ellipse(16, 9, 4.6, 3.2, "steel", smin=2, smax=9, dither=False)
    cv.ellipse_outline(16, 9, 4.6, 3.2, ramp("steel", 1), thickness=1)
    # orb
    cx, cy = 16, 25
    if warm == 0:
        orb_rn, orb_glow, inner = "steel", 6, 4
    elif warm == 1:
        orb_rn, orb_glow, inner = "amber", 11, 8
    else:
        orb_rn, orb_glow, inner = "amber", 15, 12
    for y in range(14, 37):
        for x in range(7, 26):
            d = math.hypot(x - cx, y - cy)
            if d <= 8.4:
                if d <= 2.4:
                    col = WHITE if warm > 0 else ramp("steel", 9)
                elif d <= 4.4:
                    col = ramp(orb_rn, orb_glow)
                elif d <= 6.6:
                    col = ramp(orb_rn, max(3, orb_glow - 3))
                else:
                    col = ramp(orb_rn if warm else "deep", inner if warm else 2)
                cv.px(x, y, col)
    cv.ellipse_outline(cx, cy, 8.4, 8.4, ramp("amber" if warm else "steel", 4 if warm else 2), thickness=1)
    # front cage bars
    for bx in (12, 20):
        cv.vline(bx, 14, 36, ramp("steel", 4))
        cv.vline(bx + 1, 14, 36, ramp("steel", 2))
    # state cues: chevrons on the pedestal
    for i in range(3):
        col = ramp("signal", 11) if warm == 2 else (ramp("amber", 9) if warm == 1 else ramp("steel", 5))
        cv.px(16 - i, 41 + (i // 2), col)
        cv.px(16 + i, 41 + (i // 2), col)
    if warm == 2:
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            cv.px(int(round(cx + math.cos(a) * 11)), int(round(cy + math.sin(a) * 11)), ramp("amber", 9))
    cv.outline(INK)
    out = Canvas(32, 48)
    out.blit(cv, 0, 0)
    return out


def mechanism_valve(frame):
    cv = Canvas(32, 32)
    opened = frame == 1
    # pipe stub and flange
    cv.rect(2, 13, 9, 19, ramp("rust", 5))
    cv.hline(2, 9, 13, ramp("rust", 10))
    cv.hline(2, 9, 19, ramp("rust", 2))
    cv.rect(8, 11, 12, 21, ramp("steel", 4))
    cv.frame(8, 11, 12, 21, ramp("steel", 8))
    # valve wheel
    cx, cy = 19, 16
    cv.shaded_ellipse(cx, cy, 10.0, 10.0, "crimson", smin=2, smax=9, dither=True)
    cv.ellipse_outline(cx, cy, 10.0, 10.0, ramp("char", 1), thickness=1)
    cv.ellipse_fill(cx, cy, 5.2, 5.2, ramp("steel", 3))
    cv.ellipse_outline(cx, cy, 5.2, 5.2, ramp("steel", 8), thickness=1)
    # rotated spokes show state (vertical = closed, diagonal = open)
    offsets = (90, 45) if opened else (90, 0)
    for ang in (offsets[1], offsets[1] + 60, offsets[1] + 120):
        a = math.radians(ang)
        dx, dy = math.cos(a), math.sin(a)
        cv.line(cx - dx * 9, cy - dy * 9, cx + dx * 9, cy + dy * 9, ramp("char", 1))
        cv.line(cx - dx * 9, cy - dy * 9 + 1, cx + dx * 9, cy + dy * 9 + 1, ramp("crimson", 11))
    cv.px(cx, cy, WHITE)
    cv.px(cx - 1, cy, ramp("steel", 10))
    # state indicator lamp
    cv.ellipse_fill(16, 5, 2.4, 2.0, ramp("steel", 2))
    cv.ellipse_fill(16, 5, 1.4, 1.2, ramp("signal", 11) if opened else ramp("crimson", 8))
    cv.px(15, 4, WHITE)
    cv.outline(INK)
    out = Canvas(32, 32)
    out.blit(cv, 0, 0)
    return out


def mechanism_gate(frame):
    cv = Canvas(48, 48)
    opened = frame == 1
    # stone jambs and lintel
    cv.rect(0, 0, 47, 5, ramp("slate", 5))
    cv.hline(0, 47, 0, ramp("slate", 8))
    cv.hline(0, 47, 5, ramp("deep", 1))
    cv.rect(0, 6, 6, 47, ramp("slate", 4))
    cv.rect(41, 6, 47, 47, ramp("slate", 4))
    cv.vline(6, 6, 47, ramp("slate", 7))
    cv.vline(41, 6, 47, ramp("slate", 2))
    cv.rect(0, 42, 47, 47, ramp("slate", 3))
    cv.hline(0, 47, 42, ramp("slate", 7))
    # dark opening behind
    cv.rect(7, 6, 40, 42, ramp("deep", 0))
    # portcullis bars
    if opened:
        bar_top, bar_bot = 6, 16
    else:
        bar_top, bar_bot = 6, 41
    for bx in (10, 16, 22, 28, 34, 39):
        cv.rect(bx, bar_top, bx + 3, bar_bot, ramp("steel", 3))
        cv.vline(bx, bar_top, bar_bot, ramp("steel", 8))
        cv.vline(bx + 3, bar_top, bar_bot, ramp("steel", 1))
        cv.px(bx + 1, bar_bot, ramp("steel", 11))
    if not opened:
        for by in (16, 26, 36):
            cv.hline(8, 40, by, ramp("steel", 4))
            cv.hline(8, 40, by + 1, ramp("steel", 8))
            cv.hline(8, 40, by + 2, ramp("steel", 1))
        for bx in (10, 22, 34):
            cv.px(bx + 1, 26, ramp("amber", 10))
    else:
        # raised bar tips and counterweight chain
        cv.hline(8, 40, 16, ramp("steel", 5))
        cv.hline(8, 40, 17, ramp("steel", 2))
        for bx in (10, 22, 34):
            cv.px(bx + 1, 17, ramp("signal", 10))
        cv.rect(20, 5, 27, 10, ramp("steel", 4))
        cv.hline(20, 27, 5, ramp("steel", 9))
    # state lamp on lintel
    cv.ellipse_fill(24, 3, 2.0, 1.4, ramp("signal" if opened else "crimson", 11 if opened else 8))
    cv.outline(INK)
    _round_corners(cv)
    out = Canvas(48, 48)
    out.blit(cv, 0, 0)
    return out


def mechanism_shutter(frame):
    cv = Canvas(48, 48)
    opened = frame == 1
    # steel frame
    cv.rect(0, 0, 47, 47, ramp("steel", 3))
    cv.frame(0, 0, 47, 47, ramp("steel", 7))
    cv.rect(3, 3, 44, 44, ramp("char", 1))
    # roller housing at the top
    cv.rect(2, 2, 45, 10, ramp("steel", 5))
    cv.hline(2, 45, 2, ramp("steel", 10))
    cv.hline(2, 45, 10, ramp("steel", 1))
    for rx in (6, 16, 30, 41):
        cv.px(rx, 6, ramp("steel", 12))
        cv.px(rx + 1, 7, ramp("steel", 2))
    if opened:
        sh_top, sh_bot = 11, 18
    else:
        sh_top, sh_bot = 11, 43
    for y in range(sh_top, sh_bot + 1):
        ly = (y - sh_top) % 5
        step = {0: 8, 1: 6, 2: 4, 3: 3, 4: 2}[ly]
        for x in range(4, 44):
            if x in (4, 43):
                cv.px(x, y, ramp("steel", 1))
            else:
                cv.px(x, y, ramp("steel", step))
    # hazard chevrons on the bottom slat
    if not opened:
        for y in range(37, 43):
            for x in range(4, 44):
                if (x + y) % 8 < 4:
                    cv.px(x, y, ramp("amber", 8))
                else:
                    cv.px(x, y, ramp("char", 2))
        cv.hline(4, 43, 37, ramp("char", 2))
        cv.hline(4, 43, 43, ramp("steel", 6))
    else:
        cv.hline(4, 43, 18, ramp("steel", 6))
        cv.hline(4, 43, 19, ramp("steel", 1))
        # opening shows dark interior with guide rails
        cv.rect(5, 20, 42, 42, ramp("deep", 0))
        for gx in (8, 39):
            cv.vline(gx, 20, 42, ramp("steel", 3))
            cv.vline(gx + 1, 20, 42, ramp("steel", 6))
        for gy in range(24, 42, 5):
            cv.hline(6, 41, gy, ramp("deep", 2))
    # status lamp
    cv.ellipse_fill(24, 6, 2.4, 1.8, ramp("signal" if opened else "crimson", 11 if opened else 9))
    cv.px(23, 5, WHITE)
    cv.outline(INK)
    _round_corners(cv)
    out = Canvas(48, 48)
    out.blit(cv, 0, 0)
    return out


def mechanism_vent(frame):
    cv = Canvas(32, 32)
    state = frame  # 0 closed, 1 telegraph, 2 active
    # floor vent housing
    cv.shaded_poly([(3, 20), (16, 8), (29, 20), (16, 30)], "steel", smin=2, smax=9,
                   dither=True, bias=0.04)
    cv.line(3, 20, 16, 8, ramp("steel", 10))
    cv.line(29, 20, 16, 8, ramp("steel", 3))
    cv.line(3, 20, 16, 30, ramp("steel", 2))
    cv.line(29, 20, 16, 30, ramp("steel", 1))
    # inner opening
    inner = [(8, 20), (16, 13), (24, 20), (16, 26)]
    if state == 0:
        cv.poly_fill(inner, ramp("char", 2))
        for gy in (17, 20, 23):
            cv.hline(9, 23, gy, ramp("steel", 4))
            cv.hline(9, 23, gy + 1, ramp("steel", 1))
    elif state == 1:
        cv.poly_fill(inner, ramp("amber", 5))
        cv.poly_fill([(11, 20), (16, 15), (21, 20), (16, 24)], ramp("amber", 9))
        for gy in (17, 20, 23):
            cv.hline(9, 23, gy, ramp("steel", 5))
        cv.px(16, 20, WHITE)
    else:
        cv.poly_fill(inner, ramp("ice", 8))
        cv.poly_fill([(11, 20), (16, 15), (21, 20), (16, 24)], ramp("ice", 13))
        # steam plume rising from the vent
        for (cx_, cy_, rx_, ry_, seed) in ((16, 11, 6, 5, 471), (12, 5, 4.5, 3.5, 473),
                                           (20, 4, 4.5, 3.5, 479)):
            S._smoke_puff(cv, cx_, cy_, rx_, ry_, seed=seed, density=0.6)
            for y in range(int(cy_ - ry_), int(cy_ + ry_) + 1):
                for x in range(int(cx_ - rx_), int(cx_ + rx_) + 1):
                    if cv.get(x, y) == ramp("char", 3) or cv.get(x, y) == ramp("char", 4) or cv.get(x, y) == ramp("char", 5) or cv.get(x, y) == ramp("char", 6):
                        cv.px(x, y, ramp("ice", 11 if (x + y) % 2 else 8))
        cv.px(16, 13, WHITE)
    # corner bolts
    for (x, y) in ((6, 20), (26, 20), (16, 10), (16, 28)):
        cv.px(x, y, ramp("steel", 11))
        cv.px(x + 1, y, ramp("steel", 2))
    cv.outline(INK)
    out = Canvas(32, 32)
    out.blit(cv, 0, 0)
    return out


def mechanism_cache(frame):
    cv = Canvas(32, 32)
    opened = frame == 1
    # strongbox base
    cv.rect(4, 18, 27, 28, ramp("leather", 4))
    cv.frame(4, 18, 27, 28, ramp("steel", 3))
    cv.hline(5, 26, 19, ramp("leather", 9))
    cv.hline(5, 26, 27, ramp("leather", 1))
    for rx in (7, 24):
        cv.vline(rx, 19, 27, ramp("steel", 6))
        cv.px(rx, 23, ramp("amber", 10))
    # lid
    if opened:
        cv.shaded_poly([(4, 18), (8, 8), (25, 8), (27, 18)], "leather", smin=2, smax=8, dither=True)
        cv.line(8, 8, 25, 8, ramp("steel", 8))
        cv.poly_fill([(8, 18), (11, 10), (22, 10), (24, 18)], ramp("deep", 1))
        # gold/treasure glint inside
        for (x, y) in ((12, 16), (15, 14), (18, 15), (21, 16), (16, 17), (13, 12), (19, 12)):
            cv.px(x, y, ramp("amber", 12))
            cv.px(x, y - 1, ramp("amber", 8))
        cv.px(16, 13, WHITE)
        S._spark_px(cv, 22, 6, "amber")
        cv.px(8, 9, WHITE)
    else:
        cv.shaded_poly([(4, 18), (6, 12), (25, 12), (27, 18)], "leather", smin=2, smax=8, dither=True)
        cv.hline(6, 25, 12, ramp("steel", 8))
        cv.hline(5, 26, 18, ramp("steel", 4))
        cv.rect(13, 16, 18, 21, ramp("steel", 4))
        cv.frame(13, 16, 18, 21, ramp("steel", 9))
        cv.px(15, 18, ramp("char", 1))
        cv.px(16, 19, ramp("char", 1))
    # chevron emblem
    for i in range(3):
        cv.px(16 - i, 23 + i, ramp("amber", 9 if opened else 6))
        cv.px(16 + i, 23 + i, ramp("amber", 9 if opened else 6))
    cv.outline(INK)
    out = Canvas(32, 32)
    out.blit(cv, 0, 0)
    return out


MECHANISM_BUILDERS = {
    "mechanism_switch": mechanism_switch,
    "mechanism_plate": mechanism_plate,
    "mechanism_keg": mechanism_keg,
    "mechanism_pylon": mechanism_pylon,
    "mechanism_core": mechanism_core,
    "mechanism_valve": mechanism_valve,
    "mechanism_gate": mechanism_gate,
    "mechanism_shutter": mechanism_shutter,
    "mechanism_vent": mechanism_vent,
    "mechanism_cache": mechanism_cache,
}
MECHANISM_SET_FRAMES = {
    "mechanism_switch": (2, 32, 32),
    "mechanism_plate": (2, 32, 32),
    "mechanism_keg": (2, 32, 32),
    "mechanism_pylon": (2, 32, 48),
    "mechanism_core": (3, 32, 48),
    "mechanism_valve": (2, 32, 32),
    "mechanism_gate": (2, 48, 48),
    "mechanism_shutter": (2, 48, 48),
    "mechanism_vent": (3, 32, 32),
    "mechanism_cache": (2, 32, 32),
}


# ===========================================================================
# FX sprites
# ===========================================================================

def fx_arcbolt(frame):
    cv = Canvas(16, 16)
    if frame == 0:
        S._star_burst(cv, 8, 8, 7.4, 2.6, "ice", points=8, step_outer=8, step_mid=13,
                      core=WHITE, jitter=1, seed=501)
        cv.hline(2, 5, 8, ramp("ice", 9))
        cv.hline(10, 13, 8, ramp("ice", 9))
        cv.px(8, 1, WHITE)
        for (x, y) in ((3, 3), (12, 4), (4, 12), (11, 12)):
            cv.px(x, y, ramp("deep", 6))
    else:
        S._star_burst(cv, 8, 8, 4.8, 1.8, "ice", points=6, step_outer=6, step_mid=10,
                      core=ramp("ice", 15), seed=503)
        for (x, y) in ((2, 6), (13, 8), (4, 13), (11, 2), (8, 14), (8, 1)):
            cv.px(x, y, ramp("ice", 8))
        cv.px(8, 8, WHITE)
    return cv


def fx_mortar_shell(frame):
    cv = Canvas(16, 16)
    if frame == 0:
        # shell body
        cv.shaded_ellipse(8, 9, 3.6, 4.2, "steel", smin=2, smax=10, dither=False)
        cv.ellipse_outline(8, 9, 3.6, 4.2, ramp("char", 1), thickness=1)
        cv.ellipse_fill(8, 6, 2.2, 1.8, ramp("rust", 8))
        cv.px(7, 5, ramp("amber", 12))
        cv.px(8, 4, ramp("amber", 10))
        # tail fins and smoke
        cv.px(6, 13, ramp("steel", 5))
        cv.px(10, 13, ramp("steel", 5))
        cv.px(8, 14, ramp("amber", 8))
        S._smoke_puff(cv, 8, 3, 4, 2.4, seed=511, density=0.6)
    else:
        cv.shaded_ellipse(8, 9, 3.2, 3.8, "steel", smin=2, smax=8, dither=False)
        cv.ellipse_outline(8, 9, 3.2, 3.8, ramp("char", 1), thickness=1)
        cv.ellipse_fill(8, 6, 1.8, 1.4, ramp("rust", 6))
        cv.px(7, 5, ramp("amber", 10))
        cv.px(6, 12, ramp("steel", 4))
        cv.px(10, 12, ramp("steel", 4))
        S._smoke_puff(cv, 8, 3, 5, 2.8, seed=513, density=0.45)
    cv.outline(INK)
    return cv


def fx_explosion(frame):
    cv = Canvas(32, 32)
    if frame == 0:
        S._star_burst(cv, 16, 16, 15, 6, "amber", points=10, step_outer=9, step_mid=13,
                      jitter=2, seed=521)
        cv.ellipse_fill(16, 16, 7.5, 7.5, ramp("amber", 14))
        cv.ellipse_fill(16, 16, 4.5, 4.5, WHITE)
        for (x, y) in ((3, 4), (28, 5), (4, 27), (27, 26), (16, 1), (1, 16), (30, 14)):
            cv.px(x, y, ramp("amber", 11))
    elif frame == 1:
        for (cx_, cy_, r_, seed) in ((16, 17, 13.0, 523), (9, 12, 7.0, 527), (23, 11, 6.5, 531),
                                     (11, 23, 6.0, 533), (22, 23, 6.5, 537)):
            S._star_burst(cv, cx_, cy_, r_, r_ * 0.5, "amber", points=8, step_outer=6,
                          step_mid=11, core=None, jitter=2, seed=seed)
        cv.ellipse_fill(16, 17, 9.0, 8.6, ramp("amber", 9))
        cv.ellipse_fill(16, 17, 6.0, 5.6, ramp("amber", 13))
        cv.ellipse_fill(16, 16, 3.4, 3.2, ramp("crimson", 13))
        for (x, y) in ((2, 8), (29, 9), (6, 29), (26, 28), (16, 1), (1, 18)):
            cv.px(x, y, ramp("crimson", 9))
    elif frame == 2:
        for (cx_, cy_, r_, seed) in ((16, 16, 14.0, 541), (8, 14, 8.0, 547), (24, 13, 8.0, 557),
                                     (12, 24, 7.5, 563), (23, 24, 7.0, 569)):
            S._star_burst(cv, cx_, cy_, r_, r_ * 0.55, "crimson", points=8, step_outer=5,
                          step_mid=8, core=None, jitter=3, seed=seed)
        cv.ellipse_fill(16, 16, 9.5, 9.0, ramp("crimson", 7))
        cv.ellipse_fill(16, 16, 5.5, 5.0, ramp("amber", 7))
        S._smoke_puff(cv, 9, 8, 6, 4, seed=571, density=0.6)
        S._smoke_puff(cv, 23, 8, 6, 4, seed=577, density=0.6)
    else:
        S._smoke_puff(cv, 16, 16, 15, 14, seed=587, density=0.5)
        S._smoke_puff(cv, 9, 10, 7, 5, seed=593, density=0.45)
        S._smoke_puff(cv, 24, 22, 6, 5, seed=599, density=0.45)
        for (x, y) in ((7, 20), (22, 9), (15, 27), (26, 15), (11, 8)):
            cv.px(x, y, ramp("amber", 10))
            cv.px(x + 1, y, ramp("crimson", 7))
    cv.outline(INK)
    return cv


def fx_steam(frame):
    cv = Canvas(16, 16)
    if frame == 0:
        S._smoke_puff(cv, 8, 9, 6.5, 6.0, seed=601, density=0.8)
        for y in range(16):
            for x in range(16):
                c = cv.get(x, y)
                if c in (ramp("char", 3), ramp("char", 4), ramp("char", 5), ramp("char", 6)):
                    cv.px(x, y, ramp("ice", 12 if (x + y) % 3 else 9))
        for (x, y) in ((6, 6), (10, 8), (7, 11)):
            cv.px(x, y, WHITE)
    else:
        S._smoke_puff(cv, 8, 7, 6.0, 5.0, seed=607, density=0.45)
        S._smoke_puff(cv, 11, 11, 4.0, 3.5, seed=613, density=0.4)
        for y in range(16):
            for x in range(16):
                c = cv.get(x, y)
                if c in (ramp("char", 3), ramp("char", 4), ramp("char", 5), ramp("char", 6)):
                    cv.px(x, y, ramp("ice", 8))
        cv.px(8, 6, WHITE)
    cv.outline(INK)
    return cv


FX_BUILDERS = {
    "fx_arcbolt": (fx_arcbolt, 2, 16, 16),
    "fx_mortar_shell": (fx_mortar_shell, 2, 16, 16),
    "fx_explosion": (fx_explosion, 4, 32, 32),
    "fx_steam": (fx_steam, 2, 16, 16),
}


# ===========================================================================
# HUD key icons (16x16)
# ===========================================================================

def icon_key_cobalt():
    return S.icon_key("cobalt")


def icon_key_ivory():
    return S.icon_key("ivory")


# Descriptions used by generate_art.py and the manifest.
EXP_DESC = {
    "weapon_arclance": "Arc Lance first-person precision rail projector with coil rings, ice cell and twin arc prongs",
    "weapon_flenser": "Flenser first-person five-prong close-cone scatter projector with crimson shell drum",
    "weapon_hailcaster": "Hailcaster first-person mortar tube with loaded charge shell, side rack and gauge",
    "emplacement": "Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit",
    "striker": "Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor",
    "mortar": "Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate",
    "warden": "The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade",
    "item_key_cobalt": "Cobalt key pickup: hexagonal hex bow (shape code), cobalt-blue shaft and teeth",
    "item_key_ivory": "Ivory key pickup: four-point star bow (shape code), ivory shaft and teeth",
    "item_ammo_cell": "Arc cell tin: three glowing cobalt/ice cells in a steel tray (+Arc Lance ammo)",
    "item_ammo_charge": "Hailcaster charge crate: three round fuzed charge shells on a leather crate (+Hailcaster ammo)",
    "item_weapon_arclance": "Arc Lance weapon pickup icon (diagonal mini rail projector with ice cell)",
    "item_weapon_flenser": "Flenser weapon pickup icon (five-prong fan projector)",
    "item_weapon_hailcaster": "Hailcaster weapon pickup icon (upright mortar tube with loaded shell)",
    "mechanism_switch": "Toggle lever switch mechanism: wall plate and lever with off/on frames and status lamp",
    "mechanism_plate": "Pressure plate mechanism: floor tread plate with raised/pressed frames and lamp",
    "mechanism_keg": "Powder keg mechanism: banded keg with fuse intact and lit frames",
    "mechanism_pylon": "Alarm pylon mechanism: mast with horn dishes and idle/alarm frames",
    "mechanism_core": "Beacon core objective mechanism: caged pedestal orb with cold/warming/ready frames",
    "mechanism_valve": "Toggle valve mechanism: pipe flange and crimson wheel with closed/open frames",
    "mechanism_gate": "Switch-gated portcullis mechanism: stone frame and steel bars with closed/open frames",
    "mechanism_shutter": "Lockdown shutter mechanism: steel slatted shutter with closed/open frames",
    "mechanism_vent": "Timed steam vent mechanism: floor grate with closed/telegraph/active steam frames",
    "mechanism_cache": "Secret cache strongbox mechanism: chest with closed/open treasure frames",
    "fx_arcbolt": "Arc bolt projectile FX: 2-frame ice-blue arc burst and decay",
    "fx_mortar_shell": "Mortar shell projectile FX: 2-frame finned shell with smoke trail",
    "fx_explosion": "Explosion FX: 4-frame 32x32 flash, fireball, smoke and embers burst",
    "fx_steam": "Steam hazard FX: 2-frame 16x16 steam burst and decay",
}

EXP_FRAME_ROLE = {
    "weapon": {
        "idle_00": "idle frame (muzzle at rest)",
        "fire_00": "muzzle flash peak with recoil",
        "fire_01": "flash decay, smoke and ejected casing",
        "recover_00": "recoil settle with smoke wisps",
    },
    "emplacement": {
        "idle_00": "idle frame 0 (sensor dim)",
        "idle_01": "idle frame 1 (sensor pulse +1 px)",
        "alert_00": "alert frame (sensor bright, amber rays)",
        "attack_00": "pre-burst charge rings at both muzzles",
        "attack_01": "burst discharge (twin muzzle stars and smoke)",
        "hurt_00": "hurt recoil (tilt, cracked plate, crimson sparks)",
        "death_00": "death frame 0 (turret slumps, dead sensor)",
        "death_01": "death frame 1 (collapsed turret heap)",
        "death_02": "death frame 2 (wreckage with embers and smoke)",
    },
    "striker": {
        "idle_00": "idle frame 0 (standing)",
        "walk_00": "walk frame 0 (left stride)",
        "walk_01": "walk frame 1 (right stride)",
        "alert_00": "alert frame (crimson visor flare, carbines raised)",
        "attack_00": "attack wind-up (muzzle glow)",
        "attack_01": "attack burst (twin carbine flashes and smoke)",
        "hurt_00": "hurt recoil (lean back, crimson sparks)",
        "death_00": "death frame 0 (buckling, carbine dropped)",
        "death_01": "death frame 1 (collapsed heap)",
        "death_02": "death frame 2 (wreckage with embers and smoke)",
    },
    "mortar": {
        "idle_00": "idle frame 0 (tube rest)",
        "idle_01": "idle frame 1 (settle)",
        "alert_00": "alert frame (sensor bright, charge pip)",
        "telegraph_00": "telegraph 0 (charging ring at muzzle)",
        "telegraph_01": "telegraph 1 (peak charge ring and rays)",
        "attack_00": "attack launch (muzzle star burst and smoke)",
        "attack_01": "attack recoil (smoke plume and settle)",
        "hurt_00": "hurt recoil (bent strut, crimson sparks)",
        "death_00": "death frame 0 (tube collapses)",
        "death_01": "death frame 1 (fallen tube heap)",
        "death_02": "death frame 2 (wreckage with embers and smoke)",
    },
    "warden": {
        "idle_00": "idle frame 0 (phase 1 stance, amber core)",
        "idle_01": "idle frame 1 (core pulse, 1 px settle)",
        "alert_00": "alert frame (crown flare, visor rays)",
        "phase1_00": "boss phase 1 stance (barrage cannon raised, amber core)",
        "phase2_00": "boss phase 2 stance (sweep blade extended, crimson core)",
        "phase3_00": "boss phase 3 stance (exposed core, broken crown, enraged)",
        "telegraph_00": "boss telegraph 0 (core charge ring, brace)",
        "telegraph_01": "boss telegraph 1 (peak charge rings and rays)",
        "attack_00": "barrage cannon burst (triple muzzle stars and smoke)",
        "attack_01": "cone sweep start (crimson arc slash)",
        "sweep_00": "cone sweep follow-through (wide arc slash)",
        "charge_00": "enraged charge lunge with speed streaks",
        "summon_00": "summon ring sigil and violet glyphs at the feet",
        "hurt_00": "hurt recoil (core dim, crimson sparks)",
        "death_00": "death frame 0 (buckling to knees, crown fallen)",
        "death_01": "death frame 1 (collapsed heap)",
        "death_02": "death frame 2 (wreckage with embers and smoke)",
    },
    "mechanism_switch": {
        "00": "off frame (lever up, crimson lamp)", "01": "on frame (lever down, signal lamp)",
    },
    "mechanism_plate": {
        "00": "raised frame (unpressed)", "01": "pressed frame (lamp lit)",
    },
    "mechanism_keg": {
        "00": "intact keg with fuse", "01": "lit fuse spark frame",
    },
    "mechanism_pylon": {
        "00": "idle frame (amber lamp)", "01": "alarm frame (crimson lamps and rays)",
    },
    "mechanism_core": {
        "00": "cold frame (dim steel orb)", "01": "warming frame (amber orb)",
        "02": "ready frame (white-hot orb, signal chevrons, halo)",
    },
    "mechanism_valve": {
        "00": "closed frame (vertical spokes, crimson lamp)",
        "01": "open frame (rotated spokes, signal lamp)",
    },
    "mechanism_gate": {
        "00": "closed frame (bars down, crimson lamp)",
        "01": "open frame (bars retracted, signal lamp)",
    },
    "mechanism_shutter": {
        "00": "closed frame (slats down, crimson lamp)",
        "01": "open frame (slats retracted, exposed interior, signal lamp)",
    },
    "mechanism_vent": {
        "00": "closed frame (grille shut)", "01": "telegraph frame (amber pressure glow)",
        "02": "active frame (ice-white steam plume)",
    },
    "mechanism_cache": {
        "00": "closed strongbox frame", "01": "open frame with treasure glint",
    },
    "fx_arcbolt": {"00": "bright arc burst", "01": "decayed arc trail"},
    "fx_mortar_shell": {"00": "shell in flight with smoke", "01": "shell rotation frame"},
    "fx_explosion": {
        "00": "flash burst", "01": "expanding fireball", "02": "crimson smoke ball",
        "03": "dissipating smoke with embers",
    },
    "fx_steam": {"00": "dense steam burst", "01": "dissipating steam"},
}
