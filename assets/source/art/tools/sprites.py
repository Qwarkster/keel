"""Original Redoubt sprite frames: enemies, weapons, items, pickups, FX.

Enemy archetypes (2): Tidewarden Sentinel (48x64) and Hollow Hound (48x48).
Weapons (2): Tidecaster and Breacher, 64x64 first-person frames.
Items are 32x32 two-frame pickups (`_00` idle, `_01` hover + glint).
Everything is drawn from scratch with the Redoubt 256 palette.
"""

from __future__ import annotations

import math

from artlib import (
    Canvas, WHITE, INK, CREAM, AMBER, RED, GREEN, STEEL, ramp, hash2, BAYER4, clamp,
    KEY_RAMP,
)

LIGHT = (-0.55, -0.75, 0.45)


def _spark_px(cv, x, y, rn="amber", core=True):
    cv.px(x, y, WHITE if core else ramp(rn, 14))
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        cv.px(x + ox, y + oy, ramp(rn, 11))
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        cv.px(x + ox, y + oy, ramp(rn, 7))


def _star_burst(cv, cx, cy, r_outer, r_inner, ramp_name, points=8, step_outer=8,
                step_mid=12, core=WHITE, jitter=None, seed=0):
    """Filled multi-point muzzle/spark burst."""
    poly = []
    n = points * 2
    for i in range(n):
        ang = (i / n) * math.tau - math.pi / 2
        r = r_outer if i % 2 == 0 else r_inner
        if jitter:
            r += (hash2(i, seed, 3) % (jitter * 2 + 1)) - jitter
        poly.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    cv.poly_fill(poly, ramp(ramp_name, step_outer))
    poly2 = []
    for i in range(n):
        ang = (i / n) * math.tau - math.pi / 2
        r = (r_outer * 0.68) if i % 2 == 0 else (r_inner * 0.7)
        poly2.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    cv.poly_fill(poly2, ramp(ramp_name, step_mid))
    if core is not None:
        cv.ellipse_fill(cx, cy, max(1.2, r_inner * 0.55), max(1.2, r_inner * 0.55), core)
        cv.ellipse_fill(cx, cy, max(0.9, r_inner * 0.3), max(0.9, r_inner * 0.3), ramp(ramp_name, 15))


def _smoke_puff(cv, cx, cy, rx, ry, seed=0, density=0.6):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            nx = (x - cx) / max(1.0, rx)
            ny = (y - cy) / max(1.0, ry)
            d = nx * nx + ny * ny
            if d < 1.0 and hash2(x, y, seed) / 255.0 < (1.0 - d) * density:
                cv.px(x, y, ramp("char", 3 + hash2(x, y, seed + 7) % 4))


# ===========================================================================
# Enemy 1: Tidewarden Sentinel (48x64)
# ===========================================================================

def _sentinel_standing(pose):
    body = Canvas(48, 64)
    bob = pose.get("bob", 0)
    lean = pose.get("lean", 0)
    hdx = pose.get("head_dx", 0)
    hdy = pose.get("head_dy", 0)
    optic = pose.get("optic", 10)
    leg_l_dx, leg_l_rise, leg_r_dx, leg_r_rise = pose.get("legs", (0, 0, 0, 0))
    arm_dx = pose.get("arm_dx", 0)
    arm_dy = pose.get("arm_dy", 0)
    weapon_raise = pose.get("weapon_raise", 0)
    crouch = pose.get("crouch", 0)

    bx = 24 + lean
    by = bob + crouch

    # tattered tabard behind the legs
    tab = [(17 + lean, 42 + by), (31 + lean, 42 + by), (34 + lean, 58 + by),
           (30 + lean, 55 + by), (27 + lean, 60 + by), (24 + lean, 56 + by),
           (21 + lean, 60 + by), (18 + lean, 55 + by), (14 + lean, 58 + by)]
    body.shaded_poly(tab, "deep", smin=1, smax=5, dither=False, bias=0.05)
    for x in (20 + lean, 24 + lean, 28 + lean):
        body.line(x, 44 + by, x - 1, 57 + by, ramp("deep", 1))
        body.line(x + 1, 45 + by, x + 1, 56 + by, ramp("verdigris", 4))

    # legs
    hip_l = (19 + lean, 43 + by)
    hip_r = (29 + lean, 43 + by)
    foot_l = (18 + leg_l_dx + lean, 57 + by - leg_l_rise)
    foot_r = (30 + leg_r_dx + lean, 57 + by - leg_r_rise)
    body.shaded_capsule(hip_l[0], hip_l[1], foot_l[0], foot_l[1], 5.0, 4.0, "steel",
                        smin=2, smax=9, dither=True, bias=-0.05)
    body.shaded_capsule(hip_r[0], hip_r[1], foot_r[0], foot_r[1], 5.0, 4.0, "steel",
                        smin=2, smax=9, dither=True, bias=-0.05)
    # knee plates
    for (hx_, hy_, fx_, fy_) in ((hip_l[0], hip_l[1], foot_l[0], foot_l[1]),
                                 (hip_r[0], hip_r[1], foot_r[0], foot_r[1])):
        kx = (hx_ + fx_) / 2.0
        ky = (hy_ + fy_) / 2.0
        body.shaded_ellipse(kx, ky, 3.6, 3.0, "steel", smin=3, smax=10, dither=False)
        body.ellipse_outline(kx, ky, 3.6, 3.0, ramp("steel", 1), thickness=1)
        body.px(kx - 1, ky - 1, ramp("steel", 12))
    # boots
    for (fx_, fy_, side) in ((foot_l[0], foot_l[1], -1), (foot_r[0], foot_r[1], 1)):
        body.shaded_ellipse(fx_, fy_ + 3, 5.5, 3.2, "steel", smin=2, smax=9, dither=False)
        body.hline(fx_ - 4, fx_ + 4, int(fy_ + 6), ramp("steel", 1))
        body.px(fx_ + side * 2, int(fy_ + 1), ramp("steel", 11))
        body.px(fx_ + side * 1, int(fy_ + 1), ramp("steel", 7))

    # torso cuirass
    torso = [(12 + bx - 24, 20 + by), (36 + bx - 24, 20 + by), (39 + bx - 24, 31 + by),
             (34 + bx - 24, 44 + by), (14 + bx - 24, 44 + by), (9 + bx - 24, 31 + by)]
    body.shaded_poly(torso, "steel", smin=2, smax=11, dither=True, bias=-0.02)
    body.line(12 + lean, 21 + by, 9 + lean, 31 + by, ramp("steel", 1))
    body.line(36 + lean, 21 + by, 39 + lean, 31 + by, ramp("steel", 2))
    # chest plate
    chest = [(17 + lean, 24 + by), (31 + lean, 24 + by), (33 + lean, 34 + by),
             (24 + lean, 42 + by), (15 + lean, 34 + by)]
    body.shaded_poly(chest, "verdigris", smin=2, smax=8, dither=True, bias=0.0)
    body.line(17 + lean, 24 + by, 15 + lean, 34 + by, ramp("verdigris", 5))
    body.line(31 + lean, 24 + by, 33 + lean, 34 + by, ramp("verdigris", 1))
    body.line(15 + lean, 34 + by, 24 + lean, 42 + by, ramp("verdigris", 1))
    body.line(33 + lean, 34 + by, 24 + lean, 42 + by, ramp("verdigris", 1))
    # chest chevron emblem (amber wave beacon)
    for i in range(5):
        body.px(24 + lean - i, 29 + by + i, ramp("amber", 12))
        body.px(24 + lean - i, 30 + by + i, ramp("amber", 8))
        body.px(24 + lean + i, 29 + by + i, ramp("amber", 12))
        body.px(24 + lean + i, 30 + by + i, ramp("amber", 8))
    for i in range(3):
        body.px(24 + lean - i, 34 + by + i, ramp("amber", 10))
        body.px(24 + lean + i, 34 + by + i, ramp("amber", 10))
    # waist / belt
    body.rect(15 + lean, 42 + by, 33 + lean, 46 + by, ramp("leather", 3))
    body.hline(15 + lean, 33 + lean, 42 + by, ramp("leather", 6))
    body.hline(15 + lean, 33 + lean, 46 + by, ramp("leather", 1))
    body.rect(21 + lean, 41 + by, 27 + lean, 47 + by, ramp("steel", 5))
    body.frame(21 + lean, 41 + by, 27 + lean, 47 + by, ramp("steel", 9))
    body.rect(23 + lean, 43 + by, 25 + lean, 45 + by, ramp("amber", 10))
    body.px(23 + lean, 43 + by, ray_hi := ramp("amber", 14))

    # pauldrons
    for (px_, py_, side) in ((11 + lean, 23 + by, -1), (37 + lean, 23 + by, 1)):
        body.shaded_ellipse(px_, py_, 6.6, 5.8, "steel", smin=2, smax=12, dither=True)
        # verdigris lower rim
        for ang in range(10, 171, 12):
            a = math.radians(ang)
            body.px(px_ + math.cos(a) * 6.0, py_ + math.sin(a) * 5.2, ramp("verdigris", 5))
        body.px(px_ - 2 * side, py_ - 2, ramp("steel", 12))
        body.px(px_ + 2 * side, py_ + 2, ramp("steel", 12))
        # chevron notch on the outer edge
        body.px(px_ + side * 4, py_, ramp("amber", 9))

    # arms
    la0 = (12 + lean, 27 + by)
    la1 = (10 + lean + arm_dx, 37 + by + arm_dy)
    la2 = (19 + lean + arm_dx, 38 + by + arm_dy)
    ra0 = (36 + lean, 27 + by)
    ra1 = (38 + lean + arm_dx, 37 + by + arm_dy)
    ra2 = (29 + lean + arm_dx, 38 + by + arm_dy)
    for (p0, p1, p2) in ((la0, la1, la2), (ra0, ra1, ra2)):
        body.shaded_capsule(p0[0], p0[1], p1[0], p1[1], 3.8, 3.2, "steel",
                            smin=2, smax=8, dither=True, bias=-0.05)
        body.shaded_capsule(p1[0], p1[1], p2[0], p2[1], 3.2, 2.6, "steel",
                            smin=2, smax=9, dither=True, bias=-0.02)
        body.shaded_ellipse(p2[0], p2[1], 3.0, 2.6, "leather", smin=2, smax=8, dither=False)
        body.px(p2[0] - 1, p2[1] - 1, ramp("steel", 10))
        body.px(p2[0] + 1, p2[1] - 1, ramp("steel", 7))

    # weapon (front-facing rivet projector) on chest
    wcx = 24 + lean
    wcy = 35 + by - weapon_raise
    body.shaded_ellipse(wcx, wcy + 2, 9.0, 5.0, "rust", smin=2, smax=8, dither=True)
    body.rect(wcx - 8, wcy - 2, wcx + 8, wcy + 5, ramp("rust", 4))
    body.hline(wcx - 7, wcx + 7, wcy - 2, ramp("rust", 8))
    body.hline(wcx - 7, wcx + 7, wcy + 5, ramp("rust", 1))
    for rx in (-6, 6):
        body.px(wcx + rx, wcy, ramp("steel", 11))
        body.px(wcx + rx, wcy + 1, ramp("steel", 4))
    # muzzle ring
    body.shaded_ellipse(wcx, wcy, 4.6, 4.0, "steel", smin=2, smax=11, dither=False)
    body.ellipse_outline(wcx, wcy, 4.6, 4.0, ramp("steel", 1), thickness=1)
    body.shaded_ellipse(wcx, wcy, 2.6, 2.3, "char", smin=0, smax=3, dither=False)
    # charge indicator
    if pose.get("muzzle_glow", 0) > 0:
        g = pose.get("muzzle_glow", 8)
        body.ellipse_fill(wcx, wcy, 2.0, 1.8, ramp("amber", g))
        body.px(wcx, wcy, WHITE if g > 11 else ramp("amber", 15))
    else:
        body.px(wcx, wcy, ramp("amber", 4))

    # head
    hcx = bx + hdx
    hcy = 15 + by + hdy
    # helmet crest ring
    body.shaded_ellipse(hcx, hcy, 8.0, 7.6, "steel", smin=2, smax=13, dither=True)
    body.ellipse_outline(hcx, hcy, 8.0, 7.6, ramp("steel", 1), thickness=1)
    # crest fin
    body.poly_fill([(hcx, hcy - 12), (hcx + 3, hcy - 7), (hcx - 3, hcy - 7)], ramp("steel", 8))
    body.line(hcx, hcy - 11, hcx + 2, hcy - 7, ramp("steel", 12))
    body.px(hcx, hcy - 10, ramp("amber", 12))
    body.px(hcx, hcy - 9, ramp("amber", 8))
    # side ear discs
    for side in (-1, 1):
        ex = hcx + side * 7
        body.shaded_ellipse(ex, hcy + 1, 2.4, 2.8, "steel", smin=2, smax=8, dither=False)
        body.px(ex - 0, hcy + 1, ramp("verdigris", 5))
    # faceplate / visor
    body.rect(hcx - 6, hcy - 2, hcx + 6, hcy + 5, ramp("steel", 2))
    body.hline(hcx - 6, hcx + 6, hcy - 2, ramp("steel", 1))
    body.hline(hcx - 5, hcx + 5, hcy + 5, ramp("steel", 1))
    # visor slit
    if optic > 0:
        body.hline(hcx - 5, hcx + 5, hcy, ramp("amber", max(4, min(12, optic))))
        body.hline(hcx - 4, hcx + 4, hcy + 1, ramp("amber", max(5, min(14, optic + 1))))
        body.hline(hcx - 2, hcx + 2, hcy, ramp("amber", min(15, optic + 3)))
        if optic >= 12:
            body.hline(hcx - 1, hcx + 1, hcy, WHITE)
    else:
        body.hline(hcx - 5, hcx + 5, hcy, ramp("steel", 1))
        body.hline(hcx - 4, hcx + 4, hcy + 1, ramp("steel", 2))
        body.px(hcx + 2, hcy, ramp("amber", 3))
    # jaw grille
    for gx in range(-3, 4, 2):
        body.vline(hcx + gx, hcy + 3, hcy + 4, ramp("steel", 1 if optic == 0 else 4))

    return body, (hcx, hcy, optic)


