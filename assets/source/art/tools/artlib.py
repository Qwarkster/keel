"""Redoubt source-art library: 256-colour palette, indexed PNG writer, original
bitmap font and pixel-art drawing helpers.

Pure Python standard library. Deterministic: no wall-clock, no OS randomness.
This is a source-art generator library, not engine or runtime code.
"""

from __future__ import annotations

import math
import struct
import zlib

# ---------------------------------------------------------------------------
# Palette: 256 entries. Index 0 is the transparent/void key for sprites/HUD;
# opaque textures/mockups may also use index 0 as pure black.
# ---------------------------------------------------------------------------

SYSTEM_COLORS = [
    ("void", (0, 0, 0)),
    ("white", (250, 246, 236)),
    ("ink", (8, 10, 14)),
    ("black", (3, 4, 6)),
    ("text_cream", (242, 232, 204)),
    ("ui_amber", (255, 196, 64)),
    ("ui_amber_dim", (168, 112, 32)),
    ("ui_red", (232, 72, 56)),
    ("ui_red_dark", (136, 32, 32)),
    ("ui_green", (88, 204, 136)),
    ("ui_cyan", (104, 200, 224)),
    ("ui_blue", (72, 116, 176)),
    ("ui_violet", (148, 112, 176)),
    ("ui_steel", (128, 144, 160)),
    ("ui_shadow", (24, 32, 44)),
    ("ui_gold", (232, 184, 88)),
]

# Each ramp is 16 steps (0 = darkest shadow, 15 = brightest highlight) built
# from five hand-picked stops at steps 0, 4, 8, 12 and 15.
RAMPS = [
    ("slate", [(7, 11, 16), (27, 39, 51), (61, 81, 99), (130, 151, 168), (207, 219, 228)]),
    ("stone", [(18, 16, 14), (51, 45, 38), (109, 99, 85), (179, 168, 146), (236, 228, 210)]),
    ("rust", [(24, 12, 8), (68, 32, 20), (126, 61, 34), (192, 122, 69), (242, 198, 146)]),
    ("amber", [(28, 17, 4), (89, 53, 12), (166, 106, 24), (226, 164, 58), (255, 231, 168)]),
    ("crimson", [(26, 6, 8), (84, 21, 24), (156, 44, 38), (220, 90, 68), (255, 194, 176)]),
    ("verdigris", [(6, 21, 18), (21, 61, 51), (44, 118, 99), (103, 182, 150), (191, 240, 212)]),
    ("steel", [(11, 16, 22), (39, 52, 64), (82, 102, 122), (147, 169, 189), (219, 231, 242)]),
    ("moss", [(12, 16, 8), (37, 46, 22), (76, 95, 40), (134, 160, 74), (207, 224, 160)]),
    ("bone", [(24, 20, 14), (69, 59, 44), (138, 123, 96), (201, 185, 149), (255, 245, 223)]),
    ("deep", [(3, 7, 13), (12, 28, 44), (24, 58, 82), (60, 111, 142), (134, 180, 208)]),
    ("violet", [(13, 9, 22), (41, 28, 62), (85, 64, 110), (144, 117, 168), (214, 194, 234)]),
    ("char", [(7, 7, 7), (38, 38, 36), (85, 84, 79), (141, 139, 131), (192, 189, 178)]),
    ("leather", [(26, 13, 9), (74, 39, 23), (130, 80, 46), (185, 134, 86), (243, 211, 168)]),
    ("signal", [(4, 20, 14), (13, 74, 47), (30, 138, 85), (94, 207, 140), (220, 255, 232)]),
    ("ice", [(11, 20, 28), (42, 66, 84), (90, 127, 151), (165, 202, 220), (244, 251, 255)]),
]

STOP_POSITIONS = [0, 4, 8, 12, 15]


def _build_palette():
    entries = []
    for i, name in enumerate(SYSTEM_COLORS):
        entries.append({"index": i, "name": name, "hex": "#%02x%02x%02x" % SYSTEM_COLORS[i][1],
                        "rgb": list(SYSTEM_COLORS[i][1]), "group": "system", "step": None})
    ramp_ranges = {}
    for r, (rname, stops) in enumerate(RAMPS):
        base = 16 + r * 16
        ramp_ranges[rname] = (base, base + 15)
        for step in range(16):
            # find surrounding stops
            lo = 0
            while lo < len(STOP_POSITIONS) - 2 and step > STOP_POSITIONS[lo + 1]:
                lo += 1
            p0, p1 = STOP_POSITIONS[lo], STOP_POSITIONS[lo + 1]
            t = 0.0 if p1 == p0 else (step - p0) / (p1 - p0)
            c0, c1 = stops[lo], stops[lo + 1]
            rgb = tuple(int(round(c0[k] + (c1[k] - c0[k]) * t)) for k in range(3))
            entries.append({"index": base + step, "name": "%s.%02d" % (rname, step),
                            "hex": "#%02x%02x%02x" % rgb, "rgb": list(rgb), "group": rname,
                            "step": step})
    return entries, ramp_ranges


