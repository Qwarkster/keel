"""Structural verifier for the Redoubt W1C original source art package.

Standalone (no imports from the generator, standard library only). Checks:
  - manifest completeness, hashes, palette, PNG headers/PLTE/IDAT/tRNS
  - dimensions and transparency rules per asset kind
  - coverage of every plan section 4.1 visual need
  - SVG self-containment and XML validity
  - docs/ART.md, docs/HUD.md presence and required content
  - assets/CREDITS.md provenance covering every shipped file

Run: python3 -B assets/source/art/tools/verify_art.py
"""

from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True

TOOLS_DIR = Path(__file__).resolve().parent
ART_ROOT = TOOLS_DIR.parent
REPO_ROOT = ART_ROOT.parents[2]

ERRORS = []


def check(cond, msg):
    if not cond:
        ERRORS.append(msg)


def parse_png_header(data, rel):
    """Return dict with width, height, bit depth, colour type, palette, trns, pixels."""
    check(data[:8] == b"\x89PNG\r\n\x1a\n", rel + ": bad PNG signature")
    pos = 8
    info = {"palette": None, "trns": None, "idat": b"", "w": 0, "h": 0,
            "bit_depth": 0, "color_type": 0}
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        check(crc == (zlib.crc32(tag + body) & 0xFFFFFFFF), rel + ": bad CRC in " + tag.decode("ascii", "replace"))
        if tag == b"IHDR":
            w, h, bd, ct, comp, flt, inter = struct.unpack(">IIBBBBB", body)
            info.update(w=w, h=h, bit_depth=bd, color_type=ct, compression=comp, filter=flt, interlace=inter)
        elif tag == b"PLTE":
            info["palette"] = body
        elif tag == b"tRNS":
            info["trns"] = body
        elif tag == b"IDAT":
            info["idat"] += body
        pos += 12 + length
    check(info["bit_depth"] == 8, rel + ": bit depth must be 8")
    check(info["color_type"] == 3, rel + ": must be indexed colour type 3")
    check(info["compression"] == 0 and info["filter"] == 0 and info["interlace"] == 0, rel + ": unexpected PNG flags")
    check(info["palette"] is not None and len(info["palette"]) == 768, rel + ": PLTE must hold 256 colours")
    raw = zlib.decompress(info["idat"])
    check(len(raw) == info["h"] * (info["w"] + 1), rel + ": IDAT scanline length mismatch")
    # our writer uses filter 0; check and collect pixels
    pixels = bytearray()
    stride = info["w"] + 1
    for y in range(info["h"]):
        row = raw[y * stride:(y + 1) * stride]
        check(row[0] == 0, rel + ": expected PNG filter type 0")
        pixels.extend(row[1:])
    info["pixels"] = bytes(pixels)
    return info