def sentinel_frame(kind):
    if kind in ("death_01", "death_02"):
        return _sentinel_death_heap(kind)
    poses = {
        "idle_00": dict(bob=0, optic=10),
        "idle_01": dict(bob=1, optic=9),
        "walk_00": dict(bob=0, lean=1, legs=(-2, 3, 2, 0), arm_dx=0, arm_dy=1, optic=9, head_dx=1),
        "walk_01": dict(bob=-1, lean=-1, legs=(2, 0, -2, 3), arm_dx=0, arm_dy=0, optic=9, head_dx=-1),
        "alert_00": dict(bob=-1, optic=15, head_dy=-1, weapon_raise=1, muzzle_glow=3, arm_dy=-1),
        "attack_00": dict(bob=1, optic=14, weapon_raise=2, muzzle_glow=8, arm_dy=-2, arm_dx=0, crouch=0),
        "attack_01": dict(bob=2, lean=-2, optic=15, weapon_raise=2, muzzle_glow=13, arm_dy=-1, arm_dx=-1),
        "hurt_00": dict(bob=0, lean=-2, optic=6, head_dx=-1, head_dy=1, arm_dx=-1, arm_dy=2, legs=(1, 0, -1, 0)),
        "death_00": dict(bob=0, crouch=7, optic=4, lean=1, legs=(2, 2, -2, 2), weapon_raise=-5, arm_dy=5),
    }
    if kind == "death_00":
        return _sentinel_death_00()
    pose = poses[kind]
    body, (hcx, hcy, optic) = _sentinel_standing(pose)
    body.outline(INK)
    out = Canvas(48, 64)
    out.blit(body, 0, 0)

    # optic bloom (drawn after outline so it glows)
    if optic > 0:
        glow = 1 if optic < 12 else 2
        out.px(hcx - 6, hcy, ramp("amber", max(3, optic - 4)))
        out.px(hcx + 6, hcy, ramp("amber", max(3, optic - 4)))
        out.px(hcx, hcy - 1, ramp("amber", max(3, optic - 2)))
        if glow > 1:
            out.px(hcx - 7, hcy, ramp("amber", 5))
            out.px(hcx + 7, hcy, ramp("amber", 5))
            out.px(hcx - 1, hcy - 2, ramp("amber", 7))
            out.px(hcx + 1, hcy - 2, ramp("amber", 7))

    if kind == "alert_00":
        for (sx, sy) in ((hcx - 10, hcy - 8), (hcx + 10, hcy - 8), (hcx, hcy - 15)):
            _spark_px(out, sx, sy, "amber")
    if kind == "hurt_00":
        for (sx, sy) in ((16, 27), (29, 23), (33, 33), (13, 35)):
            out.px(sx, sy, ramp("crimson", 9))
            out.px(sx - 1, sy, ramp("crimson", 6))
            out.px(sx, sy - 1, WHITE)
    if kind == "attack_01":
        _star_burst(out, 24 + pose.get("lean", 0), 35 + pose.get("bob", 0) - pose.get("weapon_raise", 0),
                    13, 5, "amber", points=8, step_outer=8, step_mid=12, jitter=2, seed=5)
        for (sx, sy) in ((12, 22), (36, 20), (8, 36), (41, 35), (20, 12), (30, 12)):
            out.px(sx, sy, ramp("amber", 10))
            out.px(sx + 1, sy, ramp("amber", 6))
        _smoke_puff(out, 18, 22, 6, 4, seed=31, density=0.5)
        _smoke_puff(out, 31, 20, 6, 4, seed=37, density=0.45)
    if kind == "attack_00":
        # small charge glint around muzzle
        for i in range(0, 360, 45):
            a = math.radians(i)
            out.px(int(round(24 + math.cos(a) * 7)), int(round(35 - 2 + math.sin(a) * 6)), ramp("amber", 6))
    return out


def _sentinel_death_00():
    body = Canvas(48, 64)
    lean = 1
    # collapsed legs folded under
    body.shaded_ellipse(16, 59, 7, 4, "steel", smin=2, smax=8, dither=False)
    body.shaded_ellipse(32, 59, 7, 4, "steel", smin=2, smax=8, dither=False)
    body.shaded_ellipse(17, 54, 5, 4, "steel", smin=2, smax=8, dither=False)
    body.shaded_ellipse(31, 54, 5, 4, "steel", smin=2, smax=8, dither=False)
    # slumped tabard
    body.shaded_poly([(12, 54), (36, 54), (34, 62), (28, 60), (24, 63), (20, 60), (14, 62)],
                     "deep", smin=1, smax=4, dither=False)
    # torso tilted and low
    torso = [(13, 34), (35, 32), (38, 44), (33, 55), (14, 55), (9, 44)]
    body.shaded_poly(torso, "steel", smin=2, smax=10, dither=True, bias=-0.05)
    chest = [(18, 38), (31, 37), (33, 46), (24, 53), (16, 46)]
    body.shaded_poly(chest, "verdigris", smin=2, smax=7, dither=True)
    for i in range(4):
        body.px(24 - i, 43 + i, ramp("amber", 10))
        body.px(24 + i, 43 + i, ramp("amber", 10))
    # belt
    body.rect(15, 52, 33, 55, ramp("leather", 2))
    body.rect(22, 51, 26, 56, ramp("steel", 4))
    # shattered shoulder + arms hanging
    body.shaded_ellipse(10, 36, 6, 5, "steel", smin=2, smax=9)
    body.shaded_capsule(36, 38, 40, 52, 3.4, 2.6, "steel", smin=2, smax=7)
    body.shaded_capsule(12, 40, 8, 53, 3.4, 2.6, "steel", smin=2, smax=7)
    body.shaded_ellipse(40, 54, 3, 2.6, "leather", smin=2, smax=7, dither=False)
    body.shaded_ellipse(8, 55, 3, 2.6, "leather", smin=2, smax=7, dither=False)
    # head lolling forward
    hcx, hcy = 24, 27
    body.shaded_ellipse(hcx, hcy, 7.5, 7.0, "steel", smin=2, smax=11)
    body.ellipse_outline(hcx, hcy, 7.5, 7.0, ramp("steel", 1), thickness=1)
    body.rect(hcx - 6, hcy - 1, hcx + 6, hcy + 5, ramp("steel", 2))
    body.hline(hcx - 5, hcx + 5, hcy + 1, ramp("amber", 4))
    body.px(hcx + 3, hcy + 1, ramp("amber", 3))
    for gx in range(-3, 4, 2):
        body.vline(hcx + gx, hcy + 3, hcy + 4, ramp("steel", 1))
    # dropped weapon
    body.rect(35, 57, 45, 61, ramp("rust", 3))
    body.hline(35, 45, 57, ramp("rust", 7))
    body.ellipse_fill(40, 58, 2, 2, ramp("steel", 3))
    body.px(40, 58, ramp("amber", 4))
    body.outline(INK)
    out = Canvas(48, 64)
    out.blit(body, 0, 0)
    for (sx, sy, rn) in ((14, 27, "crimson"), (12, 29, "crimson"), (34, 22, "amber"),
                         (36, 25, "amber"), (9, 45, "crimson"), (30, 49, "amber")):
        out.px(sx, sy, ramp(rn, 10))
        out.px(sx + 1, sy, ramp(rn, 6))
    _smoke_puff(out, 36, 56, 5, 3, seed=81, density=0.45)
    return out


