#!/usr/bin/env python3
"""Convert W1C source art and the Wave 2 audio bank into Redoubt pack assets.

Python 3 standard library only. Reads:
  - assets/source/art/palette/palette.json            -> art/palette.kpal
  - assets/source/art/fonts/font_ui_8x8.png           -> fonts/redoubt_ui.kfont
  - assets/source/art/textures/{walls,doors}/*.png    -> textures/*.ktex
  - assets/source/art/sprites/**/*.png                -> sprites/*.ktex
  - assets/source/audio/{bank.ksnd,sfx/*.wav,music/*.wav}
                                                      -> audio/ (byte-identical)
into the Redoubt pack root (content/redoubt/). Generated pack assets are
CC0-1.0 originals; this script is MIT OR Apache-2.0.

Usage:
    python3 -B content/redoubt/tools/import_assets.py --write
    python3 -B content/redoubt/tools/import_assets.py --check
"""

from __future__ import annotations

import json
import struct
import sys
import zlib
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PACK_ROOT.parent.parent
ART_ROOT = REPO_ROOT / "assets" / "source" / "art"
AUDIO_ROOT = REPO_ROOT / "assets" / "source" / "audio"
TOOL_REL = "content/redoubt/tools/import_assets.py"

WALLS = (
    "wall_beacon_brick",
    "wall_slate_block",
    "wall_rust_plate",
    "wall_steel_grate",
    "wall_verdigris_tile",
    "wall_moss_stone",
    "wall_signal_panel",
    "wall_beacon_inset",
)

DOORS = (
    "door_iron",
    "door_key_amber",
    "door_key_verdigris",
    "door_key_crimson",
    "door_exit",
    "door_secret",
)

ENEMY_FRAMES = {
    "sentinel": (
        "idle_00",
        "idle_01",
        "walk_00",
        "walk_01",
        "alert_00",
        "attack_00",
        "attack_01",
        "hurt_00",
        "death_00",
        "death_01",
        "death_02",
    ),
    "hound": (
        "idle_00",
        "walk_00",
        "walk_01",
        "alert_00",
        "attack_00",
        "attack_01",
        "hurt_00",
        "death_00",
        "death_01",
        "death_02",
    ),
}

WEAPON_FRAMES = ("idle_00", "fire_00", "fire_01", "recover_00")

ITEM_NAMES = (
    "item_medkit",
    "item_stim",
    "item_ammo_rivet",
    "item_ammo_shell",
    "item_key_amber",
    "item_key_verdigris",
    "item_key_crimson",
    "item_treasure_seal",
    "item_treasure_coins",
    "item_weapon_tidecaster",
    "item_weapon_breacher",
    "item_beacon_core",
)

FX_NAMES = ("fx_bolt", "fx_hitspark", "fx_puff")


