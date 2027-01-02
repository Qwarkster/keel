"""Loombright source-art library: 256-colour indexed palette (kiln-palette
source), indexed PNG writer, original Loombright bitmap fonts (8x8 UI and
16x16 display, plus .kfont sources) and pixel-art drawing helpers.

Original, deterministic, pure Python standard library. No wall clock, no OS
randomness, no third-party fonts or art. This is a source-art generator
library, not engine or runtime code.

The Loombright palette is separate from the Redoubt palette: 16 system
entries (indices 0-15, the "ink" group) plus 15 sixteen-step ramps
(indices 16-255). Index 0 is the transparent key for sprites, fonts and HUD.
"""

from __future__ import annotations

import math
import struct
import zlib

PALETTE_NAME = "Loombright 256"

# ---------------------------------------------------------------------------
# Palette: 16 system colours (indices 0-15) + 15 ramps of 16 steps.
# ---------------------------------------------------------------------------

SYSTEM_COLORS = [
    ("void", (0, 0, 0)),
    ("white", (255, 250, 236)),
    ("ink", (10, 9, 13)),
    ("black", (3, 3, 4)),
    ("text_parchment", (246, 238, 214)),
    ("ui_candle", (255, 206, 92)),
    ("ui_candle_dim", (172, 118, 36)),
    ("ui_warn", (224, 84, 64)),
    ("ui_warn_dark", (128, 36, 32)),
    ("ui_ok", (104, 196, 120)),
    ("ui_sky", (110, 168, 214)),
    ("ui_blueprint", (64, 104, 164)),
    ("ui_plum", (156, 112, 168)),
    ("ui_steel", (132, 140, 152)),
    ("ui_shadow", (26, 32, 44)),
    ("ui_gold", (236, 190, 92)),
]

# 15 named ramps x 16 steps, built from five hand-picked stops at steps
# 0, 4, 8, 12 and 15. Direction: warm candle/workshop against cool indigo
# blueprint shadow. Every stop is newly authored for Loombright.
RAMPS = [
    ("loom_bone", [(28, 22, 16), (84, 72, 56), (158, 140, 112), (220, 206, 178), (250, 242, 222)]),
    ("brass", [(40, 28, 10), (108, 78, 24), (184, 138, 46), (232, 194, 96), (255, 240, 184)]),
    ("indigo", [(7, 9, 26), (22, 30, 64), (44, 58, 108), (88, 104, 166), (170, 186, 226)]),
    ("patina", [(8, 28, 23), (28, 78, 67), (60, 136, 117), (126, 192, 172), (210, 242, 230)]),
    ("candle", [(44, 28, 6), (126, 78, 18), (208, 142, 44), (248, 202, 100), (255, 243, 200)]),
    ("wool_red", [(42, 10, 12), (112, 28, 32), (176, 60, 52), (224, 122, 100), (255, 208, 192)]),
    ("spindle", [(12, 17, 22), (44, 58, 70), (94, 110, 124), (158, 176, 192), (228, 238, 246)]),
    ("sage", [(16, 26, 16), (44, 68, 36), (88, 122, 64), (144, 180, 104), (214, 236, 192)]),
    ("plum", [(21, 13, 32), (52, 36, 76), (96, 68, 128), (150, 116, 180), (220, 204, 236)]),
    ("linen", [(42, 36, 28), (110, 98, 76), (180, 164, 132), (228, 216, 188), (255, 248, 232)]),
    ("soot", [(8, 8, 8), (34, 34, 34), (70, 69, 68), (124, 121, 116), (190, 186, 176)]),
    ("oak", [(28, 15, 8), (76, 42, 20), (140, 84, 42), (200, 142, 86), (242, 204, 160)]),
    ("mist", [(16, 26, 34), (50, 74, 88), (100, 130, 144), (166, 192, 202), (240, 248, 250)]),
    ("gold", [(44, 32, 8), (122, 92, 20), (198, 154, 46), (240, 204, 98), (255, 244, 196)]),
    ("rose", [(36, 16, 22), (94, 44, 54), (154, 86, 98), (208, 142, 152), (248, 214, 218)]),
]

STOP_POSITIONS = [0, 4, 8, 12, 15]


def _interp_stop(stops, step):
    lo = 0
    while lo < len(STOP_POSITIONS) - 2 and step > STOP_POSITIONS[lo + 1]:
        lo += 1
    p0, p1 = STOP_POSITIONS[lo], STOP_POSITIONS[lo + 1]
    t = 0.0 if p1 == p0 else (step - p0) / (p1 - p0)
    c0, c1 = stops[lo], stops[lo + 1]
    return tuple(int(round(c0[k] + (c1[k] - c0[k]) * t)) for k in range(3))