def _sentinel_death_heap(kind):
    body = Canvas(48, 64)
    if kind == "death_01":
        # falling forward, body flat across the bottom
        body.shaded_ellipse(25, 53, 15, 7, "steel", smin=2, smax=9, dither=True)
        body.shaded_poly([(16, 48), (37, 50), (41, 57), (28, 60), (14, 59)], "steel",
                         smin=2, smax=9, dither=True)
        body.shaded_poly([(22, 49), (33, 50), (33, 57), (24, 59), (19, 54)], "verdigris",
                         smin=2, smax=6, dither=True)
        # chipped chest chevron
        for i in range(4):
            body.px(26 - i, 52 + i, ramp("amber", 9))
            body.px(27 + i, 52 + i, ramp("amber", 9))
        # helmet on its side
        hcx, hcy = 12, 53
        body.shaded_ellipse(hcx, hcy, 7.5, 6.5, "steel", smin=2, smax=10)
        body.ellipse_outline(hcx, hcy, 7.5, 6.5, ramp("steel", 1), thickness=1)
        body.rect(hcx - 5, hcy - 1, hcx + 5, hcy + 4, ramp("steel", 2))
        body.hline(hcx - 4, hcx + 4, hcy + 1, ramp("amber", 3))
        for gx in range(-3, 4, 2):
            body.vline(hcx + gx, hcy + 3, hcy + 4, ramp("steel", 1))
        # sprawled limbs
        body.shaded_capsule(36, 53, 43, 60, 3.6, 2.6, "steel", smin=2, smax=8)
        body.shaded_capsule(20, 57, 12, 61, 3.6, 2.6, "steel", smin=2, smax=8)
        body.shaded_ellipse(44, 61, 3.2, 2.4, "leather", smin=2, smax=7, dither=False)
        body.shaded_ellipse(11, 61, 3.2, 2.4, "leather", smin=2, smax=7, dither=False)
        # dropped weapon
        body.rect(30, 60, 42, 63, ramp("rust", 3))
        body.hline(30, 42, 60, ramp("rust", 6))
        body.ellipse_fill(36, 61, 2, 1.5, ramp("steel", 4))
        # tattered tabard
        body.shaded_poly([(14, 58), (24, 60), (30, 63), (18, 63)], "deep", smin=1, smax=4, dither=False)
        body.outline(INK)
        out = Canvas(48, 64)
        out.blit(body, 0, 0)
        for (sx, sy, rn) in ((18, 47, "amber"), (20, 45, "crimson"), (39, 47, "amber"), (8, 50, "crimson")):
            out.px(sx, sy, ramp(rn, 10))
            out.px(sx + 1, sy, ramp(rn, 5))
        _smoke_puff(out, 34, 59, 6, 3, seed=97, density=0.4)
        return out

    # death_02: final wreckage pile with embers
    body.shaded_ellipse(24, 59, 18, 4.5, "steel", smin=1, smax=7, dither=True)
    body.shaded_ellipse(17, 57, 8, 3.5, "verdigris", smin=1, smax=5, dither=True)
    body.shaded_ellipse(31, 56, 9, 4.0, "steel", smin=2, smax=8, dither=True)
    # detached helmet
    body.shaded_ellipse(11, 57, 6, 4, "steel", smin=2, smax=9, dither=False)
    body.ellipse_outline(11, 57, 6, 4, ramp("steel", 1), thickness=1)
    body.rect(8, 57, 14, 59, ramp("steel", 2))
    body.hline(9, 13, 58, ramp("steel", 1))
    # broken plates
    body.poly_fill([(28, 62), (36, 59), (39, 62), (33, 64)], ramp("steel", 4))
    body.poly_fill([(36, 48), (42, 51), (39, 53), (34, 51)], ramp("verdigris", 4))
    body.hline(36, 41, 48, ramp("verdigris", 7))
    body.rect(39, 55, 44, 58, ramp("rust", 3))
    body.hline(39, 44, 55, ramp("rust", 6))
    body.px(40, 56, ramp("steel", 9))
    # tatters
    body.shaded_poly([(14, 60), (26, 61), (23, 63), (10, 63)], "deep", smin=1, smax=3, dither=False)
    body.ellipse_fill(22, 63, 8, 1.6, ramp("char", 1))
    body.outline(INK)
    out = Canvas(48, 64)
    out.blit(body, 0, 0)
    # embers + dust
    for (sx, sy, rn, core) in ((18, 54, "amber", True), (26, 57, "amber", False),
                               (34, 60, "crimson", False), (9, 60, "amber", False)):
        out.px(sx, sy, WHITE if core else ramp(rn, 11))
        out.px(sx - 1, sy, ramp(rn, 7))
        out.px(sx + 1, sy, ramp(rn, 6))
    _smoke_puff(out, 26, 54, 8, 4, seed=113, density=0.35)
    _smoke_puff(out, 40, 60, 5, 3, seed=117, density=0.3)
    return out


# ===========================================================================
# Enemy 2: Hollow Hound (48x48)
# ===========================================================================

def _hound_standing(pose):
    body = Canvas(48, 48)
    bdx = pose.get("body_dx", 0)
    bdy = pose.get("body_dy", 0)
    hdx = pose.get("head_dx", 0)
    hdy = pose.get("head_dy", 0)
    jaw = pose.get("jaw", 0)
    ears = pose.get("ears", 0)
    eye = pose.get("eye", 10)
    feet = pose.get("feet", [(0, 0), (0, 0), (0, 0), (0, 0)])
    tail_dx = pose.get("tail_dx", 0)
    tail_dy = pose.get("tail_dy", 0)
    ruff = pose.get("ruff", 0)

    cx = 26 + bdx
    cy = 26 + bdy

    # tail
    body.shaded_capsule(37 + bdx, 24 + bdy, 43 + bdx + tail_dx, 14 + bdy + tail_dy,
                        2.6, 1.4, "rust", smin=2, smax=8, dither=True)
    body.shaded_ellipse(44 + bdx + tail_dx, 12 + bdy + tail_dy, 2.4, 2.0, "rust",
                        smin=2, smax=7, dither=False)

    # far legs (hind-far, front-far)
    for idx, (lx, ly, fx, fy, rn, bias) in enumerate((
        (33, 30, 36, 42, "rust", -0.12),
        (21, 31, 20, 42, "rust", -0.10),
    )):
        dxf, rise = feet[idx]
        body.shaded_capsule(lx + bdx, ly + bdy, fx + bdx + dxf, fy + bdy - rise,
                            3.2, 2.2, rn, smin=2, smax=7, dither=True, bias=bias)
        body.shaded_ellipse(fx + bdx + dxf, fy + bdy - rise + 2, 3.2, 2.2, "char",
                            smin=1, smax=6, dither=False, bias=-0.1)

    # body
    body.shaded_ellipse(cx, cy, 12.8, 8.8, "rust", smin=2, smax=9, dither=True, bias=-0.06)
    # belly
    body.shaded_ellipse(cx - 1, cy + 4, 8.5, 3.5, "leather", smin=1, smax=5, dither=True, bias=-0.08)
    # armoured spine plates
    for (px_, py_, rx_, ry_) in ((20 + bdx, 18 + bdy, 5.2, 3.0), (28 + bdx, 17 + bdy, 5.4, 3.2),
                                 (35 + bdx, 20 + bdy, 4.8, 2.8)):
        body.shaded_ellipse(px_, py_, rx_, ry_, "steel", smin=2, smax=9, dither=True)
        body.ellipse_outline(px_, py_, rx_, ry_, ramp("steel", 1), thickness=1)
        body.px(px_ - 2, py_ - 1, ramp("steel", 11))
        body.px(px_ + 1, py_ - 1, ramp("verdigris", 6))
    # rib stripes on the flank
    for k in range(3):
        x0 = 24 + k * 5 + bdx
        body.line(x0, 23 + bdy, x0 - 2, 31 + bdy, ramp("rust", 1))
        body.line(x0 + 1, 23 + bdy, x0 - 1, 31 + bdy, ramp("rust", 5))

    # near legs (hind-near, front-near)
    for idx, (lx, ly, fx, fy, bias) in enumerate((
        (30, 31, 30, 42, 0.0),
        (25, 32, 25, 42, 0.02),
    ), start=2):
        dxf, rise = feet[idx]
        body.shaded_capsule(lx + bdx, ly + bdy, fx + bdx + dxf, fy + bdy - rise,
                            3.4, 2.3, "rust", smin=2, smax=8, dither=True, bias=bias)
        # paw
        body.shaded_ellipse(fx + bdx + dxf, fy + bdy - rise + 2, 3.4, 2.3, "char",
                            smin=2, smax=8, dither=False, bias=0.02)
        body.px(fx + bdx + dxf - 2, fy + bdy - rise + 3, ramp("bone", 12))
        body.px(fx + bdx + dxf + 1, fy + bdy - rise + 3, ramp("bone", 10))

    # neck + spiked ruff
    body.shaded_capsule(19 + bdx, 23 + bdy, 13 + bdx + hdx, 21 + bdy + hdy,
                        5.4, 4.6, "rust", smin=2, smax=8, dither=True, bias=-0.02)
    for i, (sx, sy, dx) in enumerate(((17, 16, 2), (21, 14, 2), (25, 14, 1))):
        base_x = sx + bdx
        base_y = sy + bdy + (0 if not ruff else -1)
        tip_y = base_y - (6 if ruff else 4)
        body.poly_fill([(base_x - 2, base_y), (base_x + 2, base_y), (base_x + dx, tip_y)],
                       ramp("steel", 6 if i else 8))
        body.line(base_x, base_y, base_x + dx, tip_y + 1, ramp("steel", 11))
        body.px(base_x + dx, tip_y, ramp("verdigris", 7))
    # collar with amber tag
    body.line(19 + bdx, 19 + bdy, 17 + bdx, 27 + bdy, ramp("steel", 2))
    body.line(20 + bdx, 19 + bdy, 18 + bdx, 27 + bdy, ramp("steel", 7))
    body.line(21 + bdx, 19 + bdy, 19 + bdx, 27 + bdy, ramp("steel", 3))
    tag_x, tag_y = 19 + bdx, 27 + bdy
    body.poly_fill([(tag_x, tag_y - 2), (tag_x + 2, tag_y), (tag_x, tag_y + 2), (tag_x - 2, tag_y)],
                   ramp("amber", 10))
    body.px(tag_x - 1, tag_y - 1, ramp("amber", 14))

    # ears
    if ears == 0:
        ear_l = [(8, 16), (12, 15), (7, 9)]
        ear_r = [(15, 15), (19, 17), (18, 9)]
    elif ears == 1:
        ear_l = [(8, 16), (12, 15), (7, 5)]
        ear_r = [(15, 15), (19, 17), (19, 5)]
    else:
        ear_l = [(9, 15), (13, 16), (14, 10)]
        ear_r = [(16, 15), (20, 16), (23, 10)]
    for e in (ear_l, ear_r):
        pts = [(px + bdx + hdx, py + bdy + hdy) for px, py in e]
        body.poly_fill(pts, ramp("rust", 3))
        body.line(pts[0][0], pts[0][1], pts[2][0], pts[2][1], ramp("rust", 7))
        body.line(pts[1][0], pts[1][1], pts[2][0], pts[2][1], ramp("rust", 1))
        body.px(pts[2][0], pts[2][1], ramp("crimson", 5))

    # head
    hcx = 11 + bdx + hdx
    hcy = 21 + bdy + hdy
    body.shaded_ellipse(hcx, hcy, 6.8, 6.2, "rust", smin=3, smax=11, dither=True)
    body.ellipse_outline(hcx, hcy, 6.8, 6.2, ramp("rust", 1), thickness=1)
    # brow
    body.line(hcx - 5, hcy - 3, hcx + 4, hcy - 4, ramp("rust", 1))
    # snout
    body.shaded_capsule(hcx - 2, hcy + 2, hcx - 8, hcy + 4, 3.4, 2.4, "rust",
                        smin=2, smax=10, dither=True, bias=-0.03)
    body.ellipse_fill(hcx - 9, hcy + 3, 1.6, 1.3, ramp("char", 1))
    body.px(hcx - 10, hcy + 2, WHITE)
    # mouth / jaw
    jaw_drop = (0, 2, 4, 6)[min(3, jaw)]
    if jaw == 0:
        body.line(hcx - 8, hcy + 6, hcx + 1, hcy + 6, ramp("rust", 1))
        body.line(hcx - 7, hcy + 5, hcx, hcy + 5, ramp("rust", 7))
    else:
        body.poly_fill([(hcx - 8, hcy + 5), (hcx + 1, hcy + 5),
                        (hcx - 1, hcy + 6 + jaw_drop), (hcx - 7, hcy + 6 + jaw_drop)],
                       ramp("crimson", 1))
        body.shaded_capsule(hcx - 1, hcy + 6, hcx - 7, hcy + 4 + jaw_drop, 2.2, 1.6,
                            "rust", smin=2, smax=8, dither=False)
        body.line(hcx - 8, hcy + 5 + jaw_drop, hcx - 1, hcy + 5 + jaw_drop, ramp("rust", 1))
        # fangs
        for (fx, fy, fh) in ((hcx - 7, hcy + 5, 2), (hcx - 4, hcy + 5, 3), (hcx - 1, hcy + 5, 2)):
            body.vline(fx, fy, fy + fh, ramp("bone", 14))
            body.px(fx, fy + fh + 1, ramp("bone", 9))
            if jaw_drop >= 4:
                body.vline(fx, hcy + 5 + jaw_drop - 2, hcy + 5 + jaw_drop - 1, ramp("bone", 12))
    # eyes (two glowing signal dots, shape-coded as hound)
    if eye > 0:
        for (ex, ey, r) in ((hcx - 3, hcy - 2, 2), (hcx + 3, hcy - 2, 2)):
            body.ellipse_fill(ex, ey, r, r, ramp("signal", min(11, eye)))
            body.px(ex, ey, WHITE if eye >= 10 else ramp("signal", 13))
    else:
        body.ellipse_fill(hcx - 3, hcy - 2, 2, 2, ramp("rust", 1))
        body.ellipse_fill(hcx + 3, hcy - 2, 2, 2, ramp("rust", 1))

    return body, (hcx, hcy, eye)