def read_indexed_png(path: Path, expected_plte: bytes) -> tuple[int, int, list[list[int]]]:
    """Decode an 8-bit indexed, non-interlaced PNG into palette-index rows."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: bad PNG signature")
    off = 8
    width = height = bit_depth = color_type = interlace = None
    plte = None
    idat = bytearray()
    while off < len(data):
        length, ctype = struct.unpack(">I4s", data[off : off + 8])
        chunk = data[off + 8 : off + 8 + length]
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = (
                struct.unpack(">IIBBBBB", chunk)
            )
        elif ctype == b"PLTE":
            plte = chunk
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
        off += 12 + length
    if width is None or height is None:
        raise ValueError(f"{path}: missing IHDR")
    if bit_depth != 8 or color_type != 3 or interlace != 0:
        raise ValueError(f"{path}: expected 8-bit indexed non-interlaced PNG")
    if plte != expected_plte:
        raise ValueError(f"{path}: PNG palette differs from Redoubt palette.json")
    raw = zlib.decompress(bytes(idat))
    stride = width
    rows: list[list[int]] = []
    prev = bytearray(stride)
    pos = 0
    for _y in range(height):
        ftype = raw[pos]
        pos += 1
        line = bytearray(raw[pos : pos + stride])
        pos += stride
        for x in range(stride):
            a = line[x - 1] if x > 0 else 0
            b = prev[x]
            c = prev[x - 1] if x > 0 else 0
            if ftype == 0:
                pass
            elif ftype == 1:
                line[x] = (line[x] + a) & 0xFF
            elif ftype == 2:
                line[x] = (line[x] + b) & 0xFF
            elif ftype == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 0xFF
            else:
                raise ValueError(f"{path}: bad PNG filter {ftype}")
        rows.append(list(line))
        prev = line
    return width, height, rows


def kpal_text(palette_json: dict) -> str:
    entries = palette_json["entries"]
    if len(entries) != 256:
        raise ValueError("palette.json must have 256 entries")
    lines = [
        "kiln-palette 1",
        "; Redoubt 256-colour palette (W1C assets/source/art/palette/palette.json),",
        "; original work dedicated CC0-1.0. Generated by " + TOOL_REL + ".",
    ]
    for i, entry in enumerate(entries):
        if entry["index"] != i:
            raise ValueError(f"palette entry {i} has index {entry['index']}")
        r, g, b = entry["rgb"]
        lines.append(f"{r:02X}{g:02X}{b:02X}")
    return "\n".join(lines) + "\n"


def kfont_text(rows_2d: list[list[int]]) -> str:
    """Convert the W1C 8x8 UI font sheet (ASCII 32..126) to .kfont version 1."""
    height = 8
    width = 8
    lines = [
        "kiln-font 1",
        "; Redoubt UI bitmap font (ASCII 32..126) extracted from the original",
        "; W1C source sheet assets/source/art/fonts/font_ui_8x8.png (CC0-1.0).",
        "; Generated by " + TOOL_REL + ".",
        "[font]",
        "name = redoubt_ui",
        f"height = {height}",
        "line_height = 10",
        "fallback = 63",
        "[glyphs]",
    ]
    sheet_w = len(rows_2d[0])
    sheet_h = len(rows_2d)
    if (sheet_w, sheet_h) != (128, 48):
        raise ValueError(f"unexpected UI font sheet size {sheet_w}x{sheet_h}")
    for cp in range(32, 127):
        idx = cp - 32
        col = idx % 16
        row = idx // 16
        lines.append(f"glyph {cp} {width} {width}")
        for y in range(8):
            glyph_row = []
            for x in range(8):
                px = rows_2d[row * 8 + y][col * 8 + x]
                if px == 0:
                    glyph_row.append(".")
                elif px == 1:
                    glyph_row.append("#")
                else:
                    raise ValueError(f"font glyph {cp} uses unexpected palette index {px}")
            lines.append("".join(glyph_row))
    return "\n".join(lines) + "\n"


def ktex_text(
    name: str,
    kind: str,
    frames: list[list[list[int]]],
    transparent: int,
) -> str:
    height = len(frames[0])
    width = len(frames[0][0])
    lines = [
        "kiln-texture 1",
        "; Original W1C Redoubt source art converted to indexed .ktex (CC0-1.0).",
        "; Generated by " + TOOL_REL + ".",
        "[texture]",
        f"name = {name}",
        f"kind = {kind}",
        f"size = {width} {height}",
        f"frames = {len(frames)}",
        f"transparent = {transparent}",
    ]
    for frame in frames:
        lines.append("[frame]")
        for row in frame:
            if len(row) != width:
                raise ValueError(f"{name}: row width mismatch")
            lines.append(" ".join(f"{px:02X}" for px in row))
    return "\n".join(lines) + "\n"


def build_outputs() -> dict[str, bytes]:
    palette = json.loads((ART_ROOT / "palette" / "palette.json").read_text(encoding="utf-8"))
    if len(palette["entries"]) != 256:
        raise ValueError("source palette must contain 256 entries")
    plte = bytes(v for entry in palette["entries"] for v in entry["rgb"])

    outputs: dict[str, bytes] = {}
    outputs["art/palette.kpal"] = kpal_text(palette).encode("utf-8")

    _fw, _fh, font_rows = read_indexed_png(
        ART_ROOT / "fonts" / "font_ui_8x8.png", plte
    )
    outputs["fonts/redoubt_ui.kfont"] = kfont_text(font_rows).encode("utf-8")

    for name in WALLS:
        w, h, rows = read_indexed_png(ART_ROOT / "textures" / "walls" / f"{name}.png", plte)
        if (w, h) != (64, 64):
            raise ValueError(f"{name}: expected 64x64, got {w}x{h}")
        outputs[f"textures/{name}.ktex"] = ktex_text(
            name, "texture", [rows], -1
        ).encode("utf-8")

    for name in DOORS:
        w, h, rows = read_indexed_png(ART_ROOT / "textures" / "doors" / f"{name}.png", plte)
        if (w, h) != (64, 64):
            raise ValueError(f"{name}: expected 64x64, got {w}x{h}")
        outputs[f"textures/{name}.ktex"] = ktex_text(
            name, "texture", [rows], -1
        ).encode("utf-8")

    for name, frames in ENEMY_FRAMES.items():
        decoded = []
        size = None
        for frame in frames:
            _w, _h, rows = read_indexed_png(
                ART_ROOT / "sprites" / "enemies" / f"{name}_{frame}.png", plte
            )
            if size is None:
                size = (len(rows[0]), len(rows))
            elif size != (len(rows[0]), len(rows)):
                raise ValueError(f"{name}: inconsistent frame size")
            decoded.append(rows)
        outputs[f"sprites/{name}.ktex"] = ktex_text(
            name, "sprite", decoded, 0
        ).encode("utf-8")

    for weapon in ("weapon_tidecaster", "weapon_breacher"):
        decoded = []
        for frame in WEAPON_FRAMES:
            _w, _h, rows = read_indexed_png(
                ART_ROOT / "sprites" / "weapons" / f"{weapon}_{frame}.png", plte
            )
            decoded.append(rows)
        outputs[f"sprites/{weapon}.ktex"] = ktex_text(
            weapon, "sprite", decoded, 0
        ).encode("utf-8")

    for item in ITEM_NAMES:
        decoded = []
        for frame in ("00", "01"):
            _w, _h, rows = read_indexed_png(
                ART_ROOT / "sprites" / "items" / f"{item}_{frame}.png", plte
            )
            decoded.append(rows)
        outputs[f"sprites/{item}.ktex"] = ktex_text(
            item, "sprite", decoded, 0
        ).encode("utf-8")

    for fx in FX_NAMES:
        decoded = []
        for frame in ("00", "01"):
            _w, _h, rows = read_indexed_png(
                ART_ROOT / "sprites" / "fx" / f"{fx}_{frame}.png", plte
            )
            decoded.append(rows)
        outputs[f"sprites/{fx}.ktex"] = ktex_text(fx, "sprite", decoded, 0).encode(
            "utf-8"
        )

    # The source bank is rooted at assets/source/audio (paths sfx/... and
    # music/...); the pack bank lives at audio/bank.ksnd inside content/redoubt,
    # so its WAV paths are prefixed with audio/ to stay pack-root relative.
    bank_lines: list[str] = []
    for raw_line in (AUDIO_ROOT / "bank.ksnd").read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("sound "):
            tokens = stripped.split()
            if len(tokens) == 5:
                tokens[2] = "audio/" + tokens[2]
                bank_lines.append(" ".join(tokens))
                continue
        if raw_line.startswith("; Original Redoubt sound bank"):
            bank_lines.append("; Redoubt pack sound bank (copied from assets/source/audio/bank.ksnd")
            bank_lines.append("; with WAV paths made relative to the content/redoubt pack root).")
            continue
        if raw_line.startswith("; assets/source/audio/tools/generate_audio.py"):
            bank_lines.append("; Paths are pack-root relative per docs/FORMATS.md section 6.2.")
            continue
        bank_lines.append(raw_line)
    outputs["audio/bank.ksnd"] = ("\n".join(bank_lines).rstrip("\n") + "\n").encode("utf-8")
    for path in sorted((AUDIO_ROOT / "sfx").glob("*.wav")):
        outputs[f"audio/sfx/{path.name}"] = path.read_bytes()
    for path in sorted((AUDIO_ROOT / "music").glob("*.wav")):
        outputs[f"audio/music/{path.name}"] = path.read_bytes()
    return outputs


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("--write", "--check"):
        print(f"usage: {argv[0]} --write|--check", file=sys.stderr)
        return 2
    mode = argv[1]
    outputs = build_outputs()
    if mode == "--write":
        for rel, data in outputs.items():
            path = PACK_ROOT / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        print(f"import_assets: wrote {len(outputs)} files under {PACK_ROOT}")
        return 0
    errors: list[str] = []
    for rel, data in sorted(outputs.items()):
        path = PACK_ROOT / rel
        if not path.is_file():
            errors.append(f"missing: {rel}")
        elif path.read_bytes() != data:
            errors.append(f"changed/stale: {rel}")
    generated_dirs = ("art", "fonts", "textures", "sprites", "audio")
    for dirname in generated_dirs:
        base = PACK_ROOT / dirname
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file():
                rel = path.relative_to(PACK_ROOT).as_posix()
                if rel not in outputs:
                    errors.append(f"unexpected file: {rel}")
    if errors:
        for err in errors:
            print(f"import_assets: {err}", file=sys.stderr)
        return 1
    print(f"import_assets: OK ({len(outputs)} files byte-identical to source art/audio)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
