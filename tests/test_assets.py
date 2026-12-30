#!/usr/bin/env python3
"""Unit tests for tools/assets.py (Python 3.12 stdlib only)."""

from __future__ import annotations

import io
import struct
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import assets  # noqa: E402


def png_chunk(ctype: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + ctype
        + data
        + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
    )


def encode_rows(pixels: bytes, width: int, height: int, filter_type: int = 0) -> bytes:
    raw = bytearray()
    for y in range(height):
        row = bytearray(pixels[y * width:(y + 1) * width])
        if filter_type == 0:
            raw.append(0)
            raw.extend(row)
        elif filter_type == 1:
            raw.append(1)
            for x in range(width):
                left = row[x - 1] if x > 0 else 0
                raw.append((row[x] - left) & 0xFF)
        else:
            raise AssertionError("unsupported filter in helper")
    return bytes(raw)


def make_png(
    width: int,
    height: int,
    pixels: bytes,
    *,
    color_type: int = 3,
    bit_depth: int = 8,
    interlace: int = 0,
    plte: bytes | None = None,
    trns: bytes | None = None,
    filter_type: int = 0,
    bad_crc: bool = False,
) -> bytes:
    if plte is None:
        plte = bytes([i & 0xFF for i in range(768)])
    ihdr = struct.pack(">IIBBBBB", width, height, bit_depth, color_type, 0, 0, interlace)
    raw = encode_rows(pixels, width, height, filter_type)
    out = bytearray(assets.PNG_SIGNATURE)
    out += png_chunk(b"IHDR", ihdr)
    if color_type == 3:
        out += png_chunk(b"PLTE", plte)
    if trns is not None:
        out += png_chunk(b"tRNS", trns)
    out += png_chunk(b"IDAT", zlib.compress(raw))
    out += png_chunk(b"IEND", b"")
    if bad_crc:
        out[-1] ^= 0xFF
    return bytes(out)


def canonical_wav(sample_rate: int = 8000, bits: int = 16, channels: int = 1, data: bytes = b"\x00\x00" * 10) -> bytes:
    block = bits // 8 if channels == 1 else channels * (bits // 8)
    return struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(data), b"WAVE", b"fmt ", 16, 1, channels,
        sample_rate, sample_rate * block, block, bits, b"data", len(data),
    ) + data