def _hound_dead(which):
    body = Canvas(48, 48)
    if which == 1:
        # lying on its side
        body.shaded_ellipse(25, 38, 15.5, 5.6, "rust", smin=2, smax=8, dither=True, bias=-0.04)
        body.shaded_ellipse(23, 41, 10, 2.6, "leather", smin=1, smax=4, dither=True, bias=-0.08)
        for (px_, py_, rx_, ry_) in ((20, 33, 5, 2.6), (28, 32, 5, 2.8), (35, 34, 4.5, 2.4)):
            body.shaded_ellipse(px_, py_, rx_, ry_, "steel", smin=2, smax=8, dither=True)
            body.px(px_ - 1, py_ - 1, ramp("steel", 10))
        # head flat on the ground, jaw slack
        hcx, hcy = 8, 38
        body.shaded_ellipse(hcx, hcy, 6.5, 5.4, "rust", smin=2, smax=9, dither=True)
        body.ellipse_outline(hcx, hcy, 6.5, 5.4, ramp("rust", 1), thickness=1)
        body.shaded_capsule(hcx - 2, hcy + 3, hcx - 7, hcy + 5, 3.0, 2.2, "rust", smin=2, smax=8, dither=False)
        body.line(hcx - 7, hcy + 6, hcx - 1, hcy + 6, ramp("crimson", 2))
        body.px(hcx - 6, hcy + 5, ramp("bone", 13))
        body.px(hcx - 3, hcy + 5, ramp("bone", 11))
        body.ellipse_fill(hcx - 2, hcy - 1, 1.6, 1.4, ramp("rust", 1))
        # ears flat
        body.poly_fill([(7, 34), (11, 34), (12, 30)], ramp("rust", 3))
        body.poly_fill([(13, 34), (17, 35), (18, 31)], ramp("rust", 3))
        # legs sticking out
        for (x0, y0, x1, y1) in ((16, 38, 10, 43), (22, 39, 18, 45), (31, 39, 34, 45), (37, 37, 42, 42)):
            body.shaded_capsule(x0, y0, x1, y1, 3.0, 2.0, "rust", smin=2, smax=7, dither=True, bias=-0.08)
            body.shaded_ellipse(x1, y1 + 1, 2.8, 2.0, "char", smin=1, smax=6, dither=False)
        # tail
        body.shaded_capsule(40, 36, 45, 41, 2.4, 1.5, "rust", smin=2, smax=6, dither=True)
        body.outline(INK)
        out = Canvas(48, 48)
        out.blit(body, 0, 0)
        for (sx, sy, rn) in ((26, 31, "crimson"), (28, 33, "crimson"), (38, 30, "amber"), (6, 41, "crimson")):
            out.px(sx, sy, ramp(rn, 10))
            out.px(sx + 1, sy, ramp(rn, 5))
        _smoke_puff(out, 30, 44, 6, 2.5, seed=141, density=0.35)
        return out
    # wreckage / carcass after the death animation
    body.shaded_ellipse(24, 42, 17, 4.4, "rust", smin=1, smax=6, dither=True, bias=-0.05)
    body.shaded_ellipse(21, 44, 10, 2.4, "leather", smin=1, smax=3, dither=True)
    body.shaded_ellipse(15, 39, 6, 3, "steel", smin=2, smax=7, dither=True)
    body.shaded_ellipse(28, 38, 5.4, 2.8, "steel", smin=2, smax=8, dither=True)
    body.poly_fill([(33, 40), (38, 37), (41, 41), (36, 43)], ramp("steel", 4))
    body.line(33, 40, 38, 37, ramp("steel", 8))
    # limp tail
    body.shaded_capsule(40, 42, 46, 45, 2.2, 1.3, "rust", smin=1, smax=5, dither=True)
    # skull fragment
    body.shaded_ellipse(10, 42, 5.5, 3.8, "rust", smin=2, smax=8, dither=True)
    body.ellipse_outline(10, 42, 5.5, 3.8, ramp("rust", 1), thickness=1)
    body.ellipse_fill(9, 41, 1.4, 1.2, ramp("rust", 1))
    body.px(8, 43, ramp("bone", 12))
    body.ellipse_fill(23, 46, 11, 1.4, ramp("char", 1))
    body.outline(INK)
    out = Canvas(48, 48)
    out.blit(body, 0, 0)
    for (sx, sy, rn) in ((20, 38, "amber"), (24, 39, "amber"), (32, 42, "crimson"), (12, 40, "amber")):
        out.px(sx, sy, WHITE if rn == "amber" else ramp(rn, 9))
        out.px(sx - 1, sy, ramp(rn, 7))
    _smoke_puff(out, 26, 37, 7, 3, seed=151, density=0.3)
    return out


def hound_frame(kind):
    if kind == "death_01":
        return _hound_dead(1)
    if kind == "death_02":
        return _hound_dead(2)
    poses = {
        "idle_00": dict(),
        "walk_00": dict(body_dy=-1, tail_dx=1, tail_dy=-1,
                        feet=[(-2, 0), (2, 1), (2, 0), (-2, 1)]),
        "walk_01": dict(body_dy=0, tail_dx=-1, tail_dy=1,
                        feet=[(2, 1), (-2, 0), (-2, 1), (2, 0)]),
        "alert_00": dict(body_dy=1, head_dy=-2, jaw=1, ears=1, eye=15, ruff=1, tail_dx=1, tail_dy=-2),
        "attack_00": dict(body_dx=-3, body_dy=2, head_dx=-3, head_dy=1, jaw=3, ears=2, eye=15,
                          ruff=1, tail_dx=-2, tail_dy=-1,
                          feet=[(-4, 0), (-1, 0), (0, 0), (-4, 0)]),
        "attack_01": dict(body_dx=-1, body_dy=1, head_dx=-1, jaw=1, ears=2, eye=15, ruff=1,
                          tail_dx=-1, tail_dy=-1,
                          feet=[(-3, 0), (0, 0), (0, 0), (-3, 0)]),
        "hurt_00": dict(body_dx=2, body_dy=-1, head_dx=2, head_dy=-1, jaw=2, ears=2, eye=6,
                        feet=[(1, 0), (1, 0), (1, 0), (1, 0)]),
        "death_00": dict(body_dy=7, head_dy=8, head_dx=-1, jaw=2, ears=2, eye=4, ruff=0,
                         tail_dx=3, tail_dy=6,
                         feet=[(2, 0), (2, 0), (2, 0), (2, 0)]),
    }
    pose = poses[kind]
    body, (hcx, hcy, eye) = _hound_standing(pose)
    body.outline(INK)
    out = Canvas(48, 48)
    out.blit(body, 0, 0)
    # eye glow after outline
    if eye > 0:
        for (ex, ey) in ((hcx - 3, hcy - 2), (hcx + 3, hcy - 2)):
            out.px(ex - 2, ey, ramp("signal", max(3, min(9, eye - 3))))
            out.px(ex + 2, ey, ramp("signal", max(3, min(9, eye - 3))))
            out.px(ex, ey - 2, ramp("signal", max(3, min(9, eye - 4))))
            if eye >= 12:
                out.px(ex, ey - 1, ramp("signal", 13))
    if kind == "alert_00":
        for (sx, sy) in ((hcx - 9, hcy - 8), (hcx + 9, hcy - 8), (hcx, hcy - 11)):
            _spark_px(out, sx, sy, "signal")
    if kind == "hurt_00":
        for (sx, sy) in ((28, 22), (31, 25), (22, 20), (38, 26)):
            out.px(sx, sy, ramp("crimson", 9))
            out.px(sx - 1, sy, ramp("crimson", 6))
            out.px(sx, sy - 1, WHITE)
    if kind == "attack_01":
        # bite impact spark at the jaws
        bx_, by_ = hcx - 5, hcy + 5
        _star_burst(out, bx_, by_, 5.5, 2.0, "crimson", points=6, step_outer=8, step_mid=11,
                    core=WHITE, jitter=1, seed=7)
        out.px(bx_ - 6, by_, WHITE)
        out.px(bx_ + 6, by_, ramp("crimson", 10))
    if kind == "death_00":
        for (sx, sy, rn) in ((18, 34, "crimson"), (20, 36, "crimson"), (32, 33, "amber"), (10, 39, "amber")):
            out.px(sx, sy, ramp(rn, 10))
            out.px(sx + 1, sy, ramp(rn, 5))
    return out