def _build_palette():
    entries = []
    for i, name in enumerate(SYSTEM_COLORS):
        rgb = SYSTEM_COLORS[i][1]
        entries.append({"index": i, "name": name, "hex": "#%02x%02x%02x" % rgb,
                        "rgb": list(rgb), "group": "system", "step": None})
    ramp_ranges = {}
    for r, (rname, stops) in enumerate(RAMPS):
        base = 16 + r * 16
        ramp_ranges[rname] = (base, base + 15)
        for step in range(16):
            rgb = _interp_stop(stops, step)
            entries.append({"index": base + step, "name": "%s.%02d" % (rname, step),
                            "hex": "#%02x%02x%02x" % rgb, "rgb": list(rgb), "group": rname,
                            "step": step})
    return entries, ramp_ranges


PALETTE, RAMP_RANGES = _build_palette()
PALETTE_RGB = [tuple(e["rgb"]) for e in PALETTE]
RAMP_START = {name: rng[0] for name, rng in RAMP_RANGES.items()}
RAMP_NAMES = [r[0] for r in RAMPS]
_RAMP_ORDER = [r[0] for r in RAMPS]

if len(PALETTE) != 256 or len({e["hex"] for e in PALETTE}) != 256:
    raise ValueError("Loombright palette must hold 256 unique colours")


def ramp(name, step):
    return 16 + _RAMP_ORDER.index(name) * 16 + max(0, min(15, int(step)))


INDEX_RAMP = {0: ("void", 0)}
for _i in range(16, 256):
    INDEX_RAMP[_i] = (PALETTE[_i]["group"], PALETTE[_i]["step"])


def lighten(idx, amount):
    if idx < 16:
        return idx
    name, step = INDEX_RAMP[idx]
    return ramp(name, min(15, step + amount))


def darken(idx, amount, floor=1):
    if idx < 16:
        return idx
    name, step = INDEX_RAMP[idx]
    return ramp(name, max(floor, step - amount))


# System-colour aliases (indices 0-15).
VOID, WHITE, INK, BLACK = 0, 1, 2, 3
CREAM, CANDLE, CANDLE_DIM, WARN, WARN_DARK = 4, 5, 6, 7, 8
OK, SKY, BLUEPRINT, PLUM, STEEL, SHADOW, GOLD = 9, 10, 11, 12, 13, 14, 15


# ---------------------------------------------------------------------------
# Indexed PNG (colour type 3, bit depth 8) writer
# ---------------------------------------------------------------------------

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def encode_png_indexed(width, height, pixels, palette_rgb=None, transparent_index=None, level=9):
    palette_rgb = palette_rgb or PALETTE_RGB
    if len(palette_rgb) != 256:
        raise ValueError("palette must have 256 entries")
    if len(pixels) != width * height:
        raise ValueError("pixel count mismatch")
    maxp = max(pixels) if pixels else 0
    if maxp > 255:
        raise ValueError("pixel index out of range")
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0)
    plte = b"".join(bytes(c) for c in palette_rgb)
    out = [PNG_SIG, _chunk(b"IHDR", ihdr), _chunk(b"PLTE", plte)]
    if transparent_index is not None:
        if transparent_index != 0:
            raise ValueError("only index 0 transparency is supported")
        out.append(_chunk(b"tRNS", b"\x00"))
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * width:(y + 1) * width])
    out.append(_chunk(b"IDAT", zlib.compress(bytes(raw), level)))
    out.append(_chunk(b"IEND", b""))
    return b"".join(out)


# ---------------------------------------------------------------------------
# Original Loombright UI font: 5x7 ink in an 8x8 cell, fixed 8 px advance.
# Rows 0-6 hold uppercase/digits/x-height lowercase; row 7 holds descenders.
# A new glyph table authored for Loombright ("loom-cut": squared terminals,
# serifed I, pointed A, high-waisted M/N).
# ---------------------------------------------------------------------------