class PngTests(unittest.TestCase):
    def test_parse_indexed_png_and_unfilter(self):
        w, h = 8, 8
        pixels = bytes((x + y * w) & 0xFF for y in range(h) for x in range(w))
        for ft in (0, 1):
            img = assets.parse_png(make_png(w, h, pixels, filter_type=ft))
            self.assertEqual((img.width, img.height), (w, h))
            self.assertEqual(img.pixels, pixels)
            self.assertEqual(len(img.palette), 256)
            self.assertIsNone(img.transparent)

    def test_sprite_png_to_ktex_uses_trns_index(self):
        w, h = 8, 8
        pixels = bytes([0] * 16 + [1] * 48)
        img = assets.parse_png(make_png(w, h, pixels, trns=bytes([0])))
        self.assertEqual(img.transparent, 0)
        text = assets.png_to_ktex(img, "item_box", "sprite")
        self.assertIn("kiln-texture 1\n", text)
        self.assertIn("name = item_box\n", text)
        self.assertIn("kind = sprite\n", text)
        self.assertIn("size = 8 8\n", text)
        self.assertIn("frames = 1\n", text)
        self.assertIn("transparent = 0\n", text)
        lines = text.splitlines()
        frame_idx = lines.index("[frame]")
        self.assertEqual(lines[frame_idx + 1], "00 00 00 00 00 00 00 00")
        self.assertEqual(lines[frame_idx + 2], "00 00 00 00 00 00 00 00")
        self.assertEqual(lines[frame_idx + 3], "01 01 01 01 01 01 01 01")
        self.assertTrue(text.endswith("\n"))

    def test_texture_png_requires_64x64_opaque(self):
        w, h = 64, 64
        pixels = bytes((i % 17) for i in range(w * h))
        img = assets.parse_png(make_png(w, h, pixels))
        text = assets.png_to_ktex(img, "brick", "texture")
        self.assertIn("size = 64 64\n", text)
        self.assertIn("transparent = -1\n", text)
        small = assets.parse_png(make_png(8, 8, bytes(64)))
        with self.assertRaises(assets.AssetError):
            assets.png_to_ktex(small, "brick", "texture")
        with self.assertRaises(assets.AssetError):
            assets.png_to_ktex(img, "brick", "sprite")  # no tRNS/--transparent

    def test_invalid_png_inputs(self):
        w, h = 8, 8
        pixels = bytes(64)
        with self.assertRaises(assets.AssetError):
            assets.parse_png(b"not a png")
        with self.assertRaises(assets.AssetError):
            assets.parse_png(make_png(w, h, pixels, bad_crc=True))
        with self.assertRaises(assets.AssetError):
            assets.parse_png(make_png(w, h, pixels, color_type=2))  # RGB
        with self.assertRaises(assets.AssetError):
            assets.parse_png(make_png(w, h, pixels, interlace=1))
        bad_plte = make_png(w, h, pixels, plte=bytes(3 * 4))
        with self.assertRaises(assets.AssetError):
            assets.parse_png(bad_plte)

    def test_cli_png_to_ktex(self):
        w, h = 8, 8
        pixels = bytes(64)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "in.png"
            out = Path(td) / "out.ktex"
            src.write_bytes(make_png(w, h, pixels, trns=bytes([0])))
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = assets.main(["png-to-ktex", str(src), "--name", "spr", "--kind", "sprite", "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertIn("PNG OK: 8x8", buf.getvalue())
            self.assertIn("kiln-texture 1", out.read_text())


class WavTests(unittest.TestCase):
    def test_canonical_valid_and_rejects_stereo_and_bad_align(self):
        ok = canonical_wav()
        info = assets.validate_canonical_wav(ok)
        self.assertEqual(info["bits"], 16)
        self.assertEqual(info["channels"], 1)
        stereo = canonical_wav(channels=2, data=b"\x01\x00\x02\x00" * 4)
        with self.assertRaises(assets.AssetError):
            assets.validate_canonical_wav(stereo)
        # data size not a multiple of block align (16-bit -> align 2)
        bad = bytearray(canonical_wav(data=b"\x00\x01\x02"))
        struct.pack_into("<I", bad, 40, 3)
        with self.assertRaises(assets.AssetError):
            assets.validate_canonical_wav(bytes(bad))

    def test_normalize_source_stereo_and_extra_chunk(self):
        rate = 8000
        frames = 20
        pcm = bytearray()
        for i in range(frames):
            left = 1000 + i
            right = 2000 + i
            pcm += struct.pack("<hh", left, right)
        fmt = struct.pack("<HHIIHH", 1, 2, rate, rate * 4, 4, 16)
        body = (
            b"WAVE"
            + b"LIST" + struct.pack("<I", 4) + b"INFO"
            + b"fmt " + struct.pack("<I", len(fmt)) + fmt
            + b"data" + struct.pack("<I", len(pcm)) + bytes(pcm)
        )
        source = b"RIFF" + struct.pack("<I", len(body)) + body
        out = assets.normalize_wav(source)
        info = assets.validate_canonical_wav(out)
        self.assertEqual(info["sample_rate"], rate)
        self.assertEqual(info["bits"], 16)
        self.assertEqual(info["data_bytes"], frames * 2)
        for i in range(frames):
            val = struct.unpack_from("<h", out, 44 + i * 2)[0]
            self.assertEqual(val, (1000 + i + 2000 + i) // 2)

    def test_normalize_8bit_stereo(self):
        rate = 11025
        pcm = bytes([100, 200] * 8)
        fmt = struct.pack("<HHIIHH", 1, 2, rate, rate * 2, 2, 8)
        body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(pcm)) + pcm
        source = b"RIFF" + struct.pack("<I", len(body)) + body
        out = assets.normalize_wav(source)
        info = assets.validate_canonical_wav(out)
        self.assertEqual(info["bits"], 8)
        self.assertEqual(out[44:], bytes([150] * 8))

    def test_invalid_wav_source(self):
        with self.assertRaises(assets.AssetError):
            assets.parse_wav_source(b"RIFF")
        bad = bytearray(canonical_wav())
        struct.pack_into("<H", bad, 22, 2)  # stereo fmt on mono data
        with self.assertRaises(assets.AssetError):
            assets.parse_wav_source(bytes(bad))

    def test_cli_wav_normalize(self):
        rate = 8000
        pcm = b"\x00\x00" * 8
        fmt = struct.pack("<HHIIHH", 1, 1, rate, rate * 2, 2, 16)
        body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"LIST" + struct.pack("<I", 0) + b"data" + struct.pack("<I", len(pcm)) + pcm
        source = b"RIFF" + struct.pack("<I", len(body)) + body
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "in.wav"
            out = Path(td) / "out.wav"
            src.write_bytes(source)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = assets.main(["wav-normalize", str(src), "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertIn("WAV OK:", buf.getvalue())
            assets.validate_canonical_wav(out.read_bytes())


if __name__ == "__main__":
    unittest.main()
