"""Phase 2 Redoubt expansion HUD, mockups, reference layouts and previews.

Contains the planned expanded status bar source (5 weapons / 4 ammo fields /
5 keys), chapter-select, boss-arena and expanded-gameplay 320x200 mockups,
annotated SVG slot layouts for the `.kui` HUD migration and the Loombright
art-direction scaffolding board. Pure Python standard library; deterministic.
"""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

from artlib import (
    Canvas, WHITE, INK, CREAM, AMBER, AMBER_DIM, RED, RED_DARK, GREEN, CYAN, BLUE,
    VIOLET, STEEL, SHADOW, GOLD, BLACK, VOID, ramp, hash2, BAYER4, clamp,
    text_ink_width, FONT_ADVANCE,
)
import artlib as A
import hud as HUD
import mockups as M
import layouts as L
import sprites as S
import exp_textures as ET
import exp_sprites as ES

W, H = 320, 200
PLAY_H = 168

# ---------------------------------------------------------------------------
# Expanded status bar (320x32) — planned Phase 2 layout
# ---------------------------------------------------------------------------

EXP_PANELS = {
    "vital": (2, 2, 55, 29),
    "keys": (58, 2, 151, 29),
    "arsenal": (154, 2, 263, 29),
    "score": (266, 2, 317, 29),
}

EXP_VIT_ICON = (5, 10)
EXP_VIT_WELL = (22, 10, 52, 26)
EXP_VIT_NUM_RIGHT = 49
EXP_VIT_NUM_Y = 15

EXP_KEY_ORDER = ("amber", "verdigris", "crimson", "cobalt", "ivory")
EXP_KEY_SLOT_X = (62, 80, 98, 116, 134)
EXP_KEY_SLOT_Y = 12

EXP_WEAPON_X = 158
EXP_WEAPON_Y = 3
EXP_PIP_X = (238, 243, 248, 253, 258)
EXP_PIP_Y = 3

EXP_AMMO_FIELDS = (
    ("rivet", "RIV", 158),
    ("shell", "SHL", 184),
    ("cell", "CEL", 210),
    ("charge", "CHG", 236),
)
EXP_AMMO_LABEL_Y = 10
EXP_AMMO_VALUE_Y = 20
EXP_AMMO_WELL_Y0, EXP_AMMO_WELL_Y1 = 18, 28

EXP_SCORE_LABEL = (270, 3)
EXP_SCORE_WELL = (268, 11, 315, 26)
EXP_SCORE_NUM_RIGHT = 313
EXP_SCORE_NUM_Y = 15

WEAPON_ORDER = ("tidecaster", "breacher", "arclance", "flenser", "hailcaster")
WEAPON_AMMO = {
    "TIDECASTER": "rivet",
    "BREACHER": "shell",
    "ARCLANCE": "cell",
    "FLENSER": "shell",
    "HAILCASTER": "charge",
}