# ===========================================================================
# First-person weapons (64x64)
# ===========================================================================

def _hands(cv, left=True, wood=False):
    if left:
        cv.shaded_capsule(6, 63, 19, 51, 6.5, 4.8, "leather", smin=2, smax=9, dither=True, bias=-0.04)
        cv.shaded_capsule(12, 57, 19, 53, 3.6, 2.8, "leather", smin=2, smax=8, dither=False)
        cv.shaded_ellipse(22, 50, 4.4, 3.4, "steel", smin=2, smax=9, dither=False)
    else:
        cv.shaded_capsule(58, 63, 45, 51, 6.5, 4.8, "leather", smin=2, smax=9, dither=True, bias=-0.04)
        cv.shaded_capsule(52, 57, 45, 53, 3.6, 2.8, "leather", smin=2, smax=8, dither=False)
        cv.shaded_ellipse(42, 50, 4.4, 3.4, "steel", smin=2, smax=9, dither=False)


def _fingers(cv, x0, x1, y):
    for x in range(x0, x1, 3):
        cv.shaded_capsule(x, y, x + 1, y + 4, 1.8, 1.5, "leather", smin=2, smax=7, dither=False)
        cv.px(x, y + 1, ramp("steel", 8))


def _weapon_tidecaster_body(oy):
    b = Canvas(64, 64)
    _hands(b, left=True)
    _hands(b, left=False)
    # receiver housing
    pts = [(23, 40 + oy), (41, 40 + oy), (47, 50 + oy), (43, 61 + oy),
           (21, 61 + oy), (17, 50 + oy)]
    b.shaded_poly(pts, "steel", smin=3, smax=11, dither=True, bias=0.0)
    b.line(23, 40 + oy, 17, 50 + oy, ramp("steel", 1))
    b.line(41, 40 + oy, 47, 50 + oy, ramp("steel", 2))
    b.line(17, 50 + oy, 21, 61 + oy, ramp("steel", 1))
    # side service plate
    b.rect(24, 44 + oy, 40, 57 + oy, ramp("steel", 3))
    b.frame(24, 44 + oy, 40, 57 + oy, ramp("steel", 7))
    b.hline(25, 39, 45 + oy, ramp("steel", 1))
    for (rx, ry) in ((26, 46), (38, 46), (26, 55), (38, 55)):
        b.px(rx, ry + oy, ramp("steel", 11))
        b.px(rx + 1, ry + 1 + oy, ramp("steel", 1))
    # amber charge window
    b.rect(31, 46 + oy, 34, 55 + oy, ramp("deep", 1))
    b.frame(31, 46 + oy, 34, 55 + oy, ramp("steel", 4))
    for i in range(3):
        yy = 54 + oy - i * 3
        b.rect(32, yy, 33, yy + 1, ramp("amber", 12 if i < 2 else 4))
    b.px(32, 47 + oy, WHITE)
    # verdigris canister on the left
    b.shaded_ellipse(22, 51 + oy, 3.4, 5.4, "verdigris", smin=2, smax=8, dither=True)
    b.ellipse_outline(22, 51 + oy, 3.4, 5.4, ramp("steel", 1), thickness=1)
    b.px(21, 48 + oy, ramp("verdigris", 12))
    b.px(23, 54 + oy, ramp("verdigris", 3))
    # barrel
    b.shaded_capsule(32, 43 + oy, 32, 24 + oy, 6.2, 4.6, "steel", smin=2, smax=11,
                     dither=True, bias=0.02)
    b.vline(28, 28 + oy, 40 + oy, ramp("steel", 12))
    b.vline(29, 30 + oy, 40 + oy, ramp("steel", 9))
    b.vline(36, 29 + oy, 40 + oy, ramp("steel", 2))
    # barrel bands (rust/brass)
    for by_, bh in ((34, 3), (27, 3)):
        b.rect(26, by_ + oy, 38, by_ + bh - 1 + oy, ramp("rust", 5))
        b.hline(26, 38, by_ + oy, ramp("rust", 10))
        b.hline(26, 38, by_ + bh - 1 + oy, ramp("rust", 2))
        b.px(27, by_ + 1 + oy, ramp("amber", 11))
    # muzzle collar and bore
    b.rect(25, 20 + oy, 39, 24 + oy, ramp("steel", 5))
    b.hline(25, 39, 20 + oy, ramp("steel", 11))
    b.hline(25, 39, 24 + oy, ramp("steel", 1))
    b.ellipse_fill(32, 22 + oy, 3.2, 1.9, ramp("steel", 1))
    b.ellipse_fill(32, 22 + oy, 2.1, 1.2, ramp("deep", 0))
    # front sight chevron
    for i in range(3):
        b.px(32 - i, 17 + oy + i, ramp("steel", 10))
        b.px(32 + i, 17 + oy + i, ramp("steel", 10))
        b.px(32 - i, 18 + oy + i, ramp("steel", 5))
        b.px(32 + i, 18 + oy + i, ramp("steel", 5))
    # fingers over the housing
    _fingers(b, 19, 25, 53 + oy)
    _fingers(b, 39, 45, 53 + oy)
    return b


def _weapon_breacher_body(oy):
    b = Canvas(64, 64)
    _hands(b, left=True)
    _hands(b, left=False)
    # wooden stock / receiver
    pts = [(15, 47 + oy), (49, 47 + oy), (53, 59 + oy), (47, 63 + oy),
           (17, 63 + oy), (11, 59 + oy)]
    b.shaded_poly(pts, "leather", smin=1, smax=7, dither=True, bias=-0.03)
    b.line(15, 47 + oy, 11, 59 + oy, ramp("leather", 1))
    b.line(49, 47 + oy, 53, 59 + oy, ramp("leather", 1))
    # steel side plate
    b.rect(21, 48 + oy, 43, 57 + oy, ramp("steel", 3))
    b.frame(21, 48 + oy, 43, 57 + oy, ramp("steel", 7))
    b.hline(22, 42, 49 + oy, ramp("steel", 1))
    for rx in (23, 27, 37, 41):
        b.px(rx, 55 + oy, ramp("steel", 10))
        b.px(rx + 1, 56 + oy, ramp("steel", 1))
    # central hinge / breech block
    b.shaded_ellipse(32, 52 + oy, 5.4, 4.6, "steel", smin=3, smax=11, dither=False)
    b.ellipse_outline(32, 52 + oy, 5.4, 4.6, ramp("steel", 1), thickness=1)
    b.rect(30, 51 + oy, 34, 53 + oy, ramp("amber", 9))
    b.px(31, 51 + oy, WHITE)
    # twin barrels
    for bx_ in (26, 38):
        b.shaded_capsule(bx_, 47 + oy, bx_, 20 + oy, 5.4, 4.4, "steel", smin=2, smax=10,
                         dither=True, bias=0.0)
        b.vline(bx_ - 4, 24 + oy, 44 + oy, ramp("steel", 12))
        b.vline(bx_ - 3, 26 + oy, 44 + oy, ramp("steel", 8))
        b.vline(bx_ + 4, 25 + oy, 44 + oy, ramp("steel", 2))
        # rust bands
        for by_ in (35, 26):
            b.rect(bx_ - 5, by_ + oy, bx_ + 5, by_ + 2 + oy, ramp("rust", 4))
            b.hline(bx_ - 5, bx_ + 5, by_ + oy, ramp("rust", 9))
            b.hline(bx_ - 5, bx_ + 5, by_ + 2 + oy, ramp("rust", 2))
            b.px(bx_ - 4, by_ + 1 + oy, ramp("amber", 10))
        # muzzle collar/bore
        b.rect(bx_ - 5, 18 + oy, bx_ + 5, 22 + oy, ramp("steel", 5))
        b.hline(bx_ - 5, bx_ + 5, 18 + oy, ramp("steel", 11))
        b.hline(bx_ - 5, bx_ + 5, 22 + oy, ramp("steel", 1))
        b.ellipse_fill(bx_, 20 + oy, 3.0, 1.8, ramp("deep", 0))
        b.ellipse_fill(bx_, 20 + oy, 1.8, 1.1, INK)
    # shell loops on the left of the receiver
    for sx in (13, 16):
        b.shaded_capsule(sx, 51 + oy, sx, 58 + oy, 2.2, 2.0, "crimson", smin=4, smax=9, dither=False)
        b.rect(sx - 2, 58 + oy, sx + 2, 59 + oy, ramp("amber", 8))
        b.px(sx - 1, 52 + oy, ramp("crimson", 13))
    # top rib joining the barrels
    b.rect(30, 23 + oy, 34, 44 + oy, ramp("steel", 3))
    b.vline(31, 24 + oy, 43 + oy, ramp("steel", 8))
    b.vline(34, 24 + oy, 43 + oy, ramp("steel", 1))
    # sight blade
    b.rect(31, 15 + oy, 33, 18 + oy, ramp("steel", 6))
    b.px(32, 14 + oy, ramp("amber", 12))
    _fingers(b, 15, 21, 55 + oy)
    _fingers(b, 43, 49, 55 + oy)
    return b