_UI_ROWS = {
    "SP": "...../...../...../...../...../...../...../.....",
    "!": "..#../..#../..#../..#../..#../...../..#../.....",
    '"': ".#.#./.#.#./...../...../...../...../...../.....",
    "#": ".#.#./#####/.#.#./.#.#./#####/.#.#./...../.....",
    "$": "..#../.####/#.#../.###./..#.#/####./..#../.....",
    "%": "##..#/##.#./...#./..#../.#.../.#.##/#..##/.....",
    "&": ".##../#..#./#...#/.##../#.#.#/#..#./.##.#/.....",
    "'": "..#../..#../...../...../...../...../...../.....",
    "(": "...#./..#../.#.../.#.../.#.../..#../...#./.....",
    ")": ".#.../..#../...#./...#./...#./..#../.#.../.....",
    "*": "...../#.#.#/.###./#####/.###./#.#.#/...../.....",
    "+": "...../..#../..#../#####/..#../..#../...../.....",
    ",": "...../...../...../...../...../..#../..#../.#...",
    "-": "...../...../...../#####/...../...../...../.....",
    ".": "...../...../...../...../...../.##../.##../.....",
    "SLASH": "....#/....#/...#./..#../.#.../#..../#..../.....",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###./.....",
    "1": "..#../.##../..#../..#../..#../..#../.###./.....",
    "2": ".###./#...#/....#/...#./..#../.#.../#####/.....",
    "3": "####./....#/....#/.###./....#/....#/####./.....",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#./.....",
    "5": "#####/#..../####./....#/....#/#...#/.###./.....",
    "6": "..##./.#.../#..../####./#...#/#...#/.###./.....",
    "7": "#####/....#/...#./..#../..#../..#../..#../.....",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###./.....",
    "9": ".###./#...#/#...#/.####/....#/...#./.##../.....",
    ":": "...../..#../..#../...../..#../..#../...../.....",
    ";": "...../..#../..#../...../..#../..#../..#../.#...",
    "<": "...#./..#../.#.../#..../.#.../..#../...#./.....",
    "=": "...../...../#####/...../#####/...../...../.....",
    ">": ".#.../..#../...#./....#/...#./..#../.#.../.....",
    "?": ".###./#...#/....#/...#./..#../...../..#../.....",
    "@": ".###./#...#/#.###/#.#.#/#.###/#..../.###./.....",
    "A": "..#../.#.#./#...#/#...#/#####/#...#/#...#/.....",
    "B": "####./#...#/#...#/####./#...#/#...#/####./.....",
    "C": ".###./#...#/#..../#..../#..../#...#/.###./.....",
    "D": "###../#..#./#...#/#...#/#...#/#..#./###../.....",
    "E": "#####/#..../#..../####./#..../#..../#####/.....",
    "F": "#####/#..../#..../####./#..../#..../#..../.....",
    "G": ".###./#...#/#..../#.###/#...#/#...#/.###./.....",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#/.....",
    "I": "###../.#.../.#.../.#.../.#.../.#.../###../.....",
    "J": "..###/...#./...#./...#./...#./#..#./.##../.....",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#/.....",
    "L": "#..../#..../#..../#..../#..../#..../#####/.....",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#/.....",
    "N": "#...#/##..#/#.#.#/#.#.#/#..##/#...#/#...#/.....",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###./.....",
    "P": "####./#...#/#...#/####./#..../#..../#..../.....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#/.....",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#/.....",
    "S": ".####/#..../#..../.###./....#/....#/####./.....",
    "T": "#####/..#../..#../..#../..#../..#../..#../.....",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###./.....",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#../.....",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#/.....",
    "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#/.....",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#../.....",
    "Z": "#####/....#/...#./..#../.#.../#..../#####/.....",
    "[": ".###./.#.../.#.../.#.../.#.../.#.../.###./.....",
    "BSLASH": "#..../.#.../.#.../..#../...#./...#./....#/.....",
    "]": ".###./...#./...#./...#./...#./...#./.###./.....",
    "^": "..#../.#.#./#...#/...../...../...../...../.....",
    "_": "...../...../...../...../...../...../...../#####",
    "`": ".#.../..#../...../...../...../...../...../.....",
    "a": "...../...../.###./....#/.####/#...#/.####/.....",
    "b": "#..../#..../####./#...#/#...#/#...#/####./.....",
    "c": "...../...../.###./#..../#..../#..../.###./.....",
    "d": "....#/....#/.####/#...#/#...#/#...#/.####/.....",
    "e": "...../...../.###./#...#/#####/#..../.###./.....",
    "f": "..##./.#.../###../.#.../.#.../.#.../.#.../.....",
    "g": "...../...../.####/#...#/#...#/.####/....#/.###.",
    "h": "#..../#..../####./#...#/#...#/#...#/#...#/.....",
    "i": "..#../...../.##../..#../..#../..#../.###./.....",
    "j": "...#./...../..##./...#./...#./...#./#..#./.##..",
    "k": "#..../#..../#..#./#.#../##.../#.#../#..#./.....",
    "l": ".##../..#../..#../..#../..#../..#../.###./.....",
    "m": "...../...../##.#./#.#.#/#.#.#/#.#.#/#.#.#/.....",
    "n": "...../...../####./#...#/#...#/#...#/#...#/.....",
    "o": "...../...../.###./#...#/#...#/#...#/.###./.....",
    "p": "...../...../####./#...#/#...#/####./#..../#....",
    "q": "...../...../.####/#...#/#...#/.####/....#/....#",
    "r": "...../...../#.##./##..#/#..../#..../#..../.....",
    "s": "...../...../.####/#..../.###./....#/####./.....",
    "t": ".#.../.#.../###../.#.../.#.../.#..#/..##./.....",
    "u": "...../...../#...#/#...#/#...#/#...#/.####/.....",
    "v": "...../...../#...#/#...#/#...#/.#.#./..#../.....",
    "w": "...../...../#...#/#.#.#/#.#.#/#.#.#/##.##/.....",
    "x": "...../...../#...#/.#.#./..#../.#.#./#...#/.....",
    "y": "...../...../#...#/#...#/#...#/.####/....#/.###.",
    "z": "...../...../#####/...#./..#../.#.../#####/.....",
    "{": "...#./..#../..#../.#.../..#../..#../...#./.....",
    "BAR": "..#../..#../..#../..#../..#../..#../..#../.....",
    "}": ".#.../..#../..#../...#./..#../..#../.#.../.....",
    "~": "...../...../.#.../#.#.#/...#./...../...../.....",
}