PALETTE, RAMP_RANGES = _build_palette()
PALETTE_RGB = [tuple(e["rgb"]) for e in PALETTE]
RAMP_START = {name: rng[0] for name, rng in RAMP_RANGES.items()}


def ramp(name, step):
    """Palette index for a ramp at a step (0..15)."""
    return 16 + [r[0] for r in RAMPS].index(name) * 16 + max(0, min(15, int(step)))


RAMP_NAMES = [r[0] for r in RAMPS]

# Key colours map onto the shared palette: the five keys reuse existing ramps
# (cobalt = deep blue ramp, ivory = bone ivory ramp) so no palette change is
# needed for the Phase 2 expansion.
KEY_RAMP = {
    "amber": "amber",
    "verdigris": "verdigris",
    "crimson": "crimson",
    "cobalt": "deep",
    "ivory": "bone",
}


def key_ramp(kind):
    return KEY_RAMP[kind]

# index -> (ramp_name, step) for darkening/lightening helpers
INDEX_RAMP = {0: ("void", 0)}
for _i in range(16, 256):
    INDEX_RAMP[_i] = (PALETTE[_i]["group"], PALETTE[_i]["step"])

# System-colour aliases
VOID, WHITE, INK, BLACK = 0, 1, 2, 3
CREAM, AMBER, AMBER_DIM, RED, RED_DARK = 4, 5, 6, 7, 8
GREEN, CYAN, BLUE, VIOLET, STEEL, SHADOW, GOLD = 9, 10, 11, 12, 13, 14, 15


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
# Original bitmap font: 5x8 ink in an 8x8 cell (fixed 8 px advance, 40 cols at
# 320 px). Uppercase/digits occupy rows 0-6; lowercase x-height rows 2-6 with
# descenders on row 7. Glyph ink is 5 px wide at cell columns 1..5 (1 px left
# bearing, 2 px right bearing).
# ---------------------------------------------------------------------------