def draw_expanded_status_bar_base():
    cv = Canvas(320, 32, ramp("deep", 1))
    for y in range(32):
        for x in range(320):
            e = min(x, y, 319 - x, 31 - y)
            if e == 0:
                cv.px(x, y, INK)
            elif e == 1:
                if y == 1:
                    cv.px(x, y, ramp("steel", 7) if x < 12 or x > 307 else ramp("rust", 4))
                elif y == 30:
                    cv.px(x, y, ramp("steel", 2))
                elif x == 1:
                    cv.px(x, y, ramp("steel", 6))
                else:
                    cv.px(x, y, ramp("steel", 2))
    for x in range(4, 316, 16):
        if 60 <= x <= 256:
            cv.px(x, 0, ramp("amber", 6))
    for name in ("vital", "keys", "arsenal", "score"):
        HUD._panel(cv, *EXP_PANELS[name])
    # static labels
    cv.text(24, 3, "VIT", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    cv.text(62, 3, "KEYS", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    cv.text(EXP_SCORE_LABEL[0], EXP_SCORE_LABEL[1], "SCORE", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    # wells
    HUD._well(cv, *EXP_VIT_WELL)
    HUD._well(cv, *EXP_SCORE_WELL)
    for sx in EXP_KEY_SLOT_X:
        HUD._well(cv, sx, EXP_KEY_SLOT_Y, sx + 15, EXP_KEY_SLOT_Y + 15)
    for _key, label, x0 in EXP_AMMO_FIELDS:
        cv.text(x0, EXP_AMMO_LABEL_Y, label, ramp("steel", 8), 1, shadow=INK, shadow_off=(1, 1))
        HUD._well(cv, x0 - 1, EXP_AMMO_WELL_Y0, x0 + 23, EXP_AMMO_WELL_Y1)
    # weapon slot pip wells
    for px in EXP_PIP_X:
        cv.rect(px, EXP_PIP_Y, px + 3, EXP_PIP_Y + 6, ramp("deep", 0))
        cv.hline(px, px + 3, EXP_PIP_Y, ramp("steel", 2))
        cv.vline(px, EXP_PIP_Y, EXP_PIP_Y + 6, ramp("steel", 2))
        cv.hline(px, px + 3, EXP_PIP_Y + 6, ramp("steel", 4))
        cv.vline(px + 3, EXP_PIP_Y, EXP_PIP_Y + 6, ramp("steel", 4))
    # vital icon
    cv.blit(S.icon_vital(), *EXP_VIT_ICON)
    return cv


def compose_expanded_status_bar(values=None):
    cv = draw_expanded_status_bar_base()
    if values is None:
        return cv
    health = clamp(int(values.get("health", 100)), 0, 100)
    score = clamp(int(values.get("score", 0)), 0, 999999)
    weapon = str(values.get("weapon_name", "TIDECASTER"))[:10].upper()
    slot = int(values.get("weapon_slot", 0))
    ammo = values.get("ammo", {})
    keys_held = set(values.get("keys", []))

    # VIT value (8x8 digits, right aligned to ink edge 49, y 15)
    hcol = CREAM if health > 25 else ramp("crimson", 10)
    HUD.draw_small_right(cv, EXP_VIT_NUM_RIGHT, EXP_VIT_NUM_Y, str(health), hcol)
    # KEYS: 5 slots in fixed order
    for kind, sx in zip(EXP_KEY_ORDER, EXP_KEY_SLOT_X):
        if kind in keys_held:
            cv.blit(S.icon_key(kind), sx, EXP_KEY_SLOT_Y)
        else:
            cv.blit(S.icon_key_empty(), sx, EXP_KEY_SLOT_Y)
    # WEAPON name + 5 slot pips
    if weapon:
        cv.text(EXP_WEAPON_X, EXP_WEAPON_Y, weapon, CREAM, 1, shadow=INK, shadow_off=(1, 1))
    for i, px in enumerate(EXP_PIP_X):
        if i == clamp(slot, 0, 4):
            cv.rect(px, EXP_PIP_Y, px + 3, EXP_PIP_Y + 6, ramp("amber", 10))
            cv.hline(px, px + 3, EXP_PIP_Y, ramp("amber", 14))
            cv.vline(px, EXP_PIP_Y, EXP_PIP_Y + 6, ramp("amber", 13))
            cv.hline(px, px + 3, EXP_PIP_Y + 6, ramp("rust", 5))
        elif i < 5:
            cv.rect(px, EXP_PIP_Y, px + 3, EXP_PIP_Y + 6, ramp("steel", 4))
            cv.hline(px, px + 3, EXP_PIP_Y, ramp("steel", 8))
            cv.hline(px, px + 3, EXP_PIP_Y + 6, ramp("steel", 1))
    # AMMO: 4 fields
    active_ammo = values.get("active_ammo") or WEAPON_AMMO.get(weapon, "")
    for key, label, x0 in EXP_AMMO_FIELDS:
        val = clamp(int(ammo.get(key, 0)), 0, 999)
        col = CREAM if val > 0 else ramp("crimson", 10)
        HUD.draw_small_right(cv, x0 + 22, EXP_AMMO_VALUE_Y, str(val), col)
        if key == active_ammo:
            cv.hline(x0 - 1, x0 + 23, EXP_AMMO_WELL_Y0 - 1, ramp("amber", 8))
    # SCORE (6 zero-padded digits)
    HUD.draw_small_right(cv, EXP_SCORE_NUM_RIGHT, EXP_SCORE_NUM_Y, "%06d" % score, CREAM)
    return cv


# ---------------------------------------------------------------------------
# Phase 2 mockups (320x200)
# ---------------------------------------------------------------------------

def _chapter_row(cv, y, title, sub, status, selected=False, locked=False):
    if selected:
        cv.rect(28, y - 5, 291, y + 26, ramp("rust", 2))
        cv.hline(28, 291, y - 5, ramp("amber", 5))
        cv.hline(28, 291, y + 26, ramp("amber", 3))
        cv.vline(28, y - 5, y + 26, ramp("amber", 5))
        cv.vline(291, y - 5, y + 26, ramp("amber", 3))
        M.draw_cursor(cv, 34, y - 1, AMBER)
        tcol = AMBER
        scol = ramp("bone", 11)
    elif locked:
        tcol = ramp("steel", 6)
        scol = ramp("steel", 5)
    else:
        tcol = CREAM
        scol = ramp("steel", 9)
    cv.text(48, y, title, tcol, 1, shadow=INK, shadow_off=(1, 1))
    cv.text(48, y + 11, sub, scol, 1, shadow=INK, shadow_off=(1, 1))
    # status label + shape cue (lock block or signal tick)
    if locked:
        # padlock glyph
        lx, ly = 272, y + 1
        cv.shaded_ellipse(lx + 4, ly + 4, 4.2, 4.4, "steel", smin=1, smax=5, dither=False)
        cv.ellipse_fill(lx + 4, ly + 4, 1.8, 2.0, 0)
        cv.rect(lx + 1, ly + 7, lx + 7, ly + 12, ramp("steel", 4))
        cv.hline(lx + 1, lx + 7, ly + 7, ramp("steel", 8))
        cv.hline(lx + 1, lx + 7, ly + 12, ramp("steel", 1))
        cv.px(lx + 4, ly + 9, ramp("char", 1))
        cv.px(lx + 4, ly + 10, ramp("char", 1))
        cv.text_right(268, y + 2, status, ramp("steel", 7), 1, shadow=INK)
    else:
        for i in range(4):
            cv.px(40 + i, y + 3 + i, ramp("signal", 10))
            cv.px(48 - i, y + 3 + i, ramp("signal", 10))
        cv.text_right(286, y + 2, status, ramp("signal", 9), 1, shadow=INK)


def mockup_chapter_select():
    cv = M.menu_background("CHAPTER SELECT")
    M.beveled_panel(cv, 18, 40, 301, 177, fill="slate", border="steel", fill_step=2, shadow=True)
    _chapter_row(cv, 52, "CHAPTER 1 - APPROACH", "REDOUBT LANDING / BEACON VAULT",
                 "UNLOCKED", selected=True, locked=False)
    _chapter_row(cv, 88, "CHAPTER 2 - UNDERCROFT", "SLUICE / FOUNDRY / GARRISON / RELIQUARY",
                 "LOCKED", locked=True)
    _chapter_row(cv, 124, "CHAPTER 3 - BEACON SPIRE", "RAMPARTS / WORKS / WARDEN CROWN",
                 "LOCKED", locked=True)
    # progress summary strip
    cv.rect(30, 156, 289, 171, ramp("deep", 1))
    cv.frame(30, 156, 289, 171, ramp("steel", 3))
    cv.text(38, 160, "CH 1: 2/2 LEVELS   CH 2: 0/4   CH 3: 0/3", ramp("bone", 11), 1,
            shadow=INK, shadow_off=(1, 1))
    M.footer_text(cv, "ARROWS SELECT    ENTER CONFIRM    ESC BACK", CREAM, y=188)
    cv.text_right(312, 188, "V0.2", ramp("steel", 8), 1)
    return cv


def _render_grid_view(grid, tex_map, pos_x=2.25, pos_y=2.5, ceil_ramp="deep", floor_ramp="slate"):
    cv = Canvas(W, PLAY_H, INK)
    tex_cache = {}
    for key, fn in tex_map.items():
        tex_cache[key] = fn()
    dir_x, dir_y = 1.0, 0.0
    plane_x, plane_y = 0.0, 0.66
    zbuf = [1e9] * W
    grid_h = len(grid)
    grid_w = len(grid[0])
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
            if map_y < 0 or map_y >= grid_h or map_x < 0 or map_x >= grid_w:
                hit = True
            elif grid[map_y][map_x] is not None:
                hit = True
        if map_y < 0 or map_y >= grid_h or map_x < 0 or map_x >= grid_w:
            cell = "#"
        else:
            cell = grid[map_y][map_x] or "#"
        if side == 0:
            perp = (map_x - pos_x + (1 - step_x) / 2.0) / rdx
        else:
            perp = (map_y - pos_y + (1 - step_y) / 2.0) / rdy
        perp = max(0.05, perp)
        zbuf[x] = perp
        line_h = max(1, int(M.PROJ / perp))
        top = M.HORIZON - line_h // 2
        bot = top + line_h - 1
        ceil_end = min(PLAY_H - 1, top - 1)
        for y in range(0, ceil_end + 1):
            dist = (0.5 * M.PROJ) / max(0.5, M.HORIZON - y)
            s = 6.2 - dist * 0.75 + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) * 1.1
            cv.px(x, y, ramp(ceil_ramp, clamp(int(round(s)), 1, 6)))
        floor_start = max(0, bot + 1)
        for y in range(floor_start, PLAY_H):
            dist = (0.5 * M.PROJ) / max(0.5, y - M.HORIZON)
            s = 8.8 - dist * 0.75 + (BAYER4[y & 3][x & 3] / 16.0 - 0.5) * 1.1
            cv.px(x, y, ramp(floor_ramp, clamp(int(round(s)), 1, 8)))
        tex = tex_cache.get(cell)
        if tex is None:
            tex = tex_cache["#"]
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


_GAMEPLAY_EXP_GRID = [
    ["#", "F", "B", "S", "C", "G", "B", "#"],
    ["#", None, None, None, None, None, "G", "#"],
    ["#", None, None, None, None, None, "C", "#"],
    ["#", None, None, None, None, None, "R", "#"],
    ["#", "B", "F", "S", "G", "C", "R", "#"],
]
_GAMEPLAY_EXP_TEX = {
    "#": ET.tex_boiler_plate,
    "F": ET.tex_forge_brick,
    "B": ET.tex_boiler_plate,
    "S": ET.tex_sluice_tile,
    "C": ET.tex_canal_grille,
    "G": ET.tex_furnace_grate,
    "R": ET.tex_reliquary_brick,
}

_BOSS_GRID = [
    ["#", "R", "W", "C", "W", "R", "W", "#"],
    ["#", None, None, None, None, None, "W", "#"],
    ["#", None, None, None, None, None, "C", "#"],
    ["#", None, None, None, None, None, "W", "#"],
    ["#", "W", "R", "W", "C", "R", "W", "#"],
]
_BOSS_TEX = {
    "#": ET.tex_spire_brick,
    "R": ET.tex_spire_marble,
    "W": ET.tex_spire_brick,
    "C": ET.tex_reactor_coil,
}


def _draw_message_line(cv, text, y=8):
    cv.rect(4, y, 5, y + 7, AMBER)
    cv.px(4, y, WHITE)
    cv.text(10, y, text[:36], CREAM, 1, shadow=INK, shadow_off=(1, 1))


def _draw_objective_line(cv, text, right=312, y=20, color=None):
    color = ramp("amber", 9) if color is None else color
    cv.text_right(right, y, text[:24], color, 1, shadow=INK)


def _draw_boss_bar(cv, phase=2, hp_pct=62):
    M.beveled_panel(cv, 30, 5, 289, 31, fill="slate", border="steel", fill_step=2, shadow=True)
    cv.text(40, 10, "THE WARDEN", CREAM, 1, shadow=INK, shadow_off=(1, 1))
    cv.text(128, 10, "BOSS PHASE %d / 3" % phase, ramp("crimson", 10), 1, shadow=INK, shadow_off=(1, 1))
    # phase pips (1..3)
    for i in range(3):
        px = 244 + i * 13
        active = (i + 1) == phase
        done = (i + 1) < phase
        fill = ramp("amber", 10) if active else (ramp("crimson", 7) if done else ramp("steel", 3))
        cv.rect(px, 9, px + 9, 18, fill)
        cv.frame(px, 9, px + 9, 18, ramp("steel", 7 if active else 3))
        cv.text(px + 3, 11, str(i + 1), INK if active or done else CREAM, 1)
    # HP well and segmented fill
    x0, y0, x1, y1 = 40, 21, 281, 27
    cv.rect(x0, y0, x1, y1, ramp("deep", 0))
    cv.hline(x0, x1, y0, ramp("deep", 2))
    cv.hline(x0, x1, y1, ramp("steel", 3))
    width = x1 - x0 - 1
    fill_w = int(width * clamp(hp_pct, 0, 100) / 100.0)
    for x in range(x0 + 1, x0 + 1 + fill_w):
        cv.px(x, y0 + 1, ramp("crimson", 12))
        cv.px(x, y0 + 2, ramp("crimson", 10))
        cv.px(x, y0 + 3, ramp("crimson", 8))
        cv.px(x, y0 + 4, ramp("crimson", 6))
        cv.px(x, y0 + 5, ramp("crimson", 3))
    # 66% and 33% phase thresholds
    for frac in (0.66, 0.33):
        tx = x0 + 1 + int(width * frac)
        for y in range(y0 + 1, y1):
            cv.px(tx, y, ramp("amber", 9) if y % 2 else INK)
        cv.px(tx, y0, ramp("amber", 12))
    cv.text_right(281, 10, "%d%%" % hp_pct, ramp("steel", 9), 1)
    return cv


def mockup_boss_arena():
    cv = Canvas(W, H, INK)
    view, zbuf = _render_grid_view(_BOSS_GRID, _BOSS_TEX, ceil_ramp="violet", floor_ramp="slate")
    # boss and adds (far to near)
    M._draw_billboard(view, ES.warden_frame("phase2_00"), 4.55, 2.5, 1.05, 2.25, 2.5, zbuf)
    M._draw_billboard(view, ES.striker_frame("alert_00"), 4.9, 1.55, 0.74, 2.25, 2.5, zbuf)
    M._draw_billboard(view, ES.striker_frame("walk_00"), 4.9, 3.45, 0.74, 2.25, 2.5, zbuf)
    cv.blit(view, 0, 0)
    # first-person weapon + crosshair
    cv.blit(ES.weapon_frame("hailcaster", "idle_00"), 128, 104)
    cv.blit(HUD.crosshair("normal"), 152, 76)
    # boss bar, message and level line
    _draw_boss_bar(cv, phase=2, hp_pct=62)
    _draw_message_line(cv, "WARDEN TELEGRAPH - SEEK COVER", y=36)
    _draw_objective_line(cv, "WARDEN'S CROWN", right=312, y=36, color=ramp("steel", 9))
    # expanded status bar
    bar = compose_expanded_status_bar(dict(
        health=72, weapon_name="HAILCASTER", weapon_slot=4,
        ammo={"rivet": 18, "shell": 6, "cell": 9, "charge": 2},
        keys=["amber", "verdigris", "cobalt"], score=12450,
    ))
    cv.blit(bar, 0, PLAY_H)
    return cv


def mockup_gameplay_expanded():
    cv = Canvas(W, H, INK)
    view, zbuf = _render_grid_view(_GAMEPLAY_EXP_GRID, _GAMEPLAY_EXP_TEX)
    # billboards far to near
    M._draw_billboard(view, ES.striker_frame("walk_00"), 5.0, 3.35, 0.80, 2.25, 2.5, zbuf)
    M._draw_billboard(view, ES.emplacement_frame("alert_00"), 4.5, 1.75, 0.58, 2.25, 2.5, zbuf)
    M._draw_billboard(view, ES.item_key_cobalt(False), 4.0, 2.95, 0.20, 2.25, 2.5, zbuf)
    M._draw_billboard(view, ES.item_ammo_cell(False), 3.35, 2.0, 0.18, 2.25, 2.5, zbuf)
    M._draw_billboard(view, ES.mechanism_valve(1), 3.0, 3.6, 0.44, 2.25, 2.5, zbuf)
    cv.blit(view, 0, 0)
    cv.blit(ES.weapon_frame("arclance", "idle_00"), 128, 104)
    cv.blit(HUD.crosshair("use"), 152, 76)
    _draw_message_line(cv, "ARC CELL +12", y=8)
    _draw_objective_line(cv, "SLUICE - VALVES 1/3", right=312, y=20)
    bar = compose_expanded_status_bar(dict(
        health=86, weapon_name="ARCLANCE", weapon_slot=2,
        ammo={"rivet": 24, "shell": 6, "cell": 12, "charge": 3},
        keys=["amber", "verdigris", "cobalt"], score=4280,
    ))
    cv.blit(bar, 0, PLAY_H)
    return cv


EXP_MOCKUPS = {
    "chapter_select_320x200.png": mockup_chapter_select,
    "boss_arena_320x200.png": mockup_boss_arena,
    "gameplay_expanded_320x200.png": mockup_gameplay_expanded,
}
EXP_MOCKUP_DESC = {
    "chapter_select_320x200.png": "Chapter Select mockup: three chapter rows with level lists, selected row bar/cursor and lock glyphs.",
    "boss_arena_320x200.png": "Boss arena mockup: The Warden phase 2 at the Beacon Spire reactor, boss phase bar, telegraph line, HAILCASTER overlay and expanded 5-weapon/4-ammo/5-key status bar.",
    "gameplay_expanded_320x200.png": "Expanded gameplay mockup: Undercroft sluice/forge scene with new enemies, mechanism and pickups, Arc Lance overlay and the expanded status bar.",
}


# ---------------------------------------------------------------------------
# SVG layouts (self-contained, inline CSS / embedded PNG data URIs)
# ---------------------------------------------------------------------------

def layout_status_bar_expanded():
    bar = compose_expanded_status_bar(dict(
        health=86, weapon_name="ARCLANCE", weapon_slot=2,
        ammo={"rivet": 24, "shell": 6, "cell": 12, "charge": 3},
        keys=["amber", "verdigris", "cobalt"], score=4280,
    ))
    uri = L._png_data_uri(bar, transparent_index=None)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 720" width="860" height="720" role="img" aria-label="Redoubt Phase 2 expanded status bar 320x32 layout">']
    parts.append(L._arrow_defs())
    parts.append(L._header("EXPANDED STATUS BAR - 320x32 (PHASE 2 PLAN)",
                           "5 weapons / 4 ammo fields / 5 keys. Blitted at (0, 168); example populated bar shown at 2x; planned .kui field and sprite slots below."))
    bx, by, bs = 110, 82, 2
    parts.append(f'<image x="{bx}" y="{by}" width="{320 * bs}" height="{32 * bs}" image-rendering="pixelated" href="{uri}"/>')
    mods = [
        ("VIT", 2, 55, L.C_GREEN),
        ("KEYS x5", 58, 151, L.C_AMBER),
        ("WEAPON + 4 AMMO", 154, 263, L.C_CYAN),
        ("SCORE", 266, 317, L.C_AMBER),
    ]
    for label, x0, x1, col in mods:
        rx = bx + x0 * bs
        rw = (x1 - x0 + 1) * bs
        parts.append(f'<rect x="{rx}" y="{by}" width="{rw}" height="{32 * bs}" fill="none" stroke="{col}" stroke-width="1.5"/>')
        parts.append(f'<text x="{rx + rw / 2}" y="{by - 12}" text-anchor="middle" font-family="{L.FONT}" font-size="10" font-weight="700" fill="{col}">{escape(label)}</text>')
        parts.append(f'<text x="{rx + rw / 2}" y="{by + 32 * bs + 14}" text-anchor="middle" font-family="{L.FONT}" font-size="9" fill="{L.C_DIM}">x {x0}-{x1}</text>')
    # key slot callouts
    for i, (kind, sx) in enumerate(zip(EXP_KEY_ORDER, EXP_KEY_SLOT_X)):
        rx = bx + sx * bs
        parts.append(f'<rect x="{rx + 2}" y="{by + EXP_KEY_SLOT_Y * bs + 2}" width="30" height="30" fill="none" stroke="{L.C_DIM}" stroke-width="1" stroke-dasharray="3 2"/>')
        parts.append(f'<text x="{rx + 17}" y="{by + (EXP_KEY_SLOT_Y + 17) * bs}" text-anchor="middle" font-family="{L.FONT}" font-size="8" fill="{L.C_TEXT}">{i}:{kind[:3]}</text>')
    # slot details table
    ty = 180
    parts.append(f'<rect x="24" y="{ty}" width="812" height="500" fill="{L.C_PANEL}" stroke="{L.C_STROKE}" stroke-width="1"/>')
    rows = [
        ("BASE", "hud/status_bar_expanded_320x32.png",
         "Opaque 320x32, blit at (0,168). Static panels VIT 2-55, KEYS 58-151, ARSENAL 154-263, SCORE 266-317. No baked emblem.",
         "docs/HUD.md section 10; FORMATS v2 section 13"),
        ("field 0", "vital, right ink x=49 y=183 (screen)", "8x8 digits, digits=3, label=\"VIT\" at (24,171); 0-100, text_cream, crimson step 10 when <= 25. Icon icon_vital_16x16.png @ (5,178).", "DESIGN-P2 section 6 field 0"),
        ("field 1", "ammo_rivet, right ink x=180 y=188", "8x8 digits, digits=3, label=\"RIV\" at (158,178); 0-999, crimson at 0. Renames the W1C magazine slot for the 4-ammo model.", "Tidecaster pool; DESIGN-P2 field 1"),
        ("field 2", "ammo_shell, right ink x=206 y=188", "8x8 digits, digits=3, label=\"SHL\" at (184,178); 0-999. Renames the W1C reserve slot for the 4-ammo model.", "Breacher + Flenser pool; DESIGN-P2 field 2"),
        ("field 12", "ammo_cell, right ink x=232 y=188", "8x8 digits, digits=3, label=\"CEL\" at (210,178); 0-999, crimson at 0. Free slot in the 5A 0-15 map.", "Arc Lance pool; new Phase 2 field"),
        ("field 13", "ammo_charge, right ink x=258 y=188", "8x8 digits, digits=3, label=\"CHG\" at (236,178); 0-999, crimson at 0. Free slot in the 5A 0-15 map.", "Hailcaster pool; new Phase 2 field"),
        ("field 3", "score, right ink x=313 y=183", "8x8 digits, digits=6 (zero-padded), label=\"SCORE\" at (270,171); 0-999999, text_cream.", "DESIGN-P2 field 3"),
        ("field 4", "weapon_name, x=158 y=171 (left)", "Uppercase 8x8 text, max 10 chars: TIDECASTER, BREACHER, ARCLANCE, FLENSER, HAILCASTER.", "DESIGN-P2 field 4"),
        ("field 5", "objective_level, right ink x=312 y=188", "Playfield HUD field (not status bar): uppercase 8x8, max 24 chars, amber step 9 with ink shadow; e.g. SLUICE - VALVES 1/3.", "DESIGN-P2 field 5"),
        ("field 11", "chapter_level, x=10 y=188 (left)", "Optional playfield chapter/level label, max 18 chars, steel step 9 with ink shadow; e.g. CH2 - SLUICE. Shares screen y with field 5 on the left side.", "DESIGN-P2 field 11"),
        ("fields 6-10", "key status text fallback", "Reserved by DESIGN-P2 section 6 for the five key status slots if a pack chooses text widgets; the frontend source plan uses sprite slots 0-4 instead.", "optional; no source changes needed"),
        ("sprite 0-4", "key slots amber/verdigris/crimson/cobalt/ivory", "Origins (62,180), (80,180), (98,180), (116,180), (134,180), 16x16. Each widget binds a 2-frame sprite_id (frame 0 empty silhouette, frame 1 held key) packed at import; W1C source PNGs stay separate 16x16 files.", "hud.sprite(i, frame) per SCRIPTING section 8.5"),
        ("sprite 5", "optional weapon pips", "Optional 5-frame pips sprite at (238,171) where frame n highlights weapon slot n; if omitted the five pip wells stay dark and field 4 carries the weapon identity.", "optional; uses sprite slot 5"),
        ("weapon", "[weapon_overlay] slots 0-4", "slot 0 weapon_tidecaster, 1 weapon_breacher, 2 weapon_arclance, 3 weapon_flenser, 4 weapon_hailcaster, all at (128,104). Frame order idle_00, fire_00, fire_01, recover_00 matches FORMATS section 13.4.", "optional per pack"),
        ("screens", "play, title, chapters, controls, volume, credits, pause, death, win", "chapters screen rows use ui_sel_chapters 0/1/2 plus BACK; message (10,8) max 36; prompt (10,154); flash over the playfield; crosshair normal/fire/hit/use at (152,76).", "DESIGN-P2 section 6; FORMATS section 13"),
        ("boss", "boss bar y 6-30 (mockup variant)", "Boss bar is a play-screen overlay: stage name, phase pips and segmented HP (thresholds 66%/33%). The boss mockup places its telegraph line at y 34 below the bar; the .kui prompt widget default remains (10,154).", "hud.prompt phase/telegraph cues"),
        ("anchors", ".kui text anchor math", "Art tables list ink edges. For .kui field widgets: right-aligned anchor x = ink edge + 3; left-aligned anchor x = ink left - 1 (8x8 font cell has 1 px left bearing and 2 px right bearing).", "FORMATS section 13.2"),
    ]
    y = ty + 22
    for name, left, dyn, note in rows:
        parts.append(f'<text x="34" y="{y}" font-family="{L.FONT}" font-size="10" font-weight="700" fill="{L.C_AMBER}">{escape(name)}</text>')
        parts.append(f'<text x="108" y="{y}" font-family="{L.FONT}" font-size="10" fill="{L.C_TEXT}">{escape(left)}</text>')
        y += 15
        chunks = [dyn[i:i + 112] for i in range(0, len(dyn), 112)]
        for chunk in chunks:
            parts.append(f'<text x="108" y="{y}" font-family="{L.FONT}" font-size="10" fill="{L.C_DIM}">{escape(chunk)}</text>')
            y += 13
        if note:
            parts.append(f'<text x="108" y="{y}" font-family="{L.FONT}" font-size="10" fill="{L.C_GREEN}">{escape(note)}</text>')
            y += 13
        parts.append(f'<line x1="32" y1="{y - 3}" x2="828" y2="{y - 3}" stroke="{L.C_STROKE}" stroke-width="1" stroke-opacity="0.5"/>')
        y += 5
    parts.append(f'<text x="24" y="706" font-family="{L.FONT}" font-size="10" fill="{L.C_DIM}">All coordinates are screen pixels (status-bar local y = screen y - 168). Field/sprite numbering follows generalist 5A docs/FORMATS.md v2 section 13 and content/redoubt/DESIGN-P2.md section 6; no content/*.kui file is edited in Wave 5B.</text>')
    parts.append('</svg>')
    return "\n".join(parts)


# Loombright art-direction scaffolding board (Wave 5B; full package lands in 6C).
LOOMBRIGHT_RAMPS = [
    ("loom_bone", "ivory warp and bleached cloth", ["#1d1812", "#57493a", "#9d8a6f", "#d8c8a8", "#f6efdc"]),
    ("brass", "machine brass, gears, spindles", ["#2a1d0a", "#6d4d18", "#b78b2e", "#e8c25e", "#fff0b8"]),
    ("indigo", "night-mill walls and deep shadow", ["#070a18", "#161e3c", "#2c3b6e", "#5769a6", "#a8b8e0"]),
    ("patina", "aged copper and verdigris trim", ["#081c17", "#1c4f43", "#3c8875", "#7ec2ac", "#d2f4e6"]),
    ("candle", "warm lamp and lantern glow", ["#2c1c06", "#7e4e12", "#d08f2c", "#f7c964", "#fff2c8"]),
    ("wool_red", "madder-dyed wool and danger accents", ["#2a0a0c", "#701c20", "#b13c34", "#e07a64", "#ffd0c0"]),
    ("spindle", "spindle steel and pewter mechanics", ["#0c1116", "#2b3844", "#5d6d7c", "#9db0c0", "#e2edf4"]),
    ("sage", "dye-vat green and herbs", ["#101a10", "#2c4424", "#57793f", "#92b46a", "#d7ecc0"]),
    ("plum", "dye-violet shadows and dusk", ["#150d20", "#35244c", "#5f447f", "#9573b2", "#dcc8ec"]),
    ("linen", "pale cloth, parchment, thread", ["#2a241c", "#6f624c", "#b3a284", "#e4d8bc", "#fff8e8"]),
    ("soot", "smoke, charcoal, oil", ["#080808", "#222222", "#474645", "#7d7a74", "#bdb8ac"]),
    ("oak", "loom beams, floorboards, handles", ["#1c0e07", "#4c2814", "#8a5228", "#c78d55", "#f1c99a"]),
    ("mist", "cool haze and window light", ["#101a22", "#324a58", "#64818f", "#a5c0ca", "#f0f8fa"]),
    ("gold", "silk thread and achievement trim", ["#2a2008", "#7a5c14", "#c69a2e", "#f0cc62", "#fff4c4"]),
    ("rose", "dusty rose dye and lantern glass", ["#241016", "#5e2c34", "#9a5763", "#cf8d96", "#f7d3d8"]),
    ("ink", "system: void, ink, text, accent", ["#000000", "#0b0e12", "#1c2430", "#8a9aac", "#f8f2e4"]),
]


def layout_loombright_art_direction():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 660" width="880" height="660" role="img" aria-label="Loombright art direction scaffolding">']
    parts.append(L._arrow_defs())
    parts.append(L._header("LOOMBRIGHT - ART DIRECTION SCAFFOLDING (WAVE 5B)",
                           "Original turn-based, non-violent, keyboard-only first-person puzzle-adventure in an automaton loom-mill. Full palette, fonts and sprites land in Wave 6C."))
    # direction notes
    notes = [
        ("SETTING", "A sleeping automaton loom-mill: timber warp beams, brass spindles, indigo dyeworks, candle lanterns, pale cloth."),
        ("PALETTE", "16 ramps x 16 steps + 16 system entries (256 indexed), own Loombright .kpal; no Redoubt palette reuse."),
        ("MOTIFS", "Warp/weft grid, shuttle chevron, thread spindle, clock gear, loom comb, lantern frame; no weapons or gore."),
        ("FONTS", "Own 8x8 UI cell (ASCII 32-126, serif-less loom-cut) and 16x16 HUD digits; no third-party outlines."),
        ("SCREENS", "Title, Chapter Select, Controls, Credits, Pause incl. Reset Chamber, Win, chamber HUD with no crosshair/weapon overlay."),
        ("TONE", "Warm candle vs cool indigo; calm, patient, tactile; colour never the only cue (shape + pattern + label)."),
    ]
    ny = 74
    parts.append(f'<rect x="24" y="{ny - 4}" width="832" height="106" fill="{L.C_PANEL}" stroke="{L.C_STROKE}" stroke-width="1"/>')
    for i, (k, v) in enumerate(notes):
        yy = ny + 14 + i * 16
        parts.append(f'<text x="36" y="{yy}" font-family="{L.FONT}" font-size="10" font-weight="700" fill="{L.C_AMBER}">{escape(k)}</text>')
        parts.append(f'<text x="118" y="{yy}" font-family="{L.FONT}" font-size="10" fill="{L.C_TEXT}">{escape(v)}</text>')
    # palette scaffold: 16 ramps x 5 stops
    py = 196
    parts.append(f'<text x="24" y="{py - 8}" font-family="{L.FONT}" font-size="11" font-weight="700" fill="{L.C_AMBER}">PLANNED PALETTE SCAFFOLD - 16 RAMPS (5 STOPS SHOWN OF 16, FULL .kpal IN 6C)</text>')
    for i, (name, use, stops) in enumerate(LOOMBRIGHT_RAMPS):
        col = i % 2
        row = i // 2
        x = 24 + col * 420
        y = py + row * 34
        parts.append(f'<rect x="{x}" y="{y}" width="404" height="28" fill="{L.C_PANEL}" stroke="{L.C_STROKE}" stroke-width="1"/>')
        parts.append(f'<text x="{x + 6}" y="{y + 12}" font-family="{L.FONT}" font-size="9" font-weight="700" fill="{L.C_TEXT}">{escape(name)}</text>')
        parts.append(f'<text x="{x + 6}" y="{y + 23}" font-family="{L.FONT}" font-size="8" fill="{L.C_DIM}">{escape(use[:44])}</text>')
        for j, hexcol in enumerate(stops):
            sx = x + 236 + j * 33
            parts.append(f'<rect x="{sx}" y="{y + 4}" width="30" height="20" fill="{hexcol}" stroke="#0b0f14" stroke-width="1"/>')
            if j in (0, 4):
                parts.append(f'<text x="{sx + 15}" y="{y + 17}" text-anchor="middle" font-family="{L.FONT}" font-size="7" fill="{"#0b0f14" if j == 4 else "#f2e8cc"}">{hexcol}</text>')
    # font-cell scaffold
    fy = 486
    parts.append(f'<rect x="24" y="{fy}" width="832" height="150" fill="{L.C_PANEL}" stroke="{L.C_STROKE}" stroke-width="1"/>')
    parts.append(f'<text x="36" y="{fy + 18}" font-family="{L.FONT}" font-size="11" font-weight="700" fill="{L.C_AMBER}">FONT CELL SCAFFOLD</text>')
    # 8x8 UI cell diagram at 6x
    gx, gy, cs = 44, fy + 34, 6
    for r in range(8):
        for c in range(8):
            fill = "#1a2532" if (r == 7) else "#101a24"
            parts.append(f'<rect x="{gx + c * cs}" y="{gy + r * cs}" width="{cs}" height="{cs}" fill="{fill}" stroke="{L.C_STROKE}" stroke-width="0.5"/>')
    # representative glyph ink (loom "L" style) in cell rows 0-6 cols 1-5
    for r in range(7):
        for c in range(5):
            if c == 0 or r == 6:
                parts.append(f'<rect x="{gx + (c + 1) * cs}" y="{gy + r * cs}" width="{cs}" height="{cs}" fill="#f6efdc"/>')
    parts.append(f'<text x="{gx}" y="{gy + 8 * cs + 14}" font-family="{L.FONT}" font-size="9" fill="{L.C_DIM}">8x8 cell, ink 5x7 (+row 7 descenders), advance 8, 40 cols</text>')
    # 16x16 HUD digit cell diagram at 4x
    hx, hy, hs = 330, fy + 34, 4
    parts.append(f'<rect x="{hx}" y="{hy}" width="{16 * hs}" height="{16 * hs}" fill="#101a24" stroke="{L.C_AMBER}" stroke-width="1"/>')
    for r in range(14):
        for c in range(10):
            if (c == 0 or c == 9) and r not in (0, 13) or r in (0, 13) and 1 <= c <= 8:
                parts.append(f'<rect x="{hx + (c + 3) * hs}" y="{hy + (r + 1) * hs}" width="{hs}" height="{hs}" fill="#f6efdc"/>')
    parts.append(f'<text x="{hx}" y="{hy + 16 * hs + 14}" font-family="{L.FONT}" font-size="9" fill="{L.C_DIM}">16x16 HUD cell (2x), ink 10x14 at offset (2,0)</text>')
    parts.append(f'<text x="620" y="{fy + 42}" font-family="{L.FONT}" font-size="9" fill="{L.C_TEXT}">No third-party fonts or art.</text>')
    parts.append(f'<text x="620" y="{fy + 58}" font-family="{L.FONT}" font-size="9" fill="{L.C_TEXT}">Palette names are the 5B proposal;</text>')
    parts.append(f'<text x="620" y="{fy + 74}" font-family="{L.FONT}" font-size="9" fill="{L.C_TEXT}">6C authors the indexed .kpal and</text>')
    parts.append(f'<text x="620" y="{fy + 90}" font-family="{L.FONT}" font-size="9" fill="{L.C_TEXT}">bitmap font sheets with credits rows.</text>')
    parts.append(f'<text x="24" y="650" font-family="{L.FONT}" font-size="9" fill="{L.C_DIM}">Scaffolding board only: original direction, proposed ramps and cell metrics. Full Loombright art package: Wave 6C (agent/frontend/keel-p2-loombright-art).</text>')
    parts.append('</svg>')
    return "\n".join(parts)


EXP_LAYOUTS = {
    "status_bar_expanded_320x32.svg": layout_status_bar_expanded,
    "loombright_art_direction.svg": layout_loombright_art_direction,
}
EXP_LAYOUT_DESC = {
    "status_bar_expanded_320x32.svg": "Annotated Phase 2 expanded status bar: embedded example PNG, module boxes, and planned .kui field/sprite slots for 5 weapons, 4 ammo fields and 5 keys.",
    "loombright_art_direction.svg": "Loombright art-direction scaffolding board: direction notes, proposed 16-ramp palette stops and 8x8/16x16 font-cell plan for Wave 6C.",
}


# ---------------------------------------------------------------------------
# Expansion review contact sheet (not a runtime asset)
# ---------------------------------------------------------------------------

def build_overview_expansion(walls, doors, enemies, weapons, items, mechanisms, fx, extras):
    cv = Canvas(960, 840, A.ramp("deep", 1))
    for y in range(cv.h):
        for x in range(cv.w):
            if (x + y) % 2 == 0 and hash2(x, y, 1901) < 50:
                cv.px(x, y, A.ramp("deep", 2))
    cv.frame(0, 0, 959, 839, A.ramp("steel", 4))
    cv.frame(1, 1, 958, 838, INK)
    cv.text(16, 10, "REDOUBT PHASE 2 EXPANSION - SOURCE ART CONTACT SHEET", CREAM, 2, shadow=INK, shadow_off=(2, 2))
    cv.text_right(944, 10, "WAVE 5B | CC0-1.0 | 320x200", AMBER, 1)

    y = 46
    cv.text(16, y, "WALL TEXTURES 64x64 (%d)" % len(walls), AMBER, 1)
    y += 14
    for i, tex in enumerate(walls.values()):
        gx = 16 + (i % 8) * 72
        gy = y + (i // 8) * 72
        cv.rect(gx - 1, gy - 1, gx + 64, gy + 64, INK)
        cv.blit(tex, gx, gy)
    y += 2 * 72 + 6

    cv.text(16, y, "DOORS 64x64 (%d)" % len(doors), AMBER, 1)
    y += 14
    for i, tex in enumerate(doors.values()):
        gx = 16 + i * 72
        cv.rect(gx - 1, y - 1, gx + 64, y + 64, INK)
        cv.blit(tex, gx, y)
    y += 72 + 10

    cv.text(16, y, "ENEMIES (%d sets) - EMPLACEMENT / STRIKER / MORTAR / WARDEN" % len(enemies), AMBER, 1)
    y += 14
    picks = {"emplacement": ("idle_00", "alert_00", "attack_01", "death_02"),
             "striker": ("idle_00", "alert_00", "attack_01", "death_02"),
             "mortar": ("idle_00", "telegraph_01", "attack_00", "death_02"),
             "warden": ("phase1_00", "phase2_00", "phase3_00", "summon_00")}
    gx = 16
    for en in ("emplacement", "striker", "mortar", "warden"):
        for fr in picks[en]:
            c = enemies[(en, fr)]
            cv.rect(gx - 1, y - 1, gx + c.w, y + c.h, INK)
            cv.blit(c, gx, y, transparent=0)
            gx += c.w + 3
    y += 70

    cv.text(16, y, "WEAPONS (%d sets x 4 frames) - ARCLANCE / FLENSER / HAILCASTER" % len(weapons), AMBER, 1)
    y += 14
    idx = 0
    for name in ("arclance", "flenser", "hailcaster"):
        for fr in ("idle_00", "fire_00", "fire_01", "recover_00"):
            c = weapons[(name, fr)]
            gx = 16 + idx * 68
            cv.rect(gx - 1, y - 1, gx + 64, y + 64, INK)
            cv.blit(c, gx, y, transparent=0)
            idx += 1
    y += 70

    cv.text(16, y, "ITEMS (%d sets x 2) + 5 KEY HUD ICONS" % len(items), AMBER, 1)
    y += 14
    gx = 16
    for name, frames in items.items():
        for fr in frames:
            cv.rect(gx - 1, y - 1, gx + 32, y + 32, INK)
            cv.blit(fr, gx, y, transparent=0)
            gx += 35
    for kind in EXP_KEY_ORDER:
        c = S.icon_key(kind)
        cv.rect(gx - 1, y - 1, gx + 16, y + 16, INK)
        cv.blit(c, gx, y, transparent=0)
        gx += 19
    y += 42

    cv.text(16, y, "MECHANISMS (%d sets)" % len(mechanisms), AMBER, 1)
    y += 14
    gx = 16
    for name, frames in mechanisms.items():
        for fr in frames:
            cv.rect(gx - 1, y - 1, gx + fr.w, y + fr.h, INK)
            cv.blit(fr, gx, y, transparent=0)
            gx += fr.w + 3
        gx += 3
    y += 54

    cv.text(16, y, "FX (%d sets) AND EXPANDED STATUS BAR" % len(fx), AMBER, 1)
    y += 14
    gx = 16
    for name, frames in fx.items():
        for fr in frames:
            cv.rect(gx - 1, y - 1, gx + fr.w, y + fr.h, INK)
            cv.blit(fr, gx, y, transparent=0)
            gx += fr.w + 4
    gx += 10
    bar = extras.get("bar")
    if bar is not None:
        cv.rect(gx - 1, y - 1, gx + bar.w, y + bar.h, INK)
        cv.blit(bar, gx, y, transparent=0)
    y += 46

    cv.text(16, y, "MOCKUPS 320x200 (HALF SCALE) - CHAPTER SELECT / BOSS ARENA / GAMEPLAY EXPANDED", AMBER, 1)
    y += 14
    mx = 16
    for key in ("chapter_select_320x200.png", "boss_arena_320x200.png", "gameplay_expanded_320x200.png"):
        src = extras[key]
        cv.rect(mx - 1, y - 1, mx + 160, y + 100, A.ramp("steel", 3))
        for sy in range(0, src.h, 2):
            for sx in range(0, src.w, 2):
                cv.px(mx + sx // 2, y + sy // 2, src.get(sx, sy))
        mx += 170
    y += 116
    cv.text(16, y, "REVIEW CONTACT SHEET - NOT A RUNTIME ASSET - REGENERATE WITH assets/source/art/tools/generate_art.py --write", ramp("steel", 9), 1)
    return cv