def _tidecaster_flash(out, oy, frame):
    if frame == "fire_00":
        cx, cy = 32, 20 + oy
        _star_burst(out, cx, cy - 4, 17, 7, "amber", points=8, step_outer=8, step_mid=12, jitter=3, seed=11)
        out.poly_fill([(26, cy + 2), (32, cy - 22), (38, cy + 2), (32, cy + 8)], ramp("amber", 10))
        out.poly_fill([(28, cy), (32, cy - 16), (36, cy), (32, cy + 4)], WHITE)
        out.ellipse_fill(32, cy, 4, 4, ramp("amber", 15))
        for (sx, sy) in ((14, 12), (50, 12), (20, 2), (44, 2), (10, 26), (54, 24)):
            out.px(sx, sy, ramp("amber", 11))
            out.px(sx + 1, sy, ramp("amber", 7))
        _smoke_puff(out, 14, 24, 6, 4, seed=13, density=0.45)
        _smoke_puff(out, 49, 20, 6, 4, seed=17, density=0.4)
    elif frame == "fire_01":
        cx, cy = 32, 20 + oy
        _star_burst(out, cx, cy - 2, 11, 4.5, "amber", points=8, step_outer=7, step_mid=10,
                    core=ramp("amber", 15), jitter=2, seed=19)
        out.ellipse_fill(32, cy - 1, 2.6, 2.6, WHITE)
        _smoke_puff(out, 15, 18, 8, 5, seed=23, density=0.5)
        _smoke_puff(out, 49, 16, 8, 5, seed=29, density=0.5)
        _smoke_puff(out, 32, 8, 7, 4, seed=31, density=0.35)
        for (sx, sy) in ((18, 6), (47, 5), (10, 28), (55, 30)):
            out.px(sx, sy, ramp("amber", 8))
        # ejected casing
        out.rect(51, 36, 55, 38, ramp("amber", 9))
        out.hline(51, 55, 36, ramp("amber", 13))
        out.hline(51, 55, 38, ramp("rust", 4))
        out.px(55, 36, WHITE)
    elif frame == "recover_00":
        _smoke_puff(out, 27, 12, 5, 4, seed=37, density=0.45)
        _smoke_puff(out, 38, 9, 4, 3, seed=41, density=0.4)
        out.px(21, 13, ramp("amber", 7))
        out.px(43, 10, ramp("amber", 6))
        # casing falling
        out.rect(48, 42, 52, 44, ramp("amber", 8))
        out.hline(48, 52, 42, ramp("amber", 12))
        out.hline(48, 52, 44, ramp("rust", 3))


def _breacher_flash(out, oy, frame):
    if frame == "fire_00":
        for cx in (26, 38):
            cy = 20 + oy
            _star_burst(out, cx, cy - 3, 15, 6, "amber", points=8, step_outer=8, step_mid=12,
                        jitter=2, seed=53 + cx)
        out.poly_fill([(20, 22 + oy), (32, -4 + oy), (44, 22 + oy), (32, 30 + oy)], ramp("amber", 10))
        out.poly_fill([(23, 20 + oy), (32, 0 + oy), (41, 20 + oy), (32, 26 + oy)], ramp("amber", 14))
        out.poly_fill([(27, 18 + oy), (32, 4 + oy), (37, 18 + oy), (32, 22 + oy)], WHITE)
        for (sx, sy) in ((8, 10), (54, 8), (12, 30), (52, 32), (16, 2), (46, 0)):
            out.px(sx, sy, ramp("amber", 11))
            out.px(sx + 1, sy, ramp("amber", 7))
        _smoke_puff(out, 10, 26, 8, 5, seed=59, density=0.5)
        _smoke_puff(out, 54, 24, 8, 5, seed=61, density=0.5)
    elif frame == "fire_01":
        for cx in (26, 38):
            _star_burst(out, cx, 16 + oy, 9, 3.5, "amber", points=6, step_outer=7,
                        step_mid=10, core=ramp("amber", 15), jitter=1, seed=67 + cx)
        _smoke_puff(out, 12, 16, 10, 6, seed=71, density=0.55)
        _smoke_puff(out, 52, 14, 10, 6, seed=73, density=0.55)
        _smoke_puff(out, 32, 4, 9, 4, seed=79, density=0.45)
        for (sx, sy) in ((18, 4), (44, 2), (8, 32), (56, 34), (24, 10), (42, 9)):
            out.px(sx, sy, ramp("amber", 8))
        # two ejected hulls
        for ex in (46, 52):
            out.rect(ex, 38, ex + 4, 40, ramp("crimson", 6))
            out.hline(ex, ex + 4, 40, ramp("amber", 9))
            out.px(ex, 38, ramp("crimson", 11))
    elif frame == "recover_00":
        _smoke_puff(out, 25, 10, 6, 4, seed=83, density=0.5)
        _smoke_puff(out, 39, 8, 6, 4, seed=89, density=0.5)
        for (sx, sy) in ((20, 18), (44, 16), (32, 12)):
            out.px(sx, sy, ramp("amber", 7))
        for ex in (46, 52):
            out.rect(ex, 44, ex + 4, 46, ramp("crimson", 5))
            out.hline(ex, ex + 4, 46, ramp("amber", 8))


def weapon_frame(name, frame):
    if name == "tidecaster":
        oy = {"idle_00": 0, "fire_00": 3, "fire_01": 2, "recover_00": 1}[frame]
        body = _weapon_tidecaster_body(oy)
        body.outline(INK)
        out = Canvas(64, 64)
        out.blit(body, 0, 0)
        _tidecaster_flash(out, oy, frame)
        return out
    oy = {"idle_00": 0, "fire_00": 4, "fire_01": 3, "recover_00": 1}[frame]
    body = _weapon_breacher_body(oy)
    body.outline(INK)
    out = Canvas(64, 64)
    out.blit(body, 0, 0)
    _breacher_flash(out, oy, frame)
    return out


# ===========================================================================
# Items / pickups (32x32; frame 00 idle, frame 01 hover + glint)
# ===========================================================================

def _glint(out, cx, cy, rn="amber"):
    out.px(cx, cy, WHITE)
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        out.px(cx + ox, cy + oy, ramp(rn, 12))
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        out.px(cx + ox, cy + oy, ramp(rn, 8))
    out.px(cx - 1, cy - 1, ramp(rn, 10))
    out.px(cx + 1, cy - 1, ramp(rn, 8))


def _finish_item(body, glint_pos, rn="amber", hover=True):
    body.outline(INK)
    out = Canvas(32, 32)
    if glint_pos is not None and hover:
        out.blit(body, 0, -1)
        _glint(out, glint_pos[0], glint_pos[1], rn)
    else:
        out.blit(body, 0, 0)
        if glint_pos is not None:
            _glint(out, glint_pos[0], glint_pos[1], rn)
    return out


def item_medkit(hover=False):
    b = Canvas(32, 32)
    # handle (with a transparent gap under the grip)
    b.shaded_capsule(11, 10, 20, 10, 2.0, 2.0, "steel", smin=2, smax=8, dither=False)
    b.ellipse_fill(15.5, 10.5, 2.2, 1.0, 0)
    # case
    b.rect(5, 11, 26, 26, ramp("bone", 8))
    b.frame(5, 11, 26, 26, ramp("bone", 3))
    b.hline(6, 25, 12, ramp("bone", 13))
    b.vline(6, 12, 25, ramp("bone", 12))
    b.hline(6, 25, 25, ramp("bone", 4))
    b.vline(25, 12, 25, ramp("bone", 4))
    # steel corner caps
    for (cx, cy) in ((6, 12), (23, 12), (6, 23), (23, 23)):
        b.rect(cx, cy, cx + 2, cy + 2, ramp("steel", 5))
        b.px(cx, cy, ramp("steel", 10))
    # crimson plus
    b.rect(14, 14, 17, 24, ramp("crimson", 8))
    b.rect(10, 17, 21, 20, ramp("crimson", 8))
    b.hline(14, 17, 14, ramp("crimson", 12))
    b.vline(14, 14, 24, ramp("crimson", 12))
    b.hline(10, 21, 17, ramp("crimson", 11))
    b.px(15, 15, WHITE)
    # clasps
    for cx in (8, 22):
        b.rect(cx, 21, cx + 2, 24, ramp("steel", 6))
        b.px(cx, 21, ramp("steel", 11))
    return _finish_item(b, (25, 6) if hover else (25, 7), "amber", hover)


def item_stim(hover=False):
    b = Canvas(32, 32)
    # caps
    b.rect(11, 6, 20, 10, ramp("steel", 5))
    b.hline(11, 20, 6, ramp("steel", 11))
    b.hline(11, 20, 10, ramp("steel", 1))
    b.rect(11, 22, 20, 26, ramp("steel", 4))
    b.hline(11, 20, 22, ramp("steel", 9))
    b.hline(11, 20, 26, ramp("steel", 1))
    # glass body
    b.rect(12, 11, 19, 21, ramp("signal", 7))
    b.vline(12, 11, 21, ramp("signal", 3))
    b.vline(19, 11, 21, ramp("signal", 3))
    b.vline(13, 12, 20, ramp("signal", 11))
    b.vline(14, 12, 20, ramp("signal", 13))
    b.px(15, 13, WHITE)
    # amber dose band
    b.rect(12, 15, 19, 17, ramp("amber", 9))
    b.hline(12, 19, 15, ramp("amber", 12))
    b.hline(12, 19, 17, ramp("amber", 5))
    # plunger
    b.rect(14, 3, 17, 6, ramp("steel", 6))
    b.px(14, 3, ramp("steel", 12))
    b.rect(11, 4, 20, 5, ramp("amber", 7))
    return _finish_item(b, (24, 7) if hover else (24, 8), "signal", hover)


def item_ammo_rivet(hover=False):
    b = Canvas(32, 32)
    # rivet cartridges
    for x in (9, 14, 19):
        b.shaded_capsule(x + 1, 8, x + 1, 15, 2.2, 2.0, "amber", smin=4, smax=11, dither=False)
        b.rect(x - 1, 7, x + 3, 9, ramp("steel", 7))
        b.hline(x - 1, x + 3, 7, ramp("steel", 12))
        b.hline(x - 1, x + 3, 15, ramp("rust", 4))
        b.px(x, 10, WHITE)
    # tin
    b.rect(5, 14, 26, 27, ramp("steel", 5))
    b.hline(5, 26, 14, ramp("steel", 11))
    b.vline(5, 14, 27, ramp("steel", 9))
    b.hline(5, 26, 27, ramp("steel", 1))
    b.vline(26, 14, 27, ramp("steel", 2))
    b.rect(7, 19, 24, 25, ramp("verdigris", 4))
    b.frame(7, 19, 24, 25, ramp("verdigris", 8))
    for i in range(3):
        b.px(16 - i, 21 + i, ramp("amber", 10))
        b.px(16 + i, 21 + i, ramp("amber", 10))
        b.px(16 - i, 22 + i, ramp("amber", 6))
        b.px(16 + i, 22 + i, ramp("amber", 6))
    b.px(8, 15, ramp("steel", 13))
    return _finish_item(b, (25, 6) if hover else (25, 7), "amber", hover)


