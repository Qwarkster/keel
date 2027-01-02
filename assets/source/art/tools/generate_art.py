"""Deterministic generator for the Redoubt W1C original source art package.

Usage:
    python3 -B assets/source/art/tools/generate_art.py --write
    python3 -B assets/source/art/tools/generate_art.py --check

--write regenerates every source asset, manifest.json and the review preview.
--check re-renders in memory and fails if any committed byte differs or if a
stale generated file exists. Pure standard library; deterministic; no clocks.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
TOOLS_DIR = Path(__file__).resolve().parent
ART_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import artlib as A  # noqa: E402
import textures as TX  # noqa: E402
import sprites as S  # noqa: E402
import hud as HUD  # noqa: E402
import mockups as M  # noqa: E402
import layouts as L  # noqa: E402
import exp_textures as ET  # noqa: E402
import exp_sprites as ES  # noqa: E402
import exp_screens as X  # noqa: E402
import loom_artlib as LA  # noqa: E402
import loom_textures as LT  # noqa: E402
import loom_sprites as LS  # noqa: E402
import loom_screens as LX  # noqa: E402

GENERATED_ON = "2026-12-30"
LICENSE = "CC0-1.0"

# ---------------------------------------------------------------------------
# Asset catalogs (descriptions double as provenance and manifest metadata)
# ---------------------------------------------------------------------------

WALL_DESC = {
    "wall_beacon_brick": "Chalk beacon-masonry brick wall; carved chevrons, damp streaks, lichen.",
    "wall_slate_block": "Cold slate blocks with iron tie plates at seams and wet streaks.",
    "wall_rust_plate": "Riveted rusted iron bulkhead plates with patina and stamped centre recesses.",
    "wall_steel_grate": "Steel ventilation grate with vertical bars, cross ties and dark interior.",
    "wall_verdigris_tile": "Glazed verdigris ceramic tiles with grout, cracked tiles and glaze highlights.",
    "wall_moss_stone": "Weathered sea-wall fieldstone with heavy lichen and moss drape.",
    "wall_signal_panel": "Signal station control panel: gauge, indicator lamps, toggles, louvres, conduit.",
    "wall_beacon_inset": "Carved stone niche with caged amber beacon lamp and chevron plaque.",
}
DOOR_DESC = {
    "door_iron": "Standard riveted iron door with recessed panels, ring handle, lock plate and amber status lamp.",
    "door_key_amber": "Amber-keyed door with diamond lock plate and amber slits (shape code: diamond).",
    "door_key_verdigris": "Verdigris-keyed door with circular ring lock plate (shape code: ring).",
    "door_key_crimson": "Crimson-keyed door with chevron shield lock plate (shape code: shield/chevron).",
    "door_exit": "Exit gate: double steel leaves, beacon ring window, hazard chevrons and green ready lamp.",
    "door_secret": "Hidden panel integrated into beacon brick with subtle seam, dust dither and tiny chevron sigil.",
}
FLOOR_DESC = {
    "floor_slate": "Dark slate flagstones with damp sheen and puddle dithers.",
    "floor_steel_plate": "Riveted steel deck plates with raised diamond tread studs and rust wear.",
    "floor_grate": "Steel floor grating with dark pit below and verdigris drips.",
    "floor_wet_stone": "Wet stone paving with reflective puddles and cool glints.",
}
CEILING_DESC = {
    "ceiling_timber": "Dark timber planks with grain, knots, iron nails and a cross beam.",
    "ceiling_vault": "Coffered stone vault ceiling with recessed panels and central stone bosses.",
    "ceiling_grate": "Dark steel ceiling grating with greenish depth below.",
    "ceiling_skylight": "Frosted skylight panes in a steel mullion grid with ice glints and leaded chevrons.",
}
ITEM_DESC = {
    "item_medkit": "Field medkit tin with crimson plus, steel clasps and handle (+25 VIT pickup).",
    "item_stim": "Brine stim injector vial with green dose and amber band (+10 VIT pickup).",
    "item_ammo_rivet": "Rivet tin with three brass cartridges and verdigris chevron label (+16 Tidecaster ammo).",
    "item_ammo_shell": "Breacher shell crate with three crimson shells (+6 Breacher shells).",
    "item_key_amber": "Amber cargo key: diamond bow (shape code), amber shaft and teeth.",
    "item_key_verdigris": "Verdigris archive key: circular ring bow (shape code), verdigris shaft and teeth.",
    "item_key_crimson": "Crimson beacon key: shield/chevron bow (shape code), crimson shaft and teeth.",
    "item_treasure_seal": "Tide Seal medallion treasure: verdigris and amber seal with beacon chevron and ribbon (+500 score).",
    "item_treasure_coins": "Stack of salvage coins with leaning coin and chevron stamp (+100 score).",
    "item_weapon_tidecaster": "Tidecaster weapon pickup icon (diagonal mini rivet projector).",
    "item_weapon_breacher": "Breacher weapon pickup icon (upright twin-bore scatter projector).",
    "item_beacon_core": "Beacon Core objective pickup: caged glowing amber orb with steel and verdigris base.",
}
WEAPON_DESC = {
    "tidecaster": "Tidecaster first-person rivet projector",
    "breacher": "Breacher first-person twin-bore scatter projector",
}
WEAPON_FRAME_DESC = {
    "idle_00": "idle frame (muzzle at rest)",
    "fire_00": "muzzle flash peak with recoil",
    "fire_01": "flash decay, smoke and ejected casing",
    "recover_00": "recoil settle with smoke wisps",
}
FX_DESC = {
    "fx_bolt": "Enemy rivet bolt projectile 2-frame glow/trail",
    "fx_hitspark": "Hitscan impact spark 2-frame burst",
    "fx_puff": "Dust/smoke puff 2-frame burst",
}
SENTINEL_ROLE = {
    "idle_00": "idle frame 0 (breathing rest)",
    "idle_01": "idle frame 1 (1 px settle)",
    "walk_00": "walk frame 0 (left foot lifted, lean right)",
    "walk_01": "walk frame 1 (right foot lifted, lean left)",
    "alert_00": "alert frame (visor bright, weapon raised, rays)",
    "attack_00": "attack wind-up (muzzle charge ring)",
    "attack_01": "attack discharge (muzzle star burst and smoke)",
    "hurt_00": "hurt recoil (lean back, crimson sparks, dim visor)",
    "death_00": "death frame 0 (buckling to knees, weapon dropped)",
    "death_01": "death frame 1 (collapsed forward)",
    "death_02": "death frame 2 (final wreckage pile with embers)",
}
HOUND_ROLE = {
    "idle_00": "idle (standing, jaw closed)",
    "walk_00": "walk frame 0 (left stride, tail raised)",
    "walk_01": "walk frame 1 (right stride)",
    "alert_00": "alert (ears up, raised head, eyes bright)",
    "attack_00": "attack lunge frame 0 (jaws wide, ears back)",
    "attack_01": "attack bite frame 1 (impact spark)",
    "hurt_00": "hurt recoil (head turned, sparks)",
    "death_00": "death frame 0 (legs folding, head dropping)",
    "death_01": "death frame 1 (lying on side, jaw slack)",
    "death_02": "death frame 2 (carcass wreckage with embers)",
}
HUD_DESC = {
    "hud/status_bar_320x32.png": "Status bar base: frame, five panels, static labels, value wells, key slots, vital icon and idle emblem.",
    "hud/crosshair_normal_16x16.png": "Crosshair normal: 4 cream ticks + amber centre dot with ink drop shadow.",
    "hud/crosshair_fire_16x16.png": "Crosshair firing: ticks pushed outward, open centre with amber corner dots.",
    "hud/crosshair_hit_16x16.png": "Crosshair hit confirm: cardinals + diagonal amber slashes and white centre.",
    "hud/crosshair_use_16x16.png": "Crosshair use: cardinals + amber corner brackets and green centre.",
    "hud/icon_vital_16x16.png": "Vital heart icon with pulse line and crimson shading.",
    "hud/icon_key_empty_16x16.png": "Empty key slot silhouette icon.",
    "hud/icon_key_amber_16x16.png": "Amber key HUD icon (diamond bow).",
    "hud/icon_key_verdigris_16x16.png": "Verdigris key HUD icon (ring bow).",
    "hud/icon_key_crimson_16x16.png": "Crimson key HUD icon (shield bow).",
    "hud/emblem_idle_28x28.png": "Beacon Seal emblem idle: amber chevrons on steel and verdigris ring.",
    "hud/emblem_ready_28x28.png": "Beacon Seal emblem ready: signal-green chevrons with halo dots.",
    "hud/emblem_alert_28x28.png": "Beacon Seal emblem alert: crimson chevrons with diagonal slashes.",
    "hud/overlay_damage_320x200.png": "Transparent indexed crimson dither vignette for damage and low-health pulse.",
    "hud/overlay_dim_320x200.png": "Transparent indexed 50 percent 1 px checker dim overlay for pause and menus.",
}
MOCKUP_DESC = {
    "title_320x200.png": "Title screen mockup: dusk Redoubt beacon-tower vista, logo lockup, Start/Controls/Volume/Credits menu.",
    "menu_controls_320x200.png": "Controls screen mockup: keycap list and action labels.",
    "menu_volume_320x200.png": "Volume screen mockup: Master/Music/SFX 10-segment meters and selected-row state.",
    "menu_credits_320x200.png": "Credits screen mockup: original-work, licence and no-third-party copy.",
    "gameplay_320x200.png": "Gameplay reference layout: mockup room with source textures/sprites, weapon, crosshair, pickup message and populated status bar.",
    "pause_320x200.png": "Pause mockup: dim overlay, PAUSED panel and resume/restart/controls/quit rows.",
    "death_320x200.png": "Death screen mockup: SIGNAL LOST, alert emblem 3x, stats panel and RETRY/TITLE.",
    "win_320x200.png": "Win screen mockup: BEACON RELIT dawn vista, result stats and CONTINUE/TITLE.",
}
LAYOUT_DESC = {
    "layout_reference_320x200.svg": "Annotated 320x200 screen zone map: playfield, status bar, margins, message line, crosshair and weapon anchors.",
    "status_bar_320x32.svg": "Annotated status bar module layout with embedded example bar, exact slot coordinates and state notes.",
    "crosshair_states_16x16.svg": "Annotated crosshair states at 6x with shape cues, colours and priority order.",
    "menu_flow.svg": "Screen state and menu flow diagram: title, sub-menus, playing, pause, death, win and HUD overlays.",
}

SENTINEL_FRAMES = ["idle_00", "idle_01", "walk_00", "walk_01", "alert_00", "attack_00",
                   "attack_01", "hurt_00", "death_00", "death_01", "death_02"]
HOUND_FRAMES = ["idle_00", "walk_00", "walk_01", "alert_00", "attack_00", "attack_01",
                "hurt_00", "death_00", "death_01", "death_02"]
WEAPON_FRAMES = ["idle_00", "fire_00", "fire_01", "recover_00"]
ITEM_NAMES = list(S.ITEM_FUNCS.keys())


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def _png(canvas, transparent):
    return A.encode_png_indexed(canvas.w, canvas.h, canvas.p, transparent_index=0 if transparent else None)


# ---------------------------------------------------------------------------
# Review preview (not a runtime asset)
# ---------------------------------------------------------------------------

def build_overview(textures, sentinel, hound, weapons, items, hud_canvases, mockups):
    cv = A.Canvas(960, 830, A.ramp("deep", 1))
    # subtle background dither
    for y in range(cv.h):
        for x in range(cv.w):
            if (x + y) % 2 == 0 and A.hash2(x, y, 901) < 60:
                cv.px(x, y, A.ramp("deep", 2))
    cv.frame(0, 0, 959, 829, A.ramp("steel", 4))
    cv.frame(1, 1, 958, 828, A.INK)
    cv.text(16, 12, "REDOUBT - ORIGINAL SOURCE ART PACKAGE", A.CREAM, 2, shadow=A.INK, shadow_off=(2, 2))
    cv.text_right(944, 18, "KEEL W1C | CC0-1.0 | 320x200", A.AMBER, 1)

    # textures 11 x 2
    cv.text(16, 44, "TEXTURES - 64x64 (22)", A.AMBER, 1)
    for i, (name, tex) in enumerate(textures.items()):
        gx = 16 + (i % 11) * 68
        gy = 58 + (i // 11) * 68
        cv.rect(gx - 1, gy - 1, gx + 64, gy + 64, A.INK)
        cv.blit(tex, gx, gy)

    # palette 16x16
    cv.text(784, 44, "PALETTE 256", A.AMBER, 1)
    for i in range(256):
        gx = 784 + (i % 16) * 10
        gy = 58 + (i // 16) * 10
        cv.rect(gx, gy, gx + 8, gy + 8, i)
    cv.text(784, 224, "16 RAMPS x 16 + 16 SYSTEM", A.ramp("steel", 8), 1)

    # enemies: sentinel scaled 2x
    cv.text(16, 208, "SENTINEL - 48x64 FRAMES (2x)", A.AMBER, 1)
    for i, key in enumerate(["idle_00", "walk_00", "attack_01", "hurt_00", "death_02"]):
        gx = 16 + i * 100
        gy = 224
        cv.rect(gx - 1, gy - 1, gx + 97, gy + 128, A.ramp("deep", 0))
        cv.blit(sentinel[key], gx, gy, transparent=0, scale_x=2, scale_y=2)
    cv.text(524, 208, "HOUND - 48x48 FRAMES (2x)", A.AMBER, 1)
    for i, key in enumerate(["idle_00", "alert_00", "attack_00", "death_01"]):
        gx = 524 + i * 100
        gy = 224
        cv.rect(gx - 1, gy - 1, gx + 97, gy + 97, A.ramp("deep", 0))
        cv.blit(hound[key], gx, gy, transparent=0, scale_x=2, scale_y=2)
    cv.text(524, 332, "ITEMS - 32x32 (IDLE)", A.AMBER, 1)
    for i, name in enumerate(ITEM_NAMES):
        gx = 524 + i * 34
        gy = 348
        cv.rect(gx - 1, gy - 1, gx + 32, gy + 32, A.ramp("deep", 0))
        cv.blit(items[name][0], gx, gy)

    # weapons 8 x 64
    cv.text(16, 368, "WEAPONS - 64x64 FRAMES (TIDECASTER / BREACHER)", A.AMBER, 1)
    idx = 0
    for wname in ("tidecaster", "breacher"):
        for frame in WEAPON_FRAMES:
            gx = 16 + idx * 68
            gy = 384
            cv.rect(gx - 1, gy - 1, gx + 64, gy + 64, A.ramp("deep", 0))
            cv.blit(weapons[(wname, frame)], gx, gy)
            idx += 1

    # HUD bar scaled 2x + crosshairs + emblems
    cv.text(16, 456, "HUD - STATUS BAR 320x32 (2x) / CROSSHAIRS 16x16 (2x) / EMBLEMS 28x28 (2x)", A.AMBER, 1)
    cv.rect(15, 469, 656, 536, A.INK)
    cv.blit(hud_canvases["bar"], 16, 470, transparent=0, scale_x=2, scale_y=2)
    for i, key in enumerate(("normal", "fire", "hit", "use")):
        gx = 676 + i * 36
        gy = 470
        cv.rect(gx - 1, gy - 1, gx + 32, gy + 32, A.ramp("deep", 0))
        cv.blit(hud_canvases["cross_" + key], gx, gy, transparent=0, scale_x=2, scale_y=2)
    for i, st in enumerate(("idle", "ready", "alert")):
        gx = 676 + i * 62
        gy = 512
        cv.rect(gx - 1, gy - 1, gx + 56, gy + 56, A.ramp("deep", 0))
        cv.blit(hud_canvases["emblem_" + st], gx, gy, transparent=0, scale_x=2, scale_y=2)

    # mockups half-scale: 5 in row 1, 3 in row 2
    cv.text(16, 548, "320x200 MOCKUPS - TITLE / CONTROLS / VOLUME / CREDITS / GAMEPLAY / PAUSE / DEATH / WIN", A.AMBER, 1)
    order = ["title_320x200.png", "menu_controls_320x200.png", "menu_volume_320x200.png",
             "menu_credits_320x200.png", "gameplay_320x200.png", "pause_320x200.png",
             "death_320x200.png", "win_320x200.png"]
    for i, name in enumerate(order):
        col = i % 5
        row = i // 5
        gx = 16 + col * 188
        gy = 564 + row * 124
        cv.rect(gx - 1, gy - 1, gx + 161, gy + 101, A.ramp("steel", 3))
        # half-scale blit
        src = mockups[name]
        for sy in range(0, src.h, 2):
            for sx in range(0, src.w, 2):
                cv.px(gx + sx // 2, gy + sy // 2, src.get(sx, sy))
    cv.text(16, 814, "REVIEW CONTACT SHEET - NOT A RUNTIME ASSET - REGENERATE WITH assets/source/art/tools/generate_art.py --write", A.ramp("steel", 9), 1)
    return cv


# ---------------------------------------------------------------------------
# Build every asset in memory
# ---------------------------------------------------------------------------

def build_all():
    """Return (files, manifest_bytes) where files is {relative_path: bytes}."""
    files = {}
    assets = []  # manifest entries

    def add_png(rel, canvas, kind, desc, transparent, group=None, extra=None):
        data = _png(canvas, transparent)
        files[rel] = data
        entry = {
            "path": rel, "kind": kind, "format": "png-indexed", "bit_depth": 8,
            "w": canvas.w, "h": canvas.h, "transparent": bool(transparent),
            "palette": "redoubt-256", "description": desc,
            "bytes": len(data), "sha256": sha256_hex(data),
        }
        if group:
            entry["group"] = group
        if extra:
            entry.update(extra)
        assets.append(entry)
        return entry

    def add_bytes(rel, data, kind, desc, fmt, extra=None):
        files[rel] = data
        entry = {
            "path": rel, "kind": kind, "format": fmt,
            "description": desc, "bytes": len(data), "sha256": sha256_hex(data),
        }
        if extra:
            entry.update(extra)
        assets.append(entry)
        return entry

    # ---- palette ----
    pal_json = (json.dumps(A.palette_json_document(), indent=2, sort_keys=False) + "\n").encode("utf-8")
    add_bytes("palette/palette.json", pal_json, "palette", "Redoubt 256-colour palette metadata: 16 system colours and 15 sixteen-step ramps.", "json", {"entries": 256})
    add_png("palette/palette.png", A.draw_palette_strip(), "palette", "256x1 indexed palette strip; pixel x maps to palette index x.", False)
    add_png("palette/palette_sheet.png", A.draw_palette_sheet(), "palette", "Labeled palette swatch sheet showing all 16 ramps and system colours.", False)
    gpl = A.palette_gpl().encode("utf-8")
    add_bytes("palette/palette.gpl", gpl, "palette", "GIMP/Aseprite palette swatch file for authoring in external pixel tools.", "gimp-palette")

    # ---- fonts ----
    add_png("fonts/font_ui_8x8.png", A.draw_font_ui_sheet(), "font", "Original bitmap UI font: ASCII 32-126 in 16x6 cells of 8x8 px, white ink on transparent.", True)
    add_png("fonts/font_hud_16x16.png", A.draw_font_hud_sheet(), "font", "Pre-scaled 2x HUD font sheet (16x16 cells) for digits and signs: 0123456789+-x/%:.", True)
    font_metrics = {
        "schema": "keel.font-metrics.v1",
        "license": LICENSE,
        "fonts": {
            "ui": {
                "file": "fonts/font_ui_8x8.png", "image_size": [128, 48], "cell": [8, 8],
                "columns": 16, "rows": 6, "first_codepoint": 32, "last_codepoint": 126,
                "advance": 8, "glyph_ink": [5, 7], "ink_offset_in_cell": [1, 0],
                "descender_row": 7, "transparent_index": 0, "ink_index": 1,
                "ink_hex": "#faf6ec",
                "metrics": "uppercase/digits rows 0-6; lowercase x-height rows 2-6; descenders row 7; 40 columns at 320 px."
            },
            "hud": {
                "file": "fonts/font_hud_16x16.png", "image_size": [256, 16], "cell": [16, 16],
                "columns": 16, "rows": 1, "scale": 2, "order": A.HUD_GLYPH_ORDER,
                "advance": 16, "ink_size": [10, 14], "ink_offset_in_cell": [2, 0],
                "transparent_index": 0, "ink_index": 1, "ink_hex": "#faf6ec"
            },
        },
    }
    fm = (json.dumps(font_metrics, indent=2) + "\n").encode("utf-8")
    add_bytes("fonts/font_metrics.json", fm, "font.metrics", "Bitmap font metrics: cell sizes, advances, glyph order and baseline rules.", "json")

    # ---- textures ----
    textures = {}
    for name, fn in TX.WALL_TEXTURES.items():
        cv = fn()
        textures[name] = cv
        add_png("textures/walls/" + name, cv, "texture.wall", WALL_DESC[name[:-4]], False)
    for name, fn in TX.DOOR_TEXTURES.items():
        cv = fn()
        textures[name] = cv
        add_png("textures/doors/" + name, cv, "texture.door", DOOR_DESC[name[:-4]], False)
    for name, fn in TX.FLOOR_TEXTURES.items():
        cv = fn()
        textures[name] = cv
        add_png("textures/floors/" + name, cv, "texture.floor", FLOOR_DESC[name[:-4]], False)
    for name, fn in TX.CEILING_TEXTURES.items():
        cv = fn()
        textures[name] = cv
        add_png("textures/ceilings/" + name, cv, "texture.ceiling", CEILING_DESC[name[:-4]], False)

    # ---- enemies ----
    sentinel = {}
    for frame in SENTINEL_FRAMES:
        cv = S.sentinel_frame(frame)
        sentinel[frame] = cv
        add_png("sprites/enemies/sentinel_%s.png" % frame, cv, "sprite.enemy",
                "Tidewarden Sentinel armoured automaton, %s." % SENTINEL_ROLE[frame], True, group="sentinel")
    hound = {}
    for frame in HOUND_FRAMES:
        cv = S.hound_frame(frame)
        hound[frame] = cv
        add_png("sprites/enemies/hound_%s.png" % frame, cv, "sprite.enemy",
                "Hollow Hound rust-hided quadruped with steel spine plates, %s." % HOUND_ROLE[frame],
                True, group="hound")

    # ---- items ----
    items = {}
    for name in ITEM_NAMES:
        items[name] = []
        for fi in (0, 1):
            cv = S.ITEM_FUNCS[name](hover=bool(fi))
            items[name].append(cv)
            suffix = "idle frame" if fi == 0 else "hover (+1 px) and glint frame"
            add_png("sprites/items/%s_%02d.png" % (name, fi), cv, "sprite.item",
                    "%s %s." % (ITEM_DESC[name], suffix), True, group="item_" + name,
                    extra={"frame": fi, "frame_ticks": 20})

    # ---- weapons ----
    weapons = {}
    for wname in ("tidecaster", "breacher"):
        for frame in WEAPON_FRAMES:
            cv = S.weapon_frame(wname, frame)
            weapons[(wname, frame)] = cv
            add_png("sprites/weapons/weapon_%s_%s.png" % (wname, frame), cv, "sprite.weapon",
                    "%s, %s." % (WEAPON_DESC[wname], WEAPON_FRAME_DESC[frame]), True,
                    group="weapon_" + wname)

    # ---- fx ----
    fx_funcs = {"fx_bolt": S.fx_bolt, "fx_hitspark": S.fx_hitspark, "fx_puff": S.fx_puff}
    for fname, fn in fx_funcs.items():
        for fi in (0, 1):
            cv = fn(fi)
            add_png("sprites/fx/%s_%02d.png" % (fname, fi), cv, "sprite.fx",
                    "%s, frame %d." % (FX_DESC[fname], fi), True, group=fname,
                    extra={"frame": fi})

    # ---- HUD ----
    hud_canvases = {}
    bar_base = HUD.draw_status_bar_base()
    bar_example = HUD.compose_status_bar(dict(health=86, ammo=24, reserve=72, score=1250,
                                              weapon_name="TIDECASTER", keys=["amber", "verdigris"], emblem="idle"))
    hud_canvases["bar"] = bar_example
    add_png("hud/status_bar_320x32.png", bar_base, "hud.status_bar", HUD_DESC["hud/status_bar_320x32.png"], False)
    for key in ("normal", "fire", "hit", "use"):
        rel = "hud/crosshair_%s_16x16.png" % key
        cv = HUD.crosshair(key)
        hud_canvases["cross_" + key] = cv
        add_png(rel, cv, "hud.crosshair", HUD_DESC[rel], True, group="crosshair_states", extra={"state": key})
    icons = {
        "icon_vital": S.icon_vital(),
        "icon_key_empty": S.icon_key_empty(),
        "icon_key_amber": S.icon_key("amber"),
        "icon_key_verdigris": S.icon_key("verdigris"),
        "icon_key_crimson": S.icon_key("crimson"),
    }
    for name, cv in icons.items():
        rel = "hud/%s_16x16.png" % name
        add_png(rel, cv, "hud.icon", HUD_DESC[rel], True)
    for st in ("idle", "ready", "alert"):
        rel = "hud/emblem_%s_28x28.png" % st
        cv = S.emblem(st)
        hud_canvases["emblem_" + st] = cv
        add_png(rel, cv, "hud.emblem", HUD_DESC[rel], True, group="emblem_states", extra={"state": st})
    add_png("hud/overlay_damage_320x200.png", HUD.overlay_damage(), "hud.overlay",
            HUD_DESC["hud/overlay_damage_320x200.png"], True)
    add_png("hud/overlay_dim_320x200.png", HUD.overlay_dim(), "hud.overlay",
            HUD_DESC["hud/overlay_dim_320x200.png"], True)

    # ---- mockups ----
    mockups = {}
    for name, fn in M.MOCKUPS.items():
        cv = fn()
        mockups[name] = cv
        add_png("mockups/" + name, cv, "mockup", MOCKUP_DESC[name], False)

    # ---- layouts (SVG) ----
    for name, fn in L.LAYOUTS.items():
        svg = fn()
        add_bytes("layouts/" + name, svg.encode("utf-8"), "layout.svg", LAYOUT_DESC[name], "svg",
                  {"self_contained": True})

    # ---- review preview ----
    overview = build_overview(textures, sentinel, hound, weapons, items, hud_canvases, mockups)
    add_png("previews/overview.png", overview, "preview",
            "Review contact sheet of textures, palette, enemies, items, weapons, HUD and mockups (not a runtime asset).", False)

    # =======================================================================
    # Phase 2 Wave 5B expansion: Undercroft + Beacon Spire art package
    # =======================================================================
    exp_walls = {}
    for name, fn in ET.EXP_WALL_TEXTURES.items():
        cv = fn()
        exp_walls[name] = cv
        add_png("textures/walls/" + name, cv, "texture.wall", ET.EXP_WALL_DESC[name[:-4]], False)
    exp_doors = {}
    for name, fn in ET.EXP_DOOR_TEXTURES.items():
        cv = fn()
        exp_doors[name] = cv
        add_png("textures/doors/" + name, cv, "texture.door", ET.EXP_DOOR_DESC[name[:-4]], False)

    exp_weapons = {}
    for wname in ("arclance", "flenser", "hailcaster"):
        for frame in ES.WEAPON_FRAMES:
            cv = ES.weapon_frame(wname, frame)
            exp_weapons[(wname, frame)] = cv
            add_png("sprites/weapons/weapon_%s_%s.png" % (wname, frame), cv, "sprite.weapon",
                    "%s, %s." % (ES.EXP_DESC["weapon_" + wname], ES.EXP_FRAME_ROLE["weapon"][frame]),
                    True, group="weapon_" + wname)

    exp_enemies = {}
    for en in ("emplacement", "striker", "mortar", "warden"):
        for frame in ES.ENEMY_SET_FRAMES[en]:
            cv = ES.ENEMY_BUILDERS[en](frame)
            exp_enemies[(en, frame)] = cv
            add_png("sprites/enemies/%s_%s.png" % (en, frame), cv, "sprite.enemy",
                    "%s, %s." % (ES.EXP_DESC[en], ES.EXP_FRAME_ROLE[en][frame]),
                    True, group=en)

    exp_items = {}
    for name, fn in ES.EXP_ITEM_FUNCS.items():
        exp_items[name] = []
        for fi in (0, 1):
            cv = fn(hover=bool(fi))
            exp_items[name].append(cv)
            suffix = "idle frame" if fi == 0 else "hover (+1 px) and glint frame"
            add_png("sprites/items/%s_%02d.png" % (name, fi), cv, "sprite.item",
                    "%s %s." % (ES.EXP_DESC[name], suffix), True, group="item_" + name,
                    extra={"frame": fi, "frame_ticks": 20})

    exp_mechanisms = {}
    for name, fn in ES.MECHANISM_BUILDERS.items():
        exp_mechanisms[name] = []
        nframes, w, h = ES.MECHANISM_SET_FRAMES[name]
        for fi in range(nframes):
            cv = fn(fi)
            exp_mechanisms[name].append(cv)
            add_png("sprites/mechanisms/%s_%02d.png" % (name, fi), cv, "sprite.mechanism",
                    "%s, %s." % (ES.EXP_DESC[name], ES.EXP_FRAME_ROLE[name]["%02d" % fi]),
                    True, group=name, extra={"frame": fi})

    exp_fx = {}
    for fname, (fn, nframes, fw, fh) in ES.FX_BUILDERS.items():
        exp_fx[fname] = []
        kind = "sprite.fx.large" if (fw, fh) == (32, 32) else "sprite.fx"
        for fi in range(nframes):
            cv = fn(fi)
            exp_fx[fname].append(cv)
            add_png("sprites/fx/%s_%02d.png" % (fname, fi), cv, kind,
                    "%s, %s." % (ES.EXP_DESC[fname], ES.EXP_FRAME_ROLE[fname]["%02d" % fi]),
                    True, group=fname, extra={"frame": fi})

    for kind, desc in (("cobalt", "Cobalt key HUD icon (hex bow)."),
                       ("ivory", "Ivory key HUD icon (star bow).")):
        add_png("hud/icon_key_%s_16x16.png" % kind, S.icon_key(kind), "hud.icon", desc, True)

    exp_bar = X.compose_expanded_status_bar(dict(
        health=86, weapon_name="ARCLANCE", weapon_slot=2,
        ammo={"rivet": 24, "shell": 6, "cell": 12, "charge": 3},
        keys=["amber", "verdigris", "cobalt"], score=4280,
    ))
    add_png("hud/status_bar_expanded_320x32.png", X.draw_expanded_status_bar_base(),
            "hud.status_bar.expanded",
            "Expanded Phase 2 status bar base: vital, five key slots, weapon strip and four ammo fields, score; no baked emblem.",
            False)

    exp_mockups = {}
    for name, fn in X.EXP_MOCKUPS.items():
        cv = fn()
        exp_mockups[name] = cv
        add_png("mockups/" + name, cv, "mockup", X.EXP_MOCKUP_DESC[name], False)

    for name, fn in X.EXP_LAYOUTS.items():
        add_bytes("layouts/" + name, fn().encode("utf-8"), "layout.svg", X.EXP_LAYOUT_DESC[name],
                  "svg", {"self_contained": True})

    exp_overview = X.build_overview_expansion(
        exp_walls, exp_doors, exp_enemies, exp_weapons, exp_items, exp_mechanisms, exp_fx,
        {"bar": exp_bar, **exp_mockups})
    add_png("previews/overview_expansion.png", exp_overview, "preview",
            "Review contact sheet of Phase 2 expansion textures, doors, sprites, mechanisms, FX, expanded HUD and mockups (not a runtime asset).",
            False)

    # =======================================================================
    # Phase 2 Wave 6C: Loombright original art package (own palette/fonts)
    # =======================================================================

    def add_loom_png(rel, canvas, kind, desc, transparent, group=None, extra=None):
        data = LA.encode_png_indexed(canvas.w, canvas.h, canvas.p,
                                     palette_rgb=LA.PALETTE_RGB,
                                     transparent_index=0 if transparent else None)
        files[rel] = data
        entry = {
            "path": rel, "kind": kind, "format": "png-indexed", "bit_depth": 8,
            "w": canvas.w, "h": canvas.h, "transparent": bool(transparent),
            "palette": "loombright-256", "description": desc,
            "bytes": len(data), "sha256": sha256_hex(data),
        }
        if group:
            entry["group"] = group
        if extra:
            entry.update(extra)
        assets.append(entry)
        return entry

    # ---- Loombright palette (.kpal source + docs swatches) ----
    add_bytes("loombright/palette/palette.kpal",
              LA.palette_kpal().encode("utf-8"), "palette.kpal",
              "Loombright 256-colour indexed palette in kiln-palette 1 format: 16 system colours and 15 sixteen-step ramps; warm workshop/blueprint palette distinct from Redoubt.",
              "kpal", {"palette": "loombright-256", "entries": 256})
    loom_pal_json = (json.dumps(LA.palette_json_document(), indent=2, sort_keys=False) + "\n").encode("utf-8")
    add_bytes("loombright/palette/palette.json", loom_pal_json, "palette",
              "Loombright 256-colour palette metadata: 16 system colours and 15 sixteen-step ramps.", "json",
              {"palette": "loombright-256", "entries": 256})
    add_loom_png("loombright/palette/palette.png", LA.draw_palette_strip(), "palette",
                 "Loombright 256x1 indexed palette strip; pixel x maps to palette index x.", False)
    add_loom_png("loombright/palette/palette_sheet.png", LA.draw_palette_sheet(), "palette",
                 "Labeled Loombright palette swatch sheet showing all 15 ramps and 16 system colours.", False)
    add_bytes("loombright/palette/palette.gpl", LA.palette_gpl().encode("utf-8"), "palette",
              "GIMP/Aseprite palette swatch file for authoring Loombright art in external pixel tools.", "gimp-palette",
              {"palette": "loombright-256"})

    # ---- Loombright fonts (own 8x8 UI and 16x16 display sources + .kfont) ----
    add_loom_png("loombright/fonts/font_ui_8x8.png", LA.draw_font_ui_sheet(), "font",
                 "Original Loombright bitmap UI font: ASCII 32-126 in 16x6 cells of 8x8 px, white ink on transparent.", True)
    add_loom_png("loombright/fonts/font_display_16x16.png", LA.draw_font_display_sheet(), "font",
                 "Original Loombright 16x16 display bitmap font: space, A-Z, digits and signs in 16x3 cells of 16x16 px, white ink on transparent.", True)
    add_bytes("loombright/fonts/font_metrics.json",
              (json.dumps(LA.font_metrics_document(), indent=2) + "\n").encode("utf-8"), "font.metrics",
              "Loombright bitmap font metrics: 8x8 UI and 16x16 display cell sizes, advances, glyph order and baseline rules.", "json",
              {"palette": "loombright-256"})
    add_bytes("loombright/fonts/ui.kfont", LA.ui_kfont().encode("utf-8"), "font.kfont",
              "Loombright 8x8 UI font in kiln-font 1 format: 8 px height, 8 px line height, ASCII 32-126, 5 px glyph masks with 8 px advance.",
              "kfont", {"palette": "loombright-256"})
    add_bytes("loombright/fonts/display.kfont", LA.display_kfont().encode("utf-8"), "font.kfont",
              "Loombright 16x16 display font in kiln-font 1 format: 16 px height, 16 px line height, uppercase, digits and signs with 16 px advance.",
              "kfont", {"palette": "loombright-256"})

    # ---- Loombright textures ----
    loom_walls = {}
    for name, fn in LT.WALL_TEXTURES.items():
        cv = fn()
        loom_walls[name] = cv
        add_loom_png("loombright/textures/walls/" + name, cv, "texture.wall",
                     LT.WALL_DESC[name[:-4]], False)
    loom_doors = {}
    for name, fn in LT.DOOR_TEXTURES.items():
        cv = fn()
        loom_doors[name] = cv
        add_loom_png("loombright/textures/doors/" + name, cv, "texture.door",
                     LT.DOOR_DESC[name[:-4]], False)

    # ---- Loombright mechanisms, tokens, machines and FX ----
    loom_sprites = {}
    loom_groups = []
    for group_name, builders, category, kind in (
        ("mechanism", LS.MECHANISM_BUILDERS, "mechanism", "sprite.mechanism"),
        ("token", LS.TOKEN_BUILDERS, "item", "sprite.item"),
        ("machine", LS.MACHINE_BUILDERS, "machine", "sprite.mechanism"),
        ("fx", LS.FX_BUILDERS, "fx", "sprite.fx"),
    ):
        for name, (fn, nframes, w, h) in builders.items():
            loom_sprites[name] = []
            for fi in range(nframes):
                cv = fn(fi)
                loom_sprites[name].append(cv)
                if kind == "sprite.fx":
                    out_kind = "sprite.fx.large" if (w, h) == (32, 32) else "sprite.fx"
                else:
                    out_kind = kind
                if category == "mechanism":
                    subdir = "sprites/mechanisms"
                    role = LS.MECH_FRAME_ROLE[name][fi]
                    desc = "%s, %s." % (LS.DESC[name], role)
                elif category == "item":
                    subdir = "sprites/items"
                    role = LS.TOKEN_FRAME_ROLE[fi]
                    desc = "%s, %s." % (LS.DESC[name], role)
                elif category == "machine":
                    subdir = "sprites/machines"
                    role = LS.MACHINE_FRAME_ROLE[fi]
                    desc = "%s, %s." % (LS.DESC[name], role)
                else:
                    subdir = "sprites/fx"
                    role = LS.FX_FRAME_ROLE[name][fi]
                    desc = "%s, %s." % (LS.DESC[name], role)
                add_loom_png("loombright/%s/%s_%02d.png" % (subdir, name, fi), cv, out_kind, desc,
                             True, group=name, extra={"frame": fi})
            if category == "mechanism":
                roles = LS.MECH_FRAME_ROLE[name]
                if name in ("mechanism_toggle", "mechanism_socket", "mechanism_gate",
                            "mechanism_lamp", "mechanism_counterweight", "mechanism_valve"):
                    ticks = [0, 0]
                elif name == "mechanism_dial":
                    ticks = [0, 0, 0, 0]
                else:
                    ticks = [0, 0, 0]
                loop = "state frames are driven by scripts/content; each frame holds until state changes."
            elif category == "item":
                ticks = [20, 20]
                loop = "2-frame idle loop: frame 00 static, frame 01 hover -1 px + glint."
            elif category == "machine":
                ticks = [0, 12]
                loop = "frame 00 idle holds; frame 01 is the active loop (12 ticks); driven by scripts/content."
            else:
                ticks = {"fx_spark": [3, 4, 6], "fx_glow": [4, 5, 7],
                         "fx_thread_trail": [3, 4], "fx_lantern_halo": [6, 8],
                         "fx_solved_sigil": [4, 5, 6, 0]}[name]
                loop = ("one-shot burst ending in the held final frame."
                        if name == "fx_solved_sigil" else
                        "short loop while active; hidden otherwise.")
            loom_groups.append({
                "name": name, "category": category, "frame_size": [w, h],
                "anchor": "bottom-center (%d, %d) in frame" % (w // 2, h - 1),
                "frames": [{"frame": "%02d" % i, "ticks": ticks[i]} for i in range(nframes)],
                "loop": loop,
            })

    # ---- Loombright Great Loom centrepiece (64x64, 10 frames) ----
    loom_sprites["loom_centrepiece"] = []
    loom_ticks = [0, 4, 6, 6, 5, 5, 6, 6, 10, 0]
    for fi in range(10):
        cv = LS.loom_centrepiece(fi)
        loom_sprites["loom_centrepiece"].append(cv)
        add_loom_png("loombright/sprites/machines/loom_centrepiece_%02d.png" % fi, cv,
                     "sprite.loom",
                     "The Great Loom centrepiece, %s." % LS.LOOM_FRAME_ROLES[fi],
                     True, group="loom_centrepiece", extra={"frame": fi})
    loom_groups.append({
        "name": "loom_centrepiece", "category": "machine", "frame_size": [64, 64],
        "anchor": "bottom-center (32, 63) in frame",
        "frames": [{"frame": "%02d" % i, "ticks": loom_ticks[i]} for i in range(10)],
        "loop": "one-shot on solve: frame 00 (dormant) holds; 01 -> 08 plays once (48 ticks); frame 09 (sustained glow) holds.",
    })

    # ---- Loombright UI icons and emblem ----
    loom_icons = {}
    for name, fn in LS.UI_ICONS.items():
        cv = fn()
        loom_icons[name] = cv
        add_loom_png("loombright/hud/%s_16x16.png" % name, cv, "hud.icon",
                     LS.UI_ICON_DESC[name], True)
    add_loom_png("loombright/hud/emblem_loom_64x64.png", LS.emblem_loom(), "hud.loom.emblem",
                 "Loombright emblem: brass-rimmed indigo seal with warp grid, central lantern-shuttle motif and gear teeth.", True)
    loom_groups.append({
        "name": "loom_ui_icons", "category": "hud", "frame_size": [16, 16],
        "states": sorted(LS.UI_ICONS),
        "loop": "static 16x16 UI icons (toggle, relay, socket, shuttle, dial, moves, chamber, solved, lamp, loom); index 0 transparent.",
    })
    loom_groups.append({
        "name": "loom_emblem", "category": "hud", "frame_size": [64, 64],
        "states": ["default"],
        "loop": "static emblem used by the title, credits and win mockups.",
    })

    # ---- Loombright HUD bar, overlay, mockups, layouts and preview ----
    add_loom_png("loombright/hud/hud_bar_320x32.png", LX.draw_hud_bar_base(), "hud.loom.bar",
                 "Loombright minimal HUD bar base (320x32 at y=168): chamber, objective, chapter, moves, progress and solved wells plus icon sockets; no crosshair or weapon overlay.",
                 False)
    add_loom_png("loombright/hud/overlay_dim_320x200.png", LX.overlay_dim(), "hud.overlay",
                 "Transparent indexed 50 percent 1 px checker dim overlay for the Loombright pause screen.", True)
    loom_mockups = {}
    for name, fn in LX.MOCKUPS.items():
        cv = fn()
        loom_mockups[name] = cv
        add_loom_png("loombright/mockups/" + name, cv, "mockup", LX.MOCKUP_DESC[name], False)
    for name, fn in LX.LAYOUTS.items():
        add_bytes("loombright/layouts/" + name, fn().encode("utf-8"), "layout.svg",
                  LX.LAYOUT_DESC[name], "svg",
                  {"self_contained": True, "palette": "loombright-256"})
    loom_overview = LX.build_overview(
        loom_walls, loom_doors, loom_sprites, loom_icons, LS.emblem_loom(),
        loom_mockups, LA.draw_palette_sheet(), LA.draw_font_ui_sheet(), LA.draw_font_display_sheet())
    add_loom_png("loombright/previews/overview.png", loom_overview, "preview",
                 "Review contact sheet of the Loombright palette, fonts, textures, sprites, Loom frames, HUD and mockups (not a runtime asset).",
                 False)
    groups = [
        {
            "name": "sentinel", "category": "enemy", "frame_size": [48, 64],
            "anchor": "bottom-center (24, 63) in frame; feet rest on y=62/63",
            "frames": [
                {"frame": "idle_00", "ticks": 30}, {"frame": "idle_01", "ticks": 30},
                {"frame": "walk_00", "ticks": 8}, {"frame": "walk_01", "ticks": 8},
                {"frame": "alert_00", "ticks": 12}, {"frame": "attack_00", "ticks": 6},
                {"frame": "attack_01", "ticks": 10}, {"frame": "hurt_00", "ticks": 6},
                {"frame": "death_00", "ticks": 8}, {"frame": "death_01", "ticks": 10},
                {"frame": "death_02", "ticks": 0},
            ],
            "loop": "idle_00/idle_01 and walk_00/walk_01 loop; alert, attack, hurt and death are one-shot; death_02 holds.",
        },
        {
            "name": "hound", "category": "enemy", "frame_size": [48, 48],
            "anchor": "bottom-center (24, 47) in frame; paws rest on y=45/46",
            "frames": [
                {"frame": "idle_00", "ticks": 30},
                {"frame": "walk_00", "ticks": 7}, {"frame": "walk_01", "ticks": 7},
                {"frame": "alert_00", "ticks": 12}, {"frame": "attack_00", "ticks": 5},
                {"frame": "attack_01", "ticks": 8}, {"frame": "hurt_00", "ticks": 6},
                {"frame": "death_00", "ticks": 7}, {"frame": "death_01", "ticks": 9},
                {"frame": "death_02", "ticks": 0},
            ],
            "loop": "walk_00/walk_01 loops; idle_00 is a single pose; attack, hurt and death are one-shot; death_02 holds.",
        },
        {
            "name": "weapon_tidecaster", "category": "weapon", "frame_size": [64, 64],
            "anchor": "blit at (128, 104) in 320x200; local bottom-center (32, 64) = screen (160, 168)",
            "frames": [
                {"frame": "idle_00", "ticks": 1}, {"frame": "fire_00", "ticks": 1},
                {"frame": "fire_01", "ticks": 4}, {"frame": "recover_00", "ticks": 6},
            ],
            "loop": "fire sequence fire_00 -> fire_01 -> recover_00 -> idle_00 (11 ticks total).",
        },
        {
            "name": "weapon_breacher", "category": "weapon", "frame_size": [64, 64],
            "anchor": "blit at (128, 104) in 320x200; local bottom-center (32, 64) = screen (160, 168)",
            "frames": [
                {"frame": "idle_00", "ticks": 1}, {"frame": "fire_00", "ticks": 1},
                {"frame": "fire_01", "ticks": 6}, {"frame": "recover_00", "ticks": 9},
            ],
            "loop": "fire sequence fire_00 -> fire_01 -> recover_00 -> idle_00 (16 ticks total).",
        },
        {
            "name": "item_pickups", "category": "item", "frame_size": [32, 32],
            "anchor": "bottom-center (16, 31) in frame; billboards stand on the floor",
            "frames": [{"frame": "00", "ticks": 20}, {"frame": "01", "ticks": 20}],
            "loop": "2-frame idle loop: frame 00 static, frame 01 hover -1 px + glint.",
        },
        {
            "name": "fx_bolt", "category": "fx", "frame_size": [16, 16],
            "frames": [{"frame": "00", "ticks": 4}, {"frame": "01", "ticks": 4}],
            "loop": "2-frame loop while projectile is in flight.",
        },
        {
            "name": "fx_hitspark", "category": "fx", "frame_size": [16, 16],
            "frames": [{"frame": "00", "ticks": 3}, {"frame": "01", "ticks": 4}],
            "loop": "one-shot impact burst.",
        },
        {
            "name": "fx_puff", "category": "fx", "frame_size": [16, 16],
            "frames": [{"frame": "00", "ticks": 4}, {"frame": "01", "ticks": 6}],
            "loop": "one-shot dust/smoke burst.",
        },
        {
            "name": "crosshair_states", "category": "hud", "frame_size": [16, 16],
            "anchor": "blit at (152, 76); centre (160, 84)",
            "states": ["normal", "fire", "hit", "use"],
            "loop": "not animated; state priority hit > use > fire > normal; hidden when paused or dead.",
        },
        {
            "name": "emblem_states", "category": "hud", "frame_size": [28, 28],
            "anchor": "blit at (286, 170) in 320x200",
            "states": ["idle", "ready", "alert"],
            "loop": "static state overlays; idle is baked into the status bar base and can be replaced.",
        },
    ]

    # ---- Phase 2 Wave 5B expansion animation groups ----
    weapon_ticks = {
        "arclance": [("idle_00", 1), ("fire_00", 1), ("fire_01", 8), ("recover_00", 19)],
        "flenser": [("idle_00", 1), ("fire_00", 1), ("fire_01", 8), ("recover_00", 15)],
        "hailcaster": [("idle_00", 1), ("fire_00", 1), ("fire_01", 12), ("recover_00", 23)],
    }
    for wname, frames in weapon_ticks.items():
        groups.append({
            "name": "weapon_" + wname, "category": "weapon", "frame_size": [64, 64],
            "anchor": "blit at (128, 104) in 320x200; local bottom-center (32, 64) = screen (160, 168)",
            "frames": [{"frame": f, "ticks": t} for f, t in frames],
            "loop": "fire sequence fire_00 -> fire_01 -> recover_00 -> idle_00 (%d ticks total); mapped to weapon slots 2-4 by ui.kui." % sum(t for _, t in frames),
        })
    enemy_ticks = {
        "emplacement": [("idle_00", 30), ("idle_01", 30), ("alert_00", 12), ("attack_00", 6),
                        ("attack_01", 10), ("hurt_00", 6), ("death_00", 8), ("death_01", 10), ("death_02", 0)],
        "striker": [("idle_00", 30), ("walk_00", 7), ("walk_01", 7), ("alert_00", 12),
                    ("attack_00", 5), ("attack_01", 8), ("hurt_00", 6), ("death_00", 7),
                    ("death_01", 9), ("death_02", 0)],
        "mortar": [("idle_00", 30), ("idle_01", 30), ("alert_00", 12), ("telegraph_00", 24),
                   ("telegraph_01", 21), ("attack_00", 8), ("attack_01", 12), ("hurt_00", 6),
                   ("death_00", 8), ("death_01", 10), ("death_02", 0)],
        "warden": [("idle_00", 30), ("idle_01", 30), ("alert_00", 12), ("phase1_00", 30),
                   ("phase2_00", 30), ("phase3_00", 30), ("telegraph_00", 12), ("telegraph_01", 12),
                   ("attack_00", 8), ("attack_01", 8), ("sweep_00", 10), ("charge_00", 8),
                   ("summon_00", 12), ("hurt_00", 6), ("death_00", 8), ("death_01", 10), ("death_02", 0)],
    }
    for en, frames in enemy_ticks.items():
        w, h = ES.ENEMY_SET_SIZE[en]
        groups.append({
            "name": en, "category": "enemy", "frame_size": [w, h],
            "anchor": "bottom-center (%d, %d) in frame; floor anchor at the bottom edge" % (w // 2, h - 1),
            "frames": [{"frame": f, "ticks": t} for f, t in frames],
            "loop": ("phase stances hold; telegraph/attack/sweep/charge/summon are one-shot; death_02 holds."
                     if en == "warden" else
                     "idle/walk and telegraph frames loop; alert, attack and hurt are one-shot; death_02 holds."),
        })
    groups.append({
        "name": "expansion_items", "category": "item", "frame_size": [32, 32],
        "anchor": "bottom-center (16, 31) in frame; billboards stand on the floor",
        "frames": [{"frame": "00", "ticks": 20}, {"frame": "01", "ticks": 20}],
        "loop": "2-frame idle loop: frame 00 static, frame 01 hover -1 px + glint; sets: " + ", ".join(sorted(ES.EXP_ITEM_FUNCS)),
    })
    for mname, (nframes, w, h) in ES.MECHANISM_SET_FRAMES.items():
        groups.append({
            "name": mname, "category": "mechanism", "frame_size": [w, h],
            "anchor": "bottom-center (%d, %d) in frame" % (w // 2, h - 1),
            "frames": [{"frame": "%02d" % i, "ticks": 24 if i < nframes - 1 else 0} for i in range(nframes)],
            "loop": "state frames are driven by scripts/content; the final frame holds until state changes.",
        })
    fx_ticks = {
        "fx_arcbolt": [4, 4], "fx_mortar_shell": [4, 4],
        "fx_explosion": [3, 4, 6, 8], "fx_steam": [5, 7],
    }
    for fname, ticks in fx_ticks.items():
        _fn, nframes, fw, fh = ES.FX_BUILDERS[fname]
        groups.append({
            "name": fname, "category": "fx", "frame_size": [fw, fh],
            "frames": [{"frame": "%02d" % i, "ticks": ticks[i]} for i in range(nframes)],
            "loop": "projectile frames loop in flight; explosion and steam are one-shot bursts.",
        })

    groups.extend(loom_groups)

    manifest = {
        "schema": "keel.art-manifest.v1",
        "package": "Redoubt original source art, HUD and menu package (Keel W1C) + Phase 2 Wave 5B expansion + Phase 2 Wave 6C Loombright original art package",
        "version": 3,
        "generated_on": GENERATED_ON,
        "expansion_on": "2027-01-01",
        "loombright_on": "2027-01-02",
        "generated_by": "assets/source/art/tools/generate_art.py",
        "license": LICENSE,
        "palette": "palette/palette.json",
        "palette_entries": 256,
        "palettes": {
            "redoubt": "palette/palette.json",
            "loombright": "loombright/palette/palette.json",
        },
        "loombright": {
            "palette": "loombright/palette/palette.kpal",
            "palette_json": "loombright/palette/palette.json",
            "palette_entries": 256,
            "fonts": {
                "ui": "loombright/fonts/font_ui_8x8.png",
                "display": "loombright/fonts/font_display_16x16.png",
                "metrics": "loombright/fonts/font_metrics.json",
                "ui_kfont": "loombright/fonts/ui.kfont",
                "display_kfont": "loombright/fonts/display.kfont",
            },
            "counts": {
                "wall_textures": len(LT.WALL_TEXTURES),
                "gate_textures": len(LT.DOOR_TEXTURES),
                "sprite_sets": 21,
                "sprite_frames": 58,
                "loom_frames": 10,
                "ui_icons": len(LS.UI_ICONS),
                "mockups": len(LX.MOCKUPS),
                "layouts": len(LX.LAYOUTS),
            },
        },
        "constraints": {
            "logical_resolution": [320, 200],
            "aspect_ratio": "16:10",
            "texture_size": [64, 64],
            "sprite_bounds_px": [32, 64],
            "mechanism_bounds_px": [32, 48],
            "font_cell_ui": [8, 8],
            "font_cell_hud": [16, 16],
            "status_bar": [320, 32],
            "status_bar_expanded": [320, 32],
            "crosshair": [16, 16],
            "mockup_size": [320, 200],
            "transparent_index": 0,
            "png_format": "indexed colour type 3, bit depth 8, shared 256-colour palette; tRNS index 0 for sprites/HUD",
            "svg_format": "SVG 1.1, self-contained inline CSS and data URIs, no external fonts or links",
            "tick_rate_hz": 60,
            "expansion_wall_textures": 16,
            "expansion_door_textures": 3,
            "expansion_sprite_sets": 28,
            "expansion_sprite_frames": 105,
            "expansion_weapons": ["arclance", "flenser", "hailcaster"],
            "expansion_enemies": ["emplacement", "striker", "mortar", "warden"],
            "expansion_mechanisms": sorted(ES.MECHANISM_BUILDERS),
            "expansion_fx": sorted(ES.FX_BUILDERS),
            "expansion_key_order": ["amber", "verdigris", "crimson", "cobalt", "ivory"],
            "expansion_ammo_fields": ["rivet", "shell", "cell", "charge"],
            "loombright_palette": "loombright-256",
            "loombright_wall_textures": len(LT.WALL_TEXTURES),
            "loombright_gate_textures": len(LT.DOOR_TEXTURES),
            "loombright_sprite_sets": 21,
            "loombright_sprite_frames": 58,
            "loombright_loom_frames": 10,
            "loombright_ui_icons": len(LS.UI_ICONS),
            "loombright_mockups": len(LX.MOCKUPS),
            "loombright_layouts": len(LX.LAYOUTS),
            "loombright_font_cell_ui": [8, 8],
            "loombright_font_cell_display": [16, 16],
            "loombright_hud_bar": [320, 32],
            "loombright_mechanism_sets": sorted(LS.MECHANISM_BUILDERS),
            "loombright_token_sets": sorted(LS.TOKEN_BUILDERS),
            "loombright_machine_sets": sorted(LS.MACHINE_BUILDERS),
            "loombright_fx_sets": sorted(LS.FX_BUILDERS),
        },
        "groups": groups,
        "assets": sorted(assets, key=lambda a: a["path"]),
    }
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=False) + "\n").encode("utf-8")
    return files, manifest_bytes


def main(argv):
    mode = "--write" if "--write" in argv else "--check" if "--check" in argv else None
    if mode is None:
        print(__doc__.strip())
        return 2
    files, manifest_bytes = build_all()
    manifest_path = ART_ROOT / "manifest.json"
    if mode == "--write":
        for rel, data in sorted(files.items()):
            p = ART_ROOT / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        manifest_path.write_bytes(manifest_bytes)
        print("generate_art: wrote %d assets + manifest.json (%d bytes)" % (len(files), len(manifest_bytes)))
        return 0
    # --check
    errors = []
    for rel, data in sorted(files.items()):
        p = ART_ROOT / rel
        if not p.exists():
            errors.append("missing: " + rel)
        elif p.read_bytes() != data:
            errors.append("changed: " + rel)
    if not manifest_path.exists():
        errors.append("missing: manifest.json")
    elif manifest_path.read_bytes() != manifest_bytes:
        errors.append("changed: manifest.json")
    # stale generated files in generated directories
    generated_dirs = ["palette", "fonts", "textures", "sprites", "hud", "mockups", "layouts", "previews"]
    for d in generated_dirs:
        base = ART_ROOT / d
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file():
                rel = p.relative_to(ART_ROOT).as_posix()
                if rel not in files:
                    errors.append("stale: " + rel)
    if errors:
        print("generate_art: CHECK FAILED")
        for e in errors[:50]:
            print("  " + e)
        if len(errors) > 50:
            print("  ... %d more" % (len(errors) - 50))
        return 1
    print("generate_art: CHECK OK (%d assets + manifest.json match deterministically)" % len(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