_GLYPH_ROWS = {
    "SP": "...../...../...../...../...../...../...../.....",
    "!": "..#../..#../..#../..#../..#../...../..#../.....",
    '"': ".#.#./.#.#./...../...../...../...../...../.....",
    "#": ".#.#./.#.#./#####/.#.#./#####/.#.#./.#.#./.....",
    "$": "..#../.####/#.#../.###./..#.#/####./..#../.....",
    "%": ".##../##..#/...#./..#../.#.../#..##/..##./.....",
    "&": ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#/.....",
    "'": "..#../..#../...../...../...../...../...../.....",
    "(": "...#./..#../.#.../.#.../.#.../..#../...#./.....",
    ")": ".#.../..#../...#./...#./...#./..#../.#.../.....",
    "*": "...../..#../#.#.#/.###./#.#.#/..#../...../.....",
    "+": "...../..#../..#../#####/..#../..#../...../.....",
    ",": "...../...../...../...../...../..#../..#../.#...",
    "-": "...../...../...../#####/...../...../...../.....",
    ".": "...../...../...../...../...../.##../.##../.....",
    "SLASH": "....#/...#./...#./..#../.#.../.#.../#..../.....",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###./.....",
    "1": "..#../.##../..#../..#../..#../..#../.###./.....",
    "2": ".###./#...#/....#/...#./..#../.#.../#####/.....",
    "3": "####./....#/....#/.###./....#/....#/####./.....",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#./.....",
    "5": "#####/#..../####./....#/....#/#...#/.###./.....",
    "6": ".###./#..../#..../####./#...#/#...#/.###./.....",
    "7": "#####/....#/...#./..#../..#../..#../..#../.....",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###./.....",
    "9": ".###./#...#/#...#/.####/....#/....#/.###./.....",
    ":": "...../.##../.##../...../.##../.##../...../.....",
    ";": "...../.##../.##../...../.##../.##../..#../.#...",
    "<": "...#./..#../.#.../#..../.#.../..#../...#./.....",
    "=": "...../...../#####/...../#####/...../...../.....",
    ">": ".#.../..#../...#./....#/...#./..#../.#.../.....",
    "?": ".###./#...#/....#/...#./..#../...../..#../.....",
    "@": ".###./#...#/#.###/#.#.#/#.###/#..../.###./.....",
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#/.....",
    "B": "####./#...#/#...#/####./#...#/#...#/####./.....",
    "C": ".###./#...#/#..../#..../#..../#...#/.###./.....",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####./.....",
    "E": "#####/#..../#..../####./#..../#..../#####/.....",
    "F": "#####/#..../#..../####./#..../#..../#..../.....",
    "G": ".###./#...#/#..../#.###/#...#/#...#/.###./.....",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#/.....",
    "I": "#####/..#../..#../..#../..#../..#../#####/.....",
    "J": "..###/...#./...#./...#./...#./#..#./.##../.....",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#/.....",
    "L": "#..../#..../#..../#..../#..../#..../#####/.....",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#/.....",
    "N": "#...#/#...#/##..#/#.#.#/#..##/#...#/#...#/.....",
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

_CHAR_TO_TOKEN = {" ": "SP", "/": "SLASH", "\\": "BSLASH", "|": "BAR"}


def _parse_glyphs():
    out = {}
    for ch in range(32, 127):
        c = chr(ch)
        token = _CHAR_TO_TOKEN.get(c, c)
        rows = _GLYPH_ROWS[token].split("/")
        if len(rows) != 8 or any(len(r) != 5 or set(r) - set(".#") for r in rows):
            raise ValueError("bad glyph %r" % token)
        bits = tuple(tuple(1 if ch2 == "#" else 0 for ch2 in row) for row in rows)
        out[c] = bits
    if len(out) != 95:
        raise ValueError("expected 95 glyphs")
    return out


GLYPHS = _parse_glyphs()
FONT_CELL = 8
FONT_ADVANCE = 8

HUD_GLYPH_ORDER = "0123456789+-x/%:"


def glyph_rows(ch):
    return GLYPHS.get(ch, GLYPHS["?"])


def text_ink_width(text, scale=1):
    if not text:
        return 0
    return (len(text) - 1) * FONT_ADVANCE * scale + 5 * scale


# ---------------------------------------------------------------------------
# Canvas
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
                d = nx * nx + ny * ny
                if d <= 1.0:
                    # check if any neighbour is outside -> boundary
                    edge = False
                    r = thickness
                    for ox, oy in ((-r, 0), (r, 0), (0, -r), (0, r)):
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

    # ---- shading helpers ----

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
                # add along-axis component near rounded caps for a rounded look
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

    def bevel_rect(self, x0, y0, x1, y1, ramp_name, fill=4, hi=9, lo=1,
                   hi_w=1, lo_w=1):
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
                cx += FONT_ADVANCE * scale
        cx = x
        for ch in s:
            self.draw_glyph(ch, cx, y, color, scale)
            cx += FONT_ADVANCE * scale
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

    def draw_hud_glyph(self, ch, x, y, color, scale=2):
        self.draw_glyph(ch, x, y, color, scale)


def hash2(x, y, seed=0):
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n & 0xFF


def draw_font_ui_sheet():
    cv = Canvas(128, 48)
    for i, code in enumerate(range(32, 128)):
        ch = chr(code) if code < 127 else " "
        cx = (i % 16) * 8
        cy = (i // 16) * 8
        if code < 127:
            cv.draw_glyph(ch, cx, cy, WHITE, 1)
    return cv


def draw_font_hud_sheet():
    cv = Canvas(256, 16)
    for i, ch in enumerate(HUD_GLYPH_ORDER):
        cv.draw_glyph(ch, i * 16, 0, WHITE, 2)
    return cv


def draw_palette_strip():
    cv = Canvas(256, 1)
    for i in range(256):
        cv.p[i] = i
    return cv


def draw_palette_sheet():
    # 640 x 560 swatch sheet with ramp names and system colours.
    cv = Canvas(640, 560, INK)
    cv.rect(0, 0, 639, 21, ramp("deep", 2))
    cv.text(12, 7, "REDOUBT 256-COLOUR PALETTE", CREAM, 1, shadow=VOID, shadow_off=(1, 1))
    cv.text_right(628, 7, "16 RAMPS x 16 + 16 SYSTEM", STEEL, 1)
    # System colours row
    cv.text(12, 32, "SYSTEM 00-15", AMBER, 1)
    sx = 160
    for i in range(16):
        x = sx + i * 28
        cv.rect(x, 28, x + 25, 49, i)
        cv.frame(x, 28, x + 25, 49, ramp("slate", 4))
    y = 64
    for rname, _stops in RAMPS:
        base = RAMP_START[rname]
        cv.text(12, y + 8, "%s" % rname.upper(), CREAM, 1)
        cv.text(12, y + 18, "%03d-%03d" % (base, base + 15), STEEL, 1)
        for step in range(16):
            x = 160 + step * 28
            cv.rect(x, y, x + 25, y + 23, ramp(rname, step))
            cv.frame(x, y, x + 25, y + 23, ramp(rname, 0) if step > 1 else ramp("slate", 4))
        y += 31
    # footer
    cv.text(12, 542, "INDEX 0 = TRANSPARENT KEY IN SPRITES/HUD", STEEL, 1)
    cv.text_right(628, 542, "CC0-1.0", AMBER, 1)
    return cv


def palette_json_document():
    return {
        "schema": "keel.palette.v1",
        "name": "Redoubt 256",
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
    lines = ["GIMP Palette", "Name: Redoubt 256", "Columns: 16", "#",
             "# Original Keel/Redoubt source palette, CC0-1.0."]
    for e in PALETTE:
        r, g, b = e["rgb"]
        lines.append("%3d %3d %3d\t%03d_%s" % (r, g, b, e["index"], e["name"]))
    return "\n".join(lines) + "\n"