def main():
    manifest_path = ART_ROOT / "manifest.json"
    check(manifest_path.exists(), "manifest.json missing")
    if not manifest_path.exists():
        return finish()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    check(manifest.get("schema") == "keel.art-manifest.v1", "manifest schema mismatch")
    check(manifest.get("license") == "CC0-1.0", "manifest license must be CC0-1.0")
    assets = manifest.get("assets", [])
    check(len(assets) > 80, "manifest has too few assets")
    paths = [a["path"] for a in assets]
    check(len(paths) == len(set(paths)), "duplicate asset paths in manifest")

    # ---- palette ----
    pal_json_path = ART_ROOT / "palette/palette.json"
    check(pal_json_path.exists(), "palette/palette.json missing")
    pal_doc = json.loads(pal_json_path.read_text(encoding="utf-8")) if pal_json_path.exists() else {}
    entries = pal_doc.get("entries", [])
    check(len(entries) == 256, "palette must have 256 entries, got %d" % len(entries))
    hexes = [e.get("hex") for e in entries]
    check(len(set(hexes)) == 256, "palette colours must be unique")
    check([e.get("index") for e in entries] == list(range(256)), "palette indices must be 0..255")
    check(pal_doc.get("transparent_index") == 0, "palette transparent_index must be 0")
    check(len(pal_doc.get("ramps", {})) == 15, "palette must define 15 ramps")
    palette_rgb = b"".join(bytes(e["rgb"]) for e in entries)
    # palette.png exactly maps x -> palette index x
    pal_png = ART_ROOT / "palette/palette.png"
    if pal_png.exists():
        pi = parse_png_header(pal_png.read_bytes(), "palette/palette.png")
        check(pi["w"] == 256 and pi["h"] == 1, "palette.png must be 256x1")
        check(pi["pixels"] == bytes(range(256)), "palette.png pixels must be indices 0..255")
    gpl_path = ART_ROOT / "palette/palette.gpl"
    if gpl_path.exists():
        gpl = gpl_path.read_text(encoding="utf-8")
        check(gpl.startswith("GIMP Palette"), "palette.gpl header missing")
        colour_lines = [l for l in gpl.splitlines() if re.match(r"^\s*\d+\s+\d+\s+\d+\t", l)]
        check(len(colour_lines) == 256, "palette.gpl must have 256 colour lines, got %d" % len(colour_lines))

    # ---- assets: hash, PNG/SVG/JSON validity, dimensions, coverage ----
    parsed = {}
    kinds = {}
    for a in assets:
        rel = a["path"]
        check(not rel.startswith("/") and ".." not in Path(rel).parts, rel + ": path must be relative")
        p = ART_ROOT / rel
        check(p.exists(), rel + ": file missing")
        if not p.exists():
            continue
        data = p.read_bytes()
        check(len(data) == a.get("bytes"), rel + ": byte size mismatch")
        check(hashlib.sha256(data).hexdigest() == a.get("sha256"), rel + ": sha256 mismatch")
        check(a.get("description") and len(a["description"]) > 8, rel + ": description missing")
        check("placeholder" not in a.get("description", "").lower() and "tbd" not in a.get("description", "").lower(),
              rel + ": description looks like a placeholder")
        kind = a.get("kind", "")
        kinds.setdefault(kind, []).append(rel)
        fmt = a.get("format")
        if fmt == "png-indexed":
            info = parse_png_header(data, rel)
            parsed[rel] = info
            check(info["w"] == a.get("w") and info["h"] == a.get("h"), rel + ": manifest dimensions mismatch")
            check(info["palette"] == palette_rgb, rel + ": PLTE does not match shared Redoubt palette")
            transparent = bool(a.get("transparent"))
            if transparent:
                check(info["trns"] == b"\x00", rel + ": transparent PNG must have tRNS for index 0")
                check(0 in info["pixels"], rel + ": transparent PNG has no index-0 pixels")
            else:
                check(info["trns"] is None, rel + ": opaque PNG must not have tRNS")
        elif fmt == "svg":
            text = data.decode("utf-8")
            try:
                root = ET.fromstring(text)
            except ET.ParseError as exc:
                ERRORS.append(rel + ": invalid SVG XML: %s" % exc)
                root = None
            if root is not None:
                check(root.tag.endswith("svg"), rel + ": root element must be svg")
                check(root.tag.startswith("{http://www.w3.org/2000/svg}svg"), rel + ": SVG namespace missing")
            check("<script" not in text.lower(), rel + ": SVG must not contain scripts")
            check("@import" not in text.lower() and "@font-face" not in text.lower(), rel + ": SVG must not load external CSS/fonts")
            for m in re.finditer(r'(?:xlink:)?href="([^"]+)"', text):
                uri = m.group(1)
                check(uri.startswith("#") or uri.startswith("data:image/png;base64,"),
                      rel + ": SVG href must be internal or embedded PNG data URI, got " + uri[:40])
            check("http://" not in text.replace("http://www.w3.org/2000/svg", "") and "https://" not in text,
                  rel + ": SVG must not reference external URLs")
        elif fmt == "json":
            try:
                json.loads(data.decode("utf-8"))
            except Exception as exc:
                ERRORS.append(rel + ": invalid JSON: %s" % exc)

    # dimension/transparency rules per kind
    def check_kind(rel, w, h, transparent):
        info = parsed.get(rel)
        if not info:
            return
        check(info["w"] == w and info["h"] == h, rel + ": expected %dx%d, got %dx%d" % (w, h, info["w"], info["h"]))

    for rel in kinds.get("texture.wall", []) + kinds.get("texture.door", []) + kinds.get("texture.floor", []) + kinds.get("texture.ceiling", []):
        check_kind(rel, 64, 64, False)
        check(rel.endswith(".png"), rel + ": textures must be PNG")
    for rel in kinds.get("sprite.enemy", []) + kinds.get("sprite.item", []) + kinds.get("sprite.weapon", []):
        info = parsed.get(rel)
        if info:
            check(32 <= info["w"] <= 64 and 32 <= info["h"] <= 64, rel + ": sprite must be 32-64 px in both dimensions")
    for rel in kinds.get("sprite.mechanism", []):
        info = parsed.get(rel)
        if info:
            check(32 <= info["w"] <= 48 and 32 <= info["h"] <= 48,
                  rel + ": mechanism sprite must be 32-48 px in both dimensions")
    for rel in kinds.get("sprite.fx", []):
        check_kind(rel, 16, 16, True)
    for rel in kinds.get("sprite.fx.large", []):
        check_kind(rel, 32, 32, True)
    for rel in kinds.get("hud.status_bar", []):
        check_kind(rel, 320, 32, False)
    for rel in kinds.get("hud.status_bar.expanded", []):
        check_kind(rel, 320, 32, False)
    for rel in kinds.get("hud.crosshair", []):
        check_kind(rel, 16, 16, True)
    for rel in kinds.get("hud.icon", []):
        check_kind(rel, 16, 16, True)
    for rel in kinds.get("hud.emblem", []):
        check_kind(rel, 28, 28, True)
    for rel in kinds.get("hud.overlay", []):
        check_kind(rel, 320, 200, True)
    for rel in kinds.get("mockup", []):
        check_kind(rel, 320, 200, False)
    for rel in kinds.get("font", []):
        check(parsed.get(rel, {}).get("trns") == b"\x00", rel + ": font sheet must be transparent")
    check_kind("fonts/font_ui_8x8.png", 128, 48, True)
    check_kind("fonts/font_hud_16x16.png", 256, 16, True)

    # ---- explicit coverage checks ----
    def has(rel):
        return rel in paths

    walls = kinds.get("texture.wall", [])
    doors = kinds.get("texture.door", [])
    floors = kinds.get("texture.floor", [])
    ceilings = kinds.get("texture.ceiling", [])
    check(len(walls) >= 6, "need at least 6 wall textures")
    check(len(floors) >= 4, "need at least 4 floor textures/accents")
    check(len(ceilings) >= 4, "need at least 4 ceiling textures/accents")
    for req in ("door_iron", "door_key_amber", "door_key_verdigris", "door_key_crimson", "door_exit", "door_secret"):
        check(("textures/doors/%s.png" % req) in doors, "missing door texture " + req)
    for req in ("wall_beacon_brick", "wall_slate_block", "wall_rust_plate", "wall_steel_grate",
                "wall_verdigris_tile", "wall_moss_stone", "wall_signal_panel", "wall_beacon_inset"):
        check(("textures/walls/%s.png" % req) in walls, "missing wall texture " + req)
    for req in ("floor_slate", "floor_steel_plate", "floor_grate", "floor_wet_stone"):
        check(("textures/floors/%s.png" % req) in floors, "missing floor texture " + req)
    for req in ("ceiling_timber", "ceiling_vault", "ceiling_grate", "ceiling_skylight"):
        check(("textures/ceilings/%s.png" % req) in ceilings, "missing ceiling texture " + req)

    for enemy, frames in (
        ("sentinel", ["idle_00", "idle_01", "walk_00", "walk_01", "alert_00", "attack_00", "attack_01",
                      "hurt_00", "death_00", "death_01", "death_02"]),
        ("hound", ["idle_00", "walk_00", "walk_01", "alert_00", "attack_00", "attack_01",
                   "hurt_00", "death_00", "death_01", "death_02"]),
    ):
        for fr in frames:
            rel = "sprites/enemies/%s_%s.png" % (enemy, fr)
            check(has(rel), "missing enemy frame " + rel)
    for item in ("item_medkit", "item_stim", "item_ammo_rivet", "item_ammo_shell", "item_key_amber",
                 "item_key_verdigris", "item_key_crimson", "item_treasure_seal", "item_treasure_coins",
                 "item_weapon_tidecaster", "item_weapon_breacher", "item_beacon_core"):
        for fr in ("00", "01"):
            check(has("sprites/items/%s_%s.png" % (item, fr)), "missing item frame %s_%s" % (item, fr))
    for wpn in ("tidecaster", "breacher"):
        for fr in ("idle_00", "fire_00", "fire_01", "recover_00"):
            check(has("sprites/weapons/weapon_%s_%s.png" % (wpn, fr)), "missing weapon frame %s %s" % (wpn, fr))
    for fx in ("fx_bolt", "fx_hitspark", "fx_puff"):
        for fr in ("00", "01"):
            check(has("sprites/fx/%s_%s.png" % (fx, fr)), "missing fx frame %s_%s" % (fx, fr))

    for rel in ("hud/status_bar_320x32.png", "hud/crosshair_normal_16x16.png", "hud/crosshair_fire_16x16.png",
                "hud/crosshair_hit_16x16.png", "hud/crosshair_use_16x16.png", "hud/icon_vital_16x16.png",
                "hud/icon_key_empty_16x16.png", "hud/icon_key_amber_16x16.png",
                "hud/icon_key_verdigris_16x16.png", "hud/icon_key_crimson_16x16.png",
                "hud/emblem_idle_28x28.png", "hud/emblem_ready_28x28.png", "hud/emblem_alert_28x28.png",
                "hud/overlay_damage_320x200.png", "hud/overlay_dim_320x200.png",
                "fonts/font_ui_8x8.png", "fonts/font_hud_16x16.png", "fonts/font_metrics.json",
                "palette/palette.json", "palette/palette.png", "palette/palette_sheet.png", "palette/palette.gpl"):
        check(has(rel), "missing required asset " + rel)

    for mock in ("title_320x200.png", "menu_controls_320x200.png", "menu_volume_320x200.png",
                 "menu_credits_320x200.png", "gameplay_320x200.png", "pause_320x200.png",
                 "death_320x200.png", "win_320x200.png"):
        check(has("mockups/" + mock), "missing mockup " + mock)
    for layout in ("layout_reference_320x200.svg", "status_bar_320x32.svg",
                   "crosshair_states_16x16.svg", "menu_flow.svg"):
        check(has("layouts/" + layout), "missing layout " + layout)

    # ---- Phase 2 Wave 5B expansion coverage ----
    exp_walls = (
        "wall_forge_brick", "wall_undercroft_soot_brick", "wall_sluice_tile", "wall_canal_grille",
        "wall_boiler_plate", "wall_furnace_grate", "wall_garrison_plaster", "wall_reliquary_brick",
        "wall_spire_marble", "wall_spire_brick", "wall_observatory_panel", "wall_spire_window_slit",
        "wall_warden_relief", "wall_reactor_pipework", "wall_catwalk_backwall", "wall_reactor_coil",
    )
    for req in exp_walls:
        check(("textures/walls/%s.png" % req) in walls, "missing expansion wall texture " + req)
    check(len(walls) >= 24, "need at least 24 wall textures after Phase 2 expansion")
    for req in ("door_key_cobalt", "door_key_ivory", "door_beacon_shutter"):
        check(("textures/doors/%s.png" % req) in doors, "missing expansion door texture " + req)
    for wpn in ("arclance", "flenser", "hailcaster"):
        for fr in ("idle_00", "fire_00", "fire_01", "recover_00"):
            check(has("sprites/weapons/weapon_%s_%s.png" % (wpn, fr)),
                  "missing expansion weapon frame %s %s" % (wpn, fr))
    exp_enemy_frames = {
        "emplacement": ["idle_00", "idle_01", "alert_00", "attack_00", "attack_01",
                        "hurt_00", "death_00", "death_01", "death_02"],
        "striker": ["idle_00", "walk_00", "walk_01", "alert_00", "attack_00", "attack_01",
                    "hurt_00", "death_00", "death_01", "death_02"],
        "mortar": ["idle_00", "idle_01", "alert_00", "telegraph_00", "telegraph_01",
                   "attack_00", "attack_01", "hurt_00", "death_00", "death_01", "death_02"],
        "warden": ["idle_00", "idle_01", "alert_00", "phase1_00", "phase2_00", "phase3_00",
                   "telegraph_00", "telegraph_01", "attack_00", "attack_01", "sweep_00",
                   "charge_00", "summon_00", "hurt_00", "death_00", "death_01", "death_02"],
    }
    for enemy, frames in exp_enemy_frames.items():
        for fr in frames:
            check(has("sprites/enemies/%s_%s.png" % (enemy, fr)),
                  "missing expansion enemy frame %s_%s" % (enemy, fr))
        check(has("sprites/enemies/%s_alert_00.png" % enemy), "missing alert frame for " + enemy)
    for item in ("item_key_cobalt", "item_key_ivory", "item_ammo_cell", "item_ammo_charge",
                 "item_weapon_arclance", "item_weapon_flenser", "item_weapon_hailcaster"):
        for fr in ("00", "01"):
            check(has("sprites/items/%s_%s.png" % (item, fr)),
                  "missing expansion item frame %s_%s" % (item, fr))
    exp_mechanisms = {
        "mechanism_switch": 2, "mechanism_plate": 2, "mechanism_keg": 2, "mechanism_pylon": 2,
        "mechanism_core": 3, "mechanism_valve": 2, "mechanism_gate": 2, "mechanism_shutter": 2,
        "mechanism_vent": 3, "mechanism_cache": 2,
    }
    for mech, nframes in exp_mechanisms.items():
        for fi in range(nframes):
            check(has("sprites/mechanisms/%s_%02d.png" % (mech, fi)),
                  "missing mechanism frame %s_%02d" % (mech, fi))
    exp_fx = {"fx_arcbolt": 2, "fx_mortar_shell": 2, "fx_explosion": 4, "fx_steam": 2}
    for fx, nframes in exp_fx.items():
        for fi in range(nframes):
            check(has("sprites/fx/%s_%02d.png" % (fx, fi)),
                  "missing expansion fx frame %s_%02d" % (fx, fi))
    for colour in ("amber", "verdigris", "crimson", "cobalt", "ivory"):
        check(has("hud/icon_key_%s_16x16.png" % colour), "missing key HUD icon " + colour)
    check(has("hud/status_bar_expanded_320x32.png"), "missing expanded status bar source")
    for mock in ("chapter_select_320x200.png", "boss_arena_320x200.png", "gameplay_expanded_320x200.png"):
        check(has("mockups/" + mock), "missing expansion mockup " + mock)
    for layout in ("status_bar_expanded_320x32.svg", "loombright_art_direction.svg"):
        check(has("layouts/" + layout), "missing expansion layout " + layout)

    # count expansion sprite sets and frames from manifest groups
    exp_asset_by_path = {a["path"]: a for a in assets}
    exp_set_names = set()
    exp_sprite_frames = 0
    for rel in paths:
        if not rel.startswith("sprites/") or not rel.endswith(".png"):
            continue
        is_exp = (rel.startswith("sprites/mechanisms/")
                  or rel.startswith("sprites/weapons/weapon_arclance_")
                  or rel.startswith("sprites/weapons/weapon_flenser_")
                  or rel.startswith("sprites/weapons/weapon_hailcaster_")
                  or rel.startswith("sprites/fx/fx_arcbolt_")
                  or rel.startswith("sprites/fx/fx_mortar_shell_")
                  or rel.startswith("sprites/fx/fx_explosion_")
                  or rel.startswith("sprites/fx/fx_steam_")
                  or rel.startswith("sprites/items/item_key_cobalt_")
                  or rel.startswith("sprites/items/item_key_ivory_")
                  or rel.startswith("sprites/items/item_ammo_cell_")
                  or rel.startswith("sprites/items/item_ammo_charge_")
                  or rel.startswith("sprites/items/item_weapon_arclance_")
                  or rel.startswith("sprites/items/item_weapon_flenser_")
                  or rel.startswith("sprites/items/item_weapon_hailcaster_")
                  or rel.startswith("sprites/enemies/emplacement_")
                  or rel.startswith("sprites/enemies/striker_")
                  or rel.startswith("sprites/enemies/mortar_")
                  or rel.startswith("sprites/enemies/warden_"))
        if is_exp:
            exp_sprite_frames += 1
            grp = exp_asset_by_path.get(rel, {}).get("group")
            check(bool(grp), rel + ": expansion sprite needs a manifest group")
            if grp:
                exp_set_names.add(grp)
    check(len(exp_set_names) >= 28, "need at least 28 expansion sprite sets, got %d" % len(exp_set_names))
    check(exp_sprite_frames >= 100, "need at least 100 expansion sprite frames, got %d" % exp_sprite_frames)

    # manifest groups: frames must exist on disk
    for g in manifest.get("groups", []):
        check(bool(g.get("name")) and bool(g.get("frames", g.get("states"))), "group missing frames")
        if g["name"] == "crosshair_states":
            for st in g["states"]:
                check(has("hud/crosshair_%s_16x16.png" % st), "group crosshair missing state " + st)
        elif g["name"] == "emblem_states":
            for st in g["states"]:
                check(has("hud/emblem_%s_28x28.png" % st), "group emblem missing state " + st)

    # ---- no stray files inside assets/source/art ----
    covered = set(paths)
    covered.update({"manifest.json", "README.md"})
    for p in TOOLS_DIR.glob("*.py"):
        covered.add("tools/" + p.name)
    for p in sorted(ART_ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ART_ROOT).as_posix()
        if "__pycache__" in rel or rel.endswith(".pyc"):
            continue
        check(rel in covered, "unlisted file under assets/source/art: " + rel)

    # ---- docs ----
    art_doc = REPO_ROOT / "docs/ART.md"
    hud_doc = REPO_ROOT / "docs/HUD.md"
    check(art_doc.exists(), "docs/ART.md missing")
    check(hud_doc.exists(), "docs/HUD.md missing")
    if art_doc.exists():
        t = art_doc.read_text(encoding="utf-8")
        low = t.lower()
        for needle in ("256", "64", "320", "200", "wolfenstein", "cc0-1.0", "palette", "animation",
                       "crosshair", "menu", "trademark", "no third-party", "32",
                       "arclance", "flenser", "hailcaster", "emplacement", "striker", "mortar",
                       "warden", "cobalt", "ivory", "loombright", "kui", "expansion",
                       "mechanism", "chapter select"):
            check(needle in low, "docs/ART.md missing required content: " + needle)
        check("TBD" not in t and "TODO" not in t, "docs/ART.md contains TBD/TODO")
    if hud_doc.exists():
        t = hud_doc.read_text(encoding="utf-8")
        low = t.lower()
        for needle in ("320", "200", "status bar", "crosshair", "pause", "death", "win", "credits",
                       "controls", "volume", "message", "emblem", "title",
                       "chapter select", "warden", "kui", "cobalt", "ivory", "expanded",
                       "hud.field", "hud.sprite", "ammo", "boss"):
            check(needle in low, "docs/HUD.md missing required content: " + needle)
        check("TBD" not in t and "TODO" not in t, "docs/HUD.md contains TBD/TODO")

    # ---- credits ----
    credits_path = REPO_ROOT / "assets/CREDITS.md"
    check(credits_path.exists(), "assets/CREDITS.md missing")
    if credits_path.exists():
        ct = credits_path.read_text(encoding="utf-8")
        for rel in sorted(paths):
            check(rel in ct, "assets/CREDITS.md missing provenance row for " + rel)
        for rel in ["README.md", "manifest.json"] + ["tools/" + p.name for p in sorted(TOOLS_DIR.glob("*.py"))]:
            check(rel in ct, "assets/CREDITS.md missing provenance row for " + rel)
        low = ct.lower()
        check("cc0-1.0" in low, "CREDITS missing CC0-1.0")
        check("wolfenstein" in low, "CREDITS missing Wolf3D/id exclusion statement")
        check("no third-party" in low, "CREDITS missing no-third-party statement")
        check("original" in low, "CREDITS missing originality statement")

    # counts summary
    print("art assets: %d (%d PNG, %d SVG, %d JSON/other)" % (
        len(assets),
        sum(1 for a in assets if a.get("format") == "png-indexed"),
        sum(1 for a in assets if a.get("format") == "svg"),
        sum(1 for a in assets if a.get("format") not in ("png-indexed", "svg")),
    ))
    print("kinds: " + ", ".join("%s=%d" % (k, len(v)) for k, v in sorted(kinds.items())))
    return finish()


def finish():
    if ERRORS:
        print("VERIFY ART FAILED (%d errors)" % len(ERRORS))
        for e in ERRORS[:80]:
            print("  - " + e)
        if len(ERRORS) > 80:
            print("  ... %d more" % (len(ERRORS) - 80))
        return 1
    print("VERIFY ART OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