def item_ammo_shell(hover=False):
    b = Canvas(32, 32)
    # shells
    for x in (10, 16, 22):
        b.shaded_capsule(x, 9, x, 17, 2.4, 2.4, "crimson", smin=4, smax=10, dither=False)
        b.rect(x - 2, 16, x + 2, 18, ramp("amber", 8))
        b.hline(x - 2, x + 2, 16, ramp("amber", 12))
        b.hline(x - 2, x + 2, 18, ramp("rust", 4))
        b.px(x - 1, 10, ramp("crimson", 13))
    # crate
    b.rect(4, 17, 27, 27, ramp("leather", 4))
    b.hline(4, 27, 17, ramp("leather", 8))
    b.hline(4, 27, 27, ramp("leather", 1))
    b.vline(4, 17, 27, ramp("leather", 7))
    b.rect(8, 20, 23, 25, ramp("steel", 4))
    b.frame(8, 20, 23, 25, ramp("steel", 8))
    for rx in (10, 21):
        b.px(rx, 22, ramp("steel", 12))
        b.px(rx + 1, 23, ramp("steel", 1))
    b.px(15, 22, ramp("amber", 9))
    b.px(17, 22, ramp("amber", 9))
    return _finish_item(b, (25, 6) if hover else (25, 7), "crimson", hover)


def item_key(kind, hover=False):
    b = Canvas(32, 32)
    rn = KEY_RAMP[kind]
    cx, cy = 16, 10
    # shaft
    b.rect(14, 14, 17, 27, ramp(rn, 7))
    b.vline(14, 14, 27, ramp(rn, 11))
    b.vline(15, 14, 27, ramp(rn, 12))
    b.vline(17, 14, 27, ramp(rn, 3))
    b.px(15, 16, WHITE)
    # teeth
    b.rect(17, 20, 22, 22, ramp(rn, 8))
    b.hline(17, 22, 20, ramp(rn, 12))
    b.hline(17, 22, 22, ramp(rn, 3))
    b.rect(17, 24, 21, 26, ramp(rn, 7))
    b.hline(17, 21, 24, ramp(rn, 11))
    b.hline(17, 21, 26, ramp(rn, 3))
    # bow shape code
    if kind == "amber":
        pts = [(cx, cy - 7), (cx + 7, cy), (cx, cy + 7), (cx - 7, cy)]
    elif kind == "verdigris":
        pts = [(cx + 7 * math.cos(math.radians(a)), cy + 7 * math.sin(math.radians(a)))
               for a in range(0, 360, 12)]
    elif kind == "cobalt":
        pts = [(cx + 7.5 * math.cos(math.radians(a)), cy + 7.5 * math.sin(math.radians(a)))
               for a in range(30, 390, 60)]
    elif kind == "ivory":
        pts = []
        for i in range(8):
            a = math.radians(i * 45 - 90)
            r = 8.5 if i % 2 == 0 else 4.0
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    else:
        pts = [(cx, cy - 8), (cx + 8, cy + 5), (cx - 8, cy + 5)]
    b.shaded_poly(pts, rn, smin=4, smax=13, dither=False, bias=0.06)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        b.line(x0, y0, x1, y1, ramp(rn, 14 if x0 + y0 < cx + cy else 4))
    # hole + highlight
    b.ellipse_fill(cx, cy, 2.2, 2.2, ramp("deep", 1))
    b.px(cx - 1, cy - 1, ramp("deep", 3))
    b.px(cx - 4, cy - 3, WHITE)
    return _finish_item(b, (25, 5) if hover else (25, 6), rn, hover)


def item_treasure_seal(hover=False):
    b = Canvas(32, 32)
    # ribbon
    b.poly_fill([(11, 21), (16, 22), (13, 30), (9, 27)], ramp("crimson", 5))
    b.poly_fill([(21, 21), (16, 22), (19, 30), (23, 27)], ramp("crimson", 4))
    b.line(11, 22, 13, 29, ramp("crimson", 9))
    b.line(21, 22, 19, 29, ramp("crimson", 8))
    # medallion
    cx, cy = 16, 14
    b.shaded_ellipse(cx, cy, 9.5, 9.5, "steel", smin=2, smax=11, dither=True)
    b.ellipse_outline(cx, cy, 9.5, 9.5, ramp("steel", 1), thickness=1)
    b.shaded_ellipse(cx, cy, 7.2, 7.2, "verdigris", smin=3, smax=9, dither=True)
    b.ellipse_outline(cx, cy, 7.2, 7.2, ramp("verdigris", 1), thickness=1)
    # beacon chevron + wave inside
    for i in range(4):
        b.px(cx - i, cy + i - 2, ramp("amber", 13))
        b.px(cx + i, cy + i - 2, ramp("amber", 13))
        b.px(cx - i, cy + i - 1, ramp("amber", 8))
        b.px(cx + i, cy + i - 1, ramp("amber", 8))
    b.px(cx, cy + 2, WHITE)
    for i in range(3):
        b.px(cx - 3 + i, cy + 4, ramp("ice", 10))
        b.px(cx + 1 + i, cy + 4, ramp("ice", 10))
    b.px(cx - 5, cy - 4, WHITE)
    b.px(cx - 4, cy - 5, ramp("steel", 13))
    return _finish_item(b, (26, 5) if hover else (26, 6), "amber", hover)


def item_treasure_coins(hover=False):
    b = Canvas(32, 32)
    # leaning coin
    b.shaded_ellipse(23, 16, 3.6, 6.2, "amber", smin=4, smax=12, dither=False)
    b.ellipse_outline(23, 16, 3.6, 6.2, ramp("amber", 2), thickness=1)
    b.px(22, 12, WHITE)
    b.px(22, 14, ramp("amber", 14))
    # stack of coins
    for i, cy in enumerate((26, 22, 18)):
        b.shaded_ellipse(13, cy, 8.2, 3.2, "amber", smin=4, smax=12, dither=False, bias=0.05)
        b.ellipse_outline(13, cy, 8.2, 3.2, ramp("amber", 2), thickness=1)
        b.hline(8, 17, cy - 1, ramp("amber", 13 if i == 2 else 10))
        b.px(8, cy - 1, WHITE if i == 2 else ramp("amber", 14))
        b.px(15, cy, ramp("amber", 6))
    # stamped chevron on top coin
    b.px(13, 17, ramp("amber", 3))
    b.px(12, 18, ramp("amber", 3))
    b.px(14, 18, ramp("amber", 3))
    return _finish_item(b, (25, 6) if hover else (25, 7), "amber", hover)


def item_weapon_tidecaster(hover=False):
    b = Canvas(32, 32)
    # diagonal mini Tidecaster
    b.shaded_capsule(22, 25, 26, 29, 4.2, 3.6, "leather", smin=1, smax=6, dither=True)
    b.shaded_poly([(12, 16), (22, 15), (26, 21), (24, 27), (15, 25), (10, 20)], "steel",
                  smin=3, smax=11, dither=True)
    b.shaded_capsule(14, 17, 6, 8, 3.0, 2.2, "steel", smin=2, smax=11, dither=True)
    b.rect(8, 10, 11, 12, ramp("rust", 5))
    b.hline(8, 11, 10, ramp("rust", 10))
    b.ellipse_fill(6, 7, 2.0, 1.6, ramp("steel", 1))
    b.ellipse_fill(6, 7, 1.0, 0.8, ramp("deep", 0))
    # charge pip and canister
    b.rect(18, 19, 21, 22, ramp("amber", 9))
    b.px(18, 19, WHITE)
    b.shaded_ellipse(15, 22, 2.4, 3.6, "verdigris", smin=2, smax=8, dither=False)
    b.px(18, 21, ramp("steel", 11))
    b.px(25, 23, ramp("steel", 10))
    return _finish_item(b, (26, 4) if hover else (26, 5), "amber", hover)


def item_weapon_breacher(hover=False):
    b = Canvas(32, 32)
    # stock
    b.shaded_poly([(11, 21), (21, 21), (23, 28), (10, 28)], "leather", smin=1, smax=6, dither=True)
    b.line(11, 21, 10, 28, ramp("leather", 1))
    # receiver
    b.rect(9, 16, 23, 23, ramp("steel", 4))
    b.frame(9, 16, 23, 23, ramp("steel", 8))
    b.rect(14, 19, 18, 21, ramp("amber", 9))
    b.px(15, 19, WHITE)
    # twin barrels
    for bx in (13, 19):
        b.shaded_capsule(bx, 17, bx, 5, 2.8, 2.4, "steel", smin=2, smax=10, dither=True)
        b.rect(bx - 3, 9, bx + 3, 10, ramp("rust", 5))
        b.hline(bx - 3, bx + 3, 9, ramp("rust", 9))
        b.ellipse_fill(bx, 5, 1.8, 1.3, ramp("deep", 0))
    b.rect(16, 7, 17, 15, ramp("steel", 3))
    b.px(16, 7, ramp("steel", 9))
    # shell loops
    b.rect(9, 19, 11, 21, ramp("crimson", 7))
    b.px(10, 19, ramp("crimson", 12))
    b.px(21, 20, ramp("steel", 11))
    return _finish_item(b, (26, 4) if hover else (26, 5), "amber", hover)


def item_beacon_core(hover=False):
    b = Canvas(32, 32)
    # base
    b.rect(7, 24, 24, 28, ramp("steel", 4))
    b.hline(7, 24, 24, ramp("steel", 9))
    b.hline(7, 24, 28, ramp("steel", 1))
    b.rect(10, 25, 21, 26, ramp("verdigris", 5))
    # cage bars
    for bx in (8, 23):
        b.vline(bx, 10, 24, ramp("steel", 4))
        b.vline(bx + 1, 10, 24, ramp("steel", 7))
        b.vline(bx + 2, 10, 24, ramp("steel", 2))
    # top arch
    b.shaded_capsule(10, 10, 16, 5, 2.0, 2.0, "steel", smin=2, smax=8, dither=False)
    b.shaded_capsule(16, 5, 22, 10, 2.0, 2.0, "steel", smin=2, smax=8, dither=False)
    b.ellipse_fill(16, 4, 2.2, 2.2, ramp("steel", 5))
    b.ellipse_fill(16, 4, 1.0, 1.0, ramp("steel", 9))
    # glowing orb
    cx, cy = 15.5, 16.5
    for y in range(7, 26):
        for x in range(6, 26):
            d = math.hypot(x - cx, y - cy)
            if d <= 7.2:
                if d <= 2.2:
                    c = WHITE
                elif d <= 4.2:
                    c = ramp("amber", 15)
                elif d <= 6.0:
                    c = ramp("amber", 12)
                else:
                    c = ramp("amber", 8)
                b.px(x, y, c)
    b.ellipse_outline(cx, cy, 7.2, 7.2, ramp("amber", 4), thickness=1)
    # front cage bars over orb
    for bx in (13, 19):
        b.vline(bx, 7, 26, ramp("steel", 4))
        b.vline(bx + 1, 7, 26, ramp("steel", 2))
    # base bolts
    for bx in (8, 23):
        b.px(bx, 26, ramp("steel", 10))
    return _finish_item(b, (26, 5) if hover else (26, 6), "amber", hover)