_UI_CHAR_TO_TOKEN = {" ": "SP", "/": "SLASH", "\\": "BSLASH", "|": "BAR"}


def _parse_glyphs(table, tokens):
    out = {}
    for token, rows_s in table.items():
        rows = rows_s.split("/")
        if len(rows) != 8 or any(len(r) != 5 or set(r) - set(".#") for r in rows):
            raise ValueError("bad Loombright glyph %r" % token)
        tokens[token] = tuple(tuple(1 if c == "#" else 0 for c in row) for row in rows)
    return tokens


UI_GLYPHS = {}
for _cp in range(32, 127):
    _ch = chr(_cp)
    _tok = _UI_CHAR_TO_TOKEN.get(_ch, _ch)
    if _tok not in _UI_ROWS:
        raise ValueError("missing UI glyph for %r" % _ch)
    _rows = _UI_ROWS[_tok].split("/")
    if len(_rows) != 8 or any(len(r) != 5 or set(r) - set(".#") for r in _rows):
        raise ValueError("bad UI glyph %r" % _tok)
    UI_GLYPHS[_ch] = tuple(tuple(1 if c == "#" else 0 for c in row) for row in _rows)
if len(UI_GLYPHS) != 95:
    raise ValueError("expected 95 Loombright UI glyphs")

FONT_CELL = 8
UI_ADVANCE = 8

# ---------------------------------------------------------------------------
# Original Loombright 16x16 display font: uppercase, digits and signs drawn
# at 2x into a 16x16 cell (10x14 ink at cell offset (2, 0); advance 16).
# ---------------------------------------------------------------------------

DISPLAY_ORDER = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-x/%:.!?"

_DISPLAY_ROWS = {
    "SP": "...../...../...../...../...../...../.....",
    "A": ".###./#...#/#####/#...#/#...#/#...#/#...#",
    "B": "####./#...#/####./#...#/#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../####./#..../#..../#..../#####",
    "F": "#####/#..../####./#..../#..../#..../#....",
    "G": ".###./#...#/#..../#.###/#...#/#...#/.###.",
    "H": "#...#/#...#/#####/#...#/#...#/#...#/#...#",
    "I": "#####/..#../..#../..#../..#../..#../#####",
    "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/#.#.#/#.#.#/#..##/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../.###./....#/....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..",
    "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/...#./..#../.#.../#####",
    "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": "..##./.#.../#..../####./#...#/#...#/.###.",
    "7": "#####/....#/...#./..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/...#./.##..",
    "+": "...../..#../..#../#####/..#../..#../.....",
    "-": "...../...../...../#####/...../...../.....",
    "x": "...../...../#...#/.#.#./..#../.#.#./#...#",
    "/": "....#/....#/...#./..#../.#.../#..../#....",
    "%": "##..#/##.#./...#./..#../.#.../.#.##/#..##",
    ":": "...../..#../..#../...../..#../..#../.....",
    ".": "...../...../...../...../...../..#../..#..",
    "!": "..#../..#../..#../..#../..#../...../..#..",
    "?": ".###./#...#/....#/...#./..#../...../..#..",
}

DISPLAY_GLYPHS = {}
for _ch in DISPLAY_ORDER:
    _rows = _DISPLAY_ROWS["SP" if _ch == " " else _ch].split("/")
    if len(_rows) != 7 or any(len(r) != 5 or set(r) - set(".#") for r in _rows):
        raise ValueError("bad display glyph %r" % _ch)
    DISPLAY_GLYPHS[_ch] = tuple(tuple(1 if c == "#" else 0 for c in row) for row in _rows)

DISPLAY_CELL = 16
DISPLAY_ADVANCE = 16
DISPLAY_SCALE = 2


def glyph_rows(ch):
    return UI_GLYPHS.get(ch, UI_GLYPHS["?"])


def display_rows(ch):
    ch = ch.upper() if ch.isalpha() else ch
    return DISPLAY_GLYPHS.get(ch, DISPLAY_GLYPHS["?"])


def text_ink_width(text, scale=1):
    if not text:
        return 0
    return (len(text) - 1) * UI_ADVANCE * scale + 5 * scale


def display_ink_width(text):
    if not text:
        return 0
    return (len(text) - 1) * DISPLAY_ADVANCE + 10


# ---------------------------------------------------------------------------
# Font sheets, .kfont sources and metrics
# ---------------------------------------------------------------------------

def draw_font_ui_sheet():
    cv = Canvas(128, 48)
    for i, code in enumerate(range(32, 127)):
        ch = chr(code)
        cx = (i % 16) * 8
        cy = (i // 16) * 8
        cv.draw_glyph(ch, cx, cy, WHITE, 1)
    return cv


def draw_font_display_sheet():
    cv = Canvas(256, 48)
    for i, ch in enumerate(DISPLAY_ORDER):
        cx = (i % 16) * 16
        cy = (i // 16) * 16
        cv.draw_display_glyph(ch, cx, cy, WHITE)
    return cv


def font_metrics_document():
    return {
        "schema": "keel.font-metrics.v1",
        "name": "Loombright bitmap fonts",
        "license": "CC0-1.0",
        "fonts": {
            "ui": {
                "file": "loombright/fonts/font_ui_8x8.png",
                "kfont": "loombright/fonts/ui.kfont",
                "image_size": [128, 48], "cell": [8, 8],
                "columns": 16, "rows": 6, "first_codepoint": 32, "last_codepoint": 126,
                "advance": 8, "glyph_ink": [5, 7], "ink_offset_in_cell": [1, 0],
                "descender_row": 7, "transparent_index": 0, "ink_index": 1,
                "ink_hex": "#fffaf0",
                "metrics": "uppercase/digits rows 0-6; lowercase x-height rows 2-6; descenders row 7; 40 columns at 320 px."
            },
            "display": {
                "file": "loombright/fonts/font_display_16x16.png",
                "kfont": "loombright/fonts/display.kfont",
                "image_size": [256, 48], "cell": [16, 16],
                "columns": 16, "rows": 3, "scale": 2, "order": DISPLAY_ORDER,
                "advance": 16, "ink_size": [10, 14], "ink_offset_in_cell": [2, 0],
                "transparent_index": 0, "ink_index": 1, "ink_hex": "#fffaf0",
                "metrics": "Loombright display glyphs for headings, chamber names and large fields; uppercase, digits and signs only; missing characters fall back to ?."
            },
        },
    }


def _kfont_text(name, height, line_height, fallback, glyph_rows_map):
    """Render a kiln-font 1 document from {codepoint: (width, advance, rows)}."""
    lines = ["kiln-font 1", "[font]", "name = " + name,
             "height = %d" % height, "line_height = %d" % line_height,
             "fallback = %d" % fallback, "[glyphs]"]
    for cp in sorted(glyph_rows_map):
        width, advance, rows = glyph_rows_map[cp]
        if len(rows) != height or any(len(r) != width or set(r) - set(".#") for r in rows):
            raise ValueError("bad kfont glyph %d" % cp)
        lines.append("glyph %d %d %d" % (cp, width, advance))
        lines.extend(rows)
    return "\n".join(lines) + "\n"


def ui_kfont():
    glyphs = {}
    for cp in range(32, 127):
        ch = chr(cp)
        rows = tuple("".join("#" if b else "." for b in row) for row in UI_GLYPHS[ch])
        glyphs[cp] = (5, 8, rows)
    return _kfont_text("ui", 8, 8, 63, glyphs)


def display_kfont():
    glyphs = {32: (12, 16, tuple("." * 12 for _ in range(16)))}
    for ch in DISPLAY_ORDER:
        if ch == " ":
            continue
        rows7 = DISPLAY_GLYPHS[ch]
        scaled = []
        for row in rows7:
            line = "".join("##" if b else ".." for b in row)
            for _ in range(2):
                scaled.append("." + line + ".")  # 1 px left/right bearing in a 12 px mask
        scaled.extend(["." * 12, "." * 12])
        glyphs[ord(ch)] = (12, 16, tuple(scaled))
    return _kfont_text("display", 16, 16, 63, glyphs)


# ---------------------------------------------------------------------------
# Palette documentation artefacts
# ---------------------------------------------------------------------------

def palette_kpal():
    lines = ["kiln-palette 1"]
    for e in PALETTE:
        lines.append("%02X%02X%02X" % tuple(e["rgb"]))
    return "\n".join(lines) + "\n"


def palette_json_document():
    return {
        "schema": "keel.palette.v1",
        "name": PALETTE_NAME,
        "version": 1,
        "license": "CC0-1.0",
        "transparent_index": 0,
        "entries": PALETTE,
        "ramps": {
            name: {"start": RAMP_START[name], "end": RAMP_START[name] + 15}
            for name in RAMP_NAMES
        },
        "system": {name: i for i, (name, _rgb) in enumerate(SYSTEM_COLORS)},
    }


def palette_gpl():
    lines = ["GIMP Palette", "Name: " + PALETTE_NAME, "Columns: 16", "#",
             "# Original Keel/Loombright source palette, CC0-1.0."]
    for e in PALETTE:
        r, g, b = e["rgb"]
        lines.append("%3d %3d %3d\t%03d_%s" % (r, g, b, e["index"], e["name"]))
    return "\n".join(lines) + "\n"


def draw_palette_strip():
    cv = Canvas(256, 1)
    for i in range(256):
        cv.p[i] = i
    return cv


def draw_palette_sheet():
    cv = Canvas(640, 560, INK)
    cv.rect(0, 0, 639, 21, ramp("indigo", 3))
    cv.text(12, 7, "LOOMBRIGHT 256-COLOUR PALETTE", CREAM, 1, shadow=VOID, shadow_off=(1, 1))
    cv.text_right(628, 7, "15 RAMPS x 16 + 16 SYSTEM", STEEL, 1)
    cv.text(12, 32, "SYSTEM 00-15", CANDLE, 1)
    sx = 160
    for i in range(16):
        x = sx + i * 28
        cv.rect(x, 20, x + 25, 44, i)
        cv.frame(x, 20, x + 25, 44, ramp("spindle", 4))
    y = 58
    for rname, _stops in RAMPS:
        base = RAMP_START[rname]
        cv.text(12, y + 8, rname.upper(), CREAM, 1)
        cv.text(12, y + 18, "%03d-%03d" % (base, base + 15), STEEL, 1)
        for step in range(16):
            x = 160 + step * 28
            cv.rect(x, y, x + 25, y + 23, ramp(rname, step))
            cv.frame(x, y, x + 25, y + 23, ramp(rname, 0) if step > 1 else ramp("spindle", 4))
        y += 31
    cv.text(12, 536, "INDEX 0 = TRANSPARENT KEY IN SPRITES/FONTS/HUD", STEEL, 1)
    cv.text_right(628, 536, "CC0-1.0", CANDLE, 1)
    return cv


# ---------------------------------------------------------------------------
# Canvas (Loombright palette)
# ---------------------------------------------------------------------------

BAYER4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    def __init__(self, width, height, fill=0):
        self.w = width
        self.h = height
        self.p = bytearray([fill]) * (width * height)

    def copy(self):
        c = Canvas(self.w, self.h)
        c.p[:] = self.p
        return c

    def in_bounds(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.p[y * self.w + x]
        return 0

    def px(self, x, y, c):
        x = int(x)
        y = int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y * self.w + x] = c

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = sorted((int(x0), int(x1)))
        y0, y1 = sorted((int(y0), int(y1)))
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            row = y * self.w
            for x in range(max(0, x0), min(self.w - 1, x1) + 1):
                self.p[row + x] = c

    def frame(self, x0, y0, x1, y1, c):
        for x in range(int(x0), int(x1) + 1):
            self.px(x, y0, c)
            self.px(x, y1, c)
        for y in range(int(y0), int(y1) + 1):
            self.px(x0, y, c)
            self.px(x1, y, c)

    def hline(self, x0, x1, y, c):
        self.rect(x0, y, x1, y, c)

    def vline(self, x, y0, y1, c):
        self.rect(x, y0, x, y1, c)

    def line(self, x0, y0, x1, y1, c, width=1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx = abs(x1 - x0)
        sx = 1 if x0 < x1 else -1
        dy = -abs(y1 - y0)
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if width <= 1:
                self.px(x0, y0, c)
            else:
                r = width // 2
                self.rect(x0 - r, y0 - r, x0 + r, y0 + r, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse_fill(self, cx, cy, rx, ry, c):
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                nx = (x - cx) / rx
                ny = (y - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    self.px(x, y, c)

    def ellipse_outline(self, cx, cy, rx, ry, c, thickness=1):
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(cy - ry - 1), int(cy + ry) + 2):
            for x in range(int(cx - rx - 1), int(cx + rx) + 2):
                nx = (x - cx) / rx
                ny = (y - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    edge = False
                    for ox, oy in ((-thickness, 0), (thickness, 0), (0, -thickness), (0, thickness)):
                        mx = (x + ox - cx) / rx
                        my = (y + oy - cy) / ry
                        if mx * mx + my * my > 1.0:
                            edge = True
                            break
                    if edge:
                        self.px(x, y, c)

    def poly_fill(self, points, c):
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        y_min = max(0, int(math.floor(min(ys))))
        y_max = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(points)
        for y in range(y_min, y_max + 1):
            xs = []
            yc = y + 0.5
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    t = (yc - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                x_start = int(math.ceil(xs[i] - 0.5))
                x_end = int(math.floor(xs[i + 1] - 0.5))
                for x in range(max(0, x_start), min(self.w - 1, x_end) + 1):
                    self.p[y * self.w + x] = c

    def blit(self, src, dx, dy, transparent=0, scale_x=1, scale_y=1):
        for sy in range(src.h):
            for sx in range(src.w):
                c = src.p[sy * src.w + sx]
                if c == transparent:
                    continue
                for oy in range(scale_y):
                    for ox in range(scale_x):
                        self.px(dx + sx * scale_x + ox, dy + sy * scale_y + oy, c)

    def blit_clip(self, src, dx, dy, transparent=0):
        for sy in range(src.h):
            ty = dy + sy
            if ty < 0 or ty >= self.h:
                continue
            for sx in range(src.w):
                tx = dx + sx
                if 0 <= tx < self.w:
                    c = src.p[sy * src.w + sx]
                    if c != transparent:
                        self.p[ty * self.w + tx] = c

    def shaded_ellipse(self, cx, cy, rx, ry, ramp_name, smin=2, smax=14,
                       light=(-0.55, -0.75, 0.35), dither=True, bias=0):
        lx, ly, lz = light
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                nx = (x - cx) / rx
                ny = (y - cy) / ry
                r2 = nx * nx + ny * ny
                if r2 > 1.0:
                    continue
                nz = math.sqrt(max(0.0, 1.0 - r2))
                lum = nx * lx + ny * ly + nz * lz
                v = clamp(0.5 + 0.45 * lum + bias, 0.0, 1.0)
                s = smin + v * (smax - smin)
                if dither:
                    s += BAYER4[y & 3][x & 3] / 16.0 - 0.5
                self.px(x, y, ramp(ramp_name, clamp(int(round(s)), 0, 15)))

    def shaded_capsule(self, x0, y0, x1, y1, r0, r1, ramp_name, smin=2, smax=14,
                       light=(-0.55, -0.75, 0.45), dither=True, bias=0):
        lx, ly, lz = light
        dx = x1 - x0
        dy = y1 - y0
        seg2 = dx * dx + dy * dy
        pad = max(r0, r1) + 1
        for y in range(int(math.floor(min(y0, y1) - pad)), int(math.ceil(max(y0, y1) + pad)) + 1):
            for x in range(int(math.floor(min(x0, x1) - pad)), int(math.ceil(max(x0, x1) + pad)) + 1):
                if seg2 == 0:
                    t = 0.0
                else:
                    t = clamp(((x - x0) * dx + (y - y0) * dy) / seg2, 0.0, 1.0)
                px_ = x0 + dx * t
                py_ = y0 + dy * t
                r = r0 + (r1 - r0) * t
                ox = x - px_
                oy = y - py_
                d = math.hypot(ox, oy)
                if d > r or r <= 0:
                    continue
                nx = ox / r
                ny = oy / r
                nz = math.sqrt(max(0.0, 1.0 - min(1.0, nx * nx + ny * ny)))
                lum = nx * lx + ny * ly + nz * lz
                v = clamp(0.5 + 0.45 * lum + bias, 0.0, 1.0)
                s = smin + v * (smax - smin)
                if dither:
                    s += BAYER4[y & 3][x & 3] / 16.0 - 0.5
                self.px(x, y, ramp(ramp_name, clamp(int(round(s)), 0, 15)))

    def shaded_poly(self, points, ramp_name, smin=2, smax=14,
                    light=(-0.55, -0.75, 0.35), dither=True, bias=0.0):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        cx = (min(xs) + max(xs)) / 2.0
        cy = (min(ys) + max(ys)) / 2.0
        hw = max(1.0, (max(xs) - min(xs)) / 2.0)
        hh = max(1.0, (max(ys) - min(ys)) / 2.0)
        lx, ly, lz = light
        mask = Canvas(self.w, self.h)
        mask.poly_fill(points, 1)
        for y in range(max(0, int(min(ys))), min(self.h - 1, int(max(ys))) + 1):
            for x in range(max(0, int(min(xs))), min(self.w - 1, int(max(xs))) + 1):
                if not mask.get(x, y):
                    continue
                nx = clamp((x - cx) / hw, -1.0, 1.0)
                ny = clamp((y - cy) / hh, -1.0, 1.0)
                nz = math.sqrt(max(0.0, 1.0 - (nx * nx + ny * ny) * 0.85))
                lum = nx * lx + ny * ly + nz * lz
                v = clamp(0.5 + 0.45 * lum + bias, 0.0, 1.0)
                s = smin + v * (smax - smin)
                if dither:
                    s += BAYER4[y & 3][x & 3] / 16.0 - 0.5
                self.px(x, y, ramp(ramp_name, clamp(int(round(s)), 0, 15)))

    def bevel_rect(self, x0, y0, x1, y1, ramp_name, fill=4, hi=9, lo=1, hi_w=1, lo_w=1):
        self.rect(x0, y0, x1, y1, ramp(ramp_name, fill))
        for t in range(hi_w):
            self.hline(x0 + t, x1 - t, y0 + t, ramp(ramp_name, hi))
            self.vline(x0 + t, y0 + t, y1 - t, ramp(ramp_name, hi))
        for t in range(lo_w):
            self.hline(x0 + t, x1 - t, y1 - t, ramp(ramp_name, lo))
            self.vline(x1 - t, y0 + t, y1 - t, ramp(ramp_name, lo))

    def dither_rect(self, x0, y0, x1, y1, c1, c2, density=0.5):
        x0, x1 = sorted((int(x0), int(x1)))
        y0, y1 = sorted((int(y0), int(y1)))
        thr = density * 16.0
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            for x in range(max(0, x0), min(self.w - 1, x1) + 1):
                self.p[y * self.w + x] = c1 if BAYER4[y & 3][x & 3] < thr else c2

    def vgradient_dither(self, x0, y0, x1, y1, c_top, c_bottom):
        y0, y1 = sorted((int(y0), int(y1)))
        x0, x1 = sorted((int(x0), int(x1)))
        h = max(1, y1 - y0)
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            t = (y - y0) / h
            for x in range(max(0, x0), min(self.w - 1, x1) + 1):
                thr = t * 16.0
                self.p[y * self.w + x] = c_bottom if BAYER4[y & 3][x & 3] < thr else c_top

    def outline(self, ink=INK, diagonal=False):
        w, h = self.w, self.h
        src = bytes(self.p)
        offs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diagonal:
            offs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        for y in range(h):
            for x in range(w):
                if src[y * w + x] != 0:
                    continue
                for ox, oy in offs:
                    nx, ny = x + ox, y + oy
                    if 0 <= nx < w and 0 <= ny < h and src[ny * w + nx] != 0:
                        self.p[y * w + x] = ink
                        break

    def replace_color(self, old, new, x0=0, y0=0, x1=None, y1=None):
        x1 = self.w - 1 if x1 is None else x1
        y1 = self.h - 1 if y1 is None else y1
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            for x in range(max(0, x0), min(self.w - 1, x1) + 1):
                if self.p[y * self.w + x] == old:
                    self.p[y * self.w + x] = new

    # ---- text ----

    def draw_glyph(self, ch, x, y, color, scale=1):
        rows = glyph_rows(ch)
        for gy in range(8):
            for gx in range(5):
                if rows[gy][gx]:
                    for oy in range(scale):
                        for ox in range(scale):
                            self.px(x + (1 + gx) * scale + ox, y + gy * scale + oy, color)

    def text(self, x, y, s, color, scale=1, shadow=None, shadow_off=None):
        if shadow_off is None:
            shadow_off = (scale, scale)
        if shadow is not None:
            cx = x + shadow_off[0]
            for ch in s:
                self.draw_glyph(ch, cx, y + shadow_off[1], shadow, scale)
                cx += UI_ADVANCE * scale
        cx = x
        for ch in s:
            self.draw_glyph(ch, cx, y, color, scale)
            cx += UI_ADVANCE * scale
        return cx

    def text_centered(self, cx, y, s, color, scale=1, shadow=None, shadow_off=None):
        w = text_ink_width(s, scale)
        x = int(round(cx - w / 2.0 - scale))
        if shadow is not None and shadow_off is None:
            shadow_off = (scale, scale)
        self.text(x, y, s, color, scale, shadow, shadow_off)
        return x

    def text_right(self, right_ink, y, s, color, scale=1, shadow=None):
        w = text_ink_width(s, scale)
        x = right_ink - w - scale
        self.text(x, y, s, color, scale, shadow)
        return x

    def draw_display_glyph(self, ch, x, y, color):
        rows = display_rows(ch)
        for gy in range(7):
            for gx in range(5):
                if rows[gy][gx]:
                    for oy in range(DISPLAY_SCALE):
                        for ox in range(DISPLAY_SCALE):
                            self.px(x + 2 + gx * DISPLAY_SCALE + ox, y + gy * DISPLAY_SCALE + oy, color)

    def display_text(self, x, y, s, color, shadow=None):
        cx = x
        if shadow is not None:
            sx = x + 1
            for ch in s:
                self.draw_display_glyph(ch, sx, y + 1, shadow)
                sx += DISPLAY_ADVANCE
        for ch in s:
            self.draw_display_glyph(ch, cx, y, color)
            cx += DISPLAY_ADVANCE
        return cx

    def display_text_centered(self, cx, y, s, color, shadow=None):
        w = display_ink_width(s)
        x = int(round(cx - w / 2.0 - 2))
        self.display_text(x, y, s, color, shadow)
        return x


def hash2(x, y, seed=0):
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n & 0xFF