ITEM_FUNCS = {
    "item_medkit": item_medkit,
    "item_stim": item_stim,
    "item_ammo_rivet": item_ammo_rivet,
    "item_ammo_shell": item_ammo_shell,
    "item_key_amber": lambda hover=False: item_key("amber", hover),
    "item_key_verdigris": lambda hover=False: item_key("verdigris", hover),
    "item_key_crimson": lambda hover=False: item_key("crimson", hover),
    "item_treasure_seal": item_treasure_seal,
    "item_treasure_coins": item_treasure_coins,
    "item_weapon_tidecaster": item_weapon_tidecaster,
    "item_weapon_breacher": item_weapon_breacher,
    "item_beacon_core": item_beacon_core,
}


# ===========================================================================
# FX sprites (16x16)
# ===========================================================================

def fx_bolt(frame):
    cv = Canvas(16, 16)
    if frame == 0:
        _star_burst(cv, 8, 8, 7.0, 2.6, "amber", points=8, step_outer=8, step_mid=12, jitter=1, seed=3)
        cv.ellipse_fill(8, 8, 2.2, 2.2, WHITE)
        for (x, y) in ((2, 3), (13, 4), (3, 12), (12, 12)):
            cv.px(x, y, ramp("amber", 9))
    else:
        _star_burst(cv, 8, 8, 4.6, 1.8, "amber", points=8, step_outer=6, step_mid=8,
                    core=ramp("amber", 15), seed=5)
        for (x, y) in ((2, 5), (13, 6), (4, 13), (11, 2), (8, 14)):
            cv.px(x, y, ramp("amber", 7))
        cv.px(8, 8, ramp("amber", 15))
    return cv


def fx_hitspark(frame):
    cv = Canvas(16, 16)
    if frame == 0:
        _star_burst(cv, 8, 8, 7.2, 2.8, "ice", points=8, step_outer=7, step_mid=12, jitter=1, seed=7)
        cv.ellipse_fill(8, 8, 2.4, 2.4, WHITE)
        for (x, y) in ((2, 2), (13, 3), (2, 13), (13, 12)):
            cv.px(x, y, ramp("amber", 10))
    else:
        _star_burst(cv, 8, 8, 4.2, 1.6, "amber", points=6, step_outer=6, step_mid=9,
                    core=ramp("amber", 15), seed=9)
        for (x, y) in ((3, 4), (12, 5), (5, 12), (11, 11), (8, 2), (8, 14)):
            cv.px(x, y, ramp("char", 8))
        cv.px(8, 8, WHITE)
    return cv


def fx_puff(frame):
    cv = Canvas(16, 16)
    if frame == 0:
        _smoke_puff(cv, 8, 8, 5.5, 5.0, seed=101, density=0.75)
        for (x, y) in ((6, 6), (9, 7), (7, 10)):
            cv.px(x, y, ramp("char", 8))
    else:
        _smoke_puff(cv, 8, 8, 6.8, 6.2, seed=107, density=0.45)
        for (x, y) in ((4, 5), (11, 6), (6, 11), (10, 10)):
            cv.px(x, y, ramp("char", 7))
    cv.outline(INK)
    return cv


# ===========================================================================
# HUD icons (16x16) and emblem states (28x28)
# ===========================================================================

def icon_vital():
    b = Canvas(16, 16)
    pts = [(8, 12), (2, 7), (2, 4), (4, 2), (6, 2), (8, 4),
           (10, 2), (12, 2), (14, 4), (14, 7)]
    b.poly_fill(pts, ramp("crimson", 6))
    b.shaded_ellipse(4.6, 4.6, 3.0, 3.0, "crimson", smin=5, smax=12, dither=False)
    b.shaded_ellipse(11.4, 4.6, 3.0, 3.0, "crimson", smin=5, smax=12, dither=False)
    b.poly_fill([(2.5, 7), (13.5, 7), (8, 13)], ramp("crimson", 6))
    b.px(4, 4, WHITE)
    b.px(5, 3, ramp("crimson", 14))
    b.px(10, 3, ramp("crimson", 13))
    b.px(8, 10, ramp("crimson", 3))
    b.outline(INK)
    out = Canvas(16, 16)
    out.blit(b, 0, 0)
    # pulse line across the heart
    out.hline(3, 5, 7, ramp("bone", 13))
    out.px(6, 6, ramp("bone", 13))
    out.px(7, 5, ramp("bone", 14))
    out.px(8, 8, ramp("bone", 12))
    out.px(9, 7, WHITE)
    out.hline(10, 12, 7, ramp("bone", 12))
    return out


def icon_key_empty():
    b = Canvas(16, 16)
    b.shaded_ellipse(8, 4.5, 3.6, 3.6, "steel", smin=1, smax=4, dither=False)
    b.ellipse_outline(8, 4.5, 3.6, 3.6, ramp("steel", 5), thickness=1)
    b.ellipse_fill(8, 4.5, 1.5, 1.5, ramp("deep", 0))
    b.rect(7, 8, 9, 14, ramp("steel", 2))
    b.vline(7, 8, 14, ramp("steel", 4))
    b.rect(9, 11, 12, 12, ramp("steel", 2))
    b.rect(9, 13, 11, 14, ramp("steel", 2))
    b.outline(INK)
    out = Canvas(16, 16)
    out.blit(b, 0, 0)
    return out


def icon_key(kind):
    b = Canvas(16, 16)
    rn = KEY_RAMP[kind]
    # bow at top, shaft down, teeth right
    if kind == "amber":
        pts = [(5, 1), (9, 5), (5, 9), (1, 5)]
    elif kind == "verdigris":
        pts = [(5 + 4 * math.cos(math.radians(a)), 5 + 4 * math.sin(math.radians(a)))
               for a in range(0, 360, 15)]
    elif kind == "cobalt":
        pts = [(5 + 4.4 * math.cos(math.radians(a)), 5 + 4.4 * math.sin(math.radians(a)))
               for a in range(30, 390, 60)]
    elif kind == "ivory":
        pts = []
        for i in range(8):
            a = math.radians(i * 45 - 90)
            r = 5.0 if i % 2 == 0 else 2.2
            pts.append((5 + r * math.cos(a), 5 + r * math.sin(a)))
    else:
        pts = [(5, 0), (10, 8), (0, 8)]
    # shift bow/shaft right a little for a 16 px tile
    shift = 3
    pts = [(x + shift, y) for x, y in pts]
    b.shaded_poly(pts, rn, smin=4, smax=13, dither=False, bias=0.05)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        b.line(x0, y0, x1, y1, ramp(rn, 14 if x0 + y0 < 9 else 4))
    b.ellipse_fill(8, 5, 1.4, 1.4, ramp("deep", 1))
    b.rect(7, 9, 9, 15, ramp(rn, 8))
    b.vline(7, 9, 15, ramp(rn, 12))
    b.vline(9, 9, 15, ramp(rn, 3))
    b.rect(9, 11, 12, 12, ramp(rn, 8))
    b.hline(9, 12, 11, ramp(rn, 12))
    b.rect(9, 13, 11, 14, ramp(rn, 8))
    b.hline(9, 11, 13, ramp(rn, 11))
    b.px(4, 4, WHITE)
    b.outline(INK)
    out = Canvas(16, 16)
    out.blit(b, 0, 0)
    return out


def emblem(state):
    """28x28 Beacon Seal: idle (amber), ready (verdigris/signal), alert (crimson)."""
    cv = Canvas(28, 28)
    cx, cy = 14, 14
    rn = {"idle": "amber", "ready": "signal", "alert": "crimson"}[state]
    # outer steel ring
    cv.shaded_ellipse(cx, cy, 13.2, 13.2, "steel", smin=2, smax=11, dither=True)
    cv.ellipse_outline(cx, cy, 13.2, 13.2, ramp("steel", 1), thickness=1)
    # verdigris inner ring
    cv.shaded_ellipse(cx, cy, 10.6, 10.6, "verdigris", smin=2, smax=8, dither=True)
    cv.ellipse_outline(cx, cy, 10.6, 10.6, ramp("verdigris", 1), thickness=1)
    # dark core field
    cv.ellipse_fill(cx, cy, 8.4, 8.4, ramp("deep", 1))
    cv.ellipse_outline(cx, cy, 8.4, 8.4, ramp("deep", 0), thickness=1)
    # rivets on the ring
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        rx = int(round(cx + math.cos(a) * 11.8))
        ry = int(round(cy + math.sin(a) * 11.8))
        cv.px(rx, ry, ramp("steel", 13))
        cv.px(rx + 1, ry + 1, ramp("steel", 2))
    # beacon chevron motif (three stacked chevrons)
    for k, (yy, w) in enumerate(((10, 5), (14, 4), (18, 3))):
        step = 14 - k * 2 if state != "alert" else 12
        for i in range(w + 1):
            cv.px(cx - i, yy + i, ramp(rn, step))
            cv.px(cx + i, yy + i, ramp(rn, step))
            cv.px(cx - i, yy + i + 1, ramp(rn, max(3, step - 5)))
            cv.px(cx + i, yy + i + 1, ramp(rn, max(3, step - 5)))
    cv.px(cx, 9, WHITE)
    cv.px(cx - 1, 10, ramp(rn, 15))
    # base wave ticks
    cv.hline(cx - 4, cx - 1, 22, ramp("ice", 9))
    cv.hline(cx + 1, cx + 4, 22, ramp("ice", 8))
    # state-specific shape code
    if state == "ready":
        # halo dots around the ring
        for ang in range(0, 360, 30):
            a = math.radians(ang)
            x = int(round(cx + math.cos(a) * 12.6))
            y = int(round(cy + math.sin(a) * 12.6))
            cv.px(x, y, ramp("signal", 12))
    elif state == "alert":
        # diagonal alert slashes across the face
        for i in range(-4, 5):
            cv.px(cx + i, cy - 4 + i, ramp("crimson", 11))
            cv.px(cx + i, cy + 4 - i, ramp("crimson", 9))
        cv.px(cx, cy, WHITE)
    else:
        # idle: subtle amber pulse pips at cardinal points
        for (dx, dy) in ((0, -11), (11, 0), (0, 11), (-11, 0)):
            cv.px(cx + dx, cy + dy, ramp("amber", 8))
    return cv
