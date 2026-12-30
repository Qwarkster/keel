#!/usr/bin/env python3
"""Keel source asset import/validation tool (Python 3.12 stdlib only).

Converts and validates original indexed PNG and PCM WAV source assets against
the phase-1 rules in docs/FORMATS.md sections 5 and 6:

  * png-to-ktex   indexed 8-bit PNG (colour type 3, 256-entry PLTE, no
                  interlacing) -> `.ktex` text format
  * wav-normalize PCM mono/stereo 8/16-bit WAV -> canonical 44-byte mono WAV
  * validate-png / validate-wav / validate  source checks

Exit status is 0 on success and 1 on any validation or I/O error.
"""

from __future__ import annotations

import argparse
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
ALLOWED_RATES = (8000, 11025, 22050, 44100, 48000)
MAX_WAV_DATA = 4_000_000
MAX_WAV_SECONDS = 60.0


class AssetError(Exception):
    """Validation or import error with a single-line ASCII message."""


@dataclass(frozen=True)
class PngImage:
    width: int
    height: int
    palette: list[tuple[int, int, int]]
    pixels: bytes
    transparent: int | None


@dataclass(frozen=True)
class WavData:
    sample_rate: int
    bits: int
    channels: int
    data: bytes


def _u32(data: bytes, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


def _be32(data: bytes, off: int) -> int:
    return struct.unpack_from(">I", data, off)[0]


def _u16(data: bytes, off: int) -> int:
    return struct.unpack_from("<H", data, off)[0]


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter(raw: bytes, width: int, height: int) -> bytes:
    stride = width
    expected = height * (stride + 1)
    if len(raw) != expected:
        raise AssetError(f"IDAT decompressed to {len(raw)} bytes, expected {expected}")
    out = bytearray(height * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(height):
        ft = raw[pos]
        pos += 1
        row = bytearray(raw[pos:pos + stride])
        pos += stride
        if ft == 0:
            pass
        elif ft == 1:
            for x in range(1, stride):
                row[x] = (row[x] + row[x - 1]) & 0xFF
        elif ft == 2:
            for x in range(stride):
                row[x] = (row[x] + prev[x]) & 0xFF
        elif ft == 3:
            for x in range(stride):
                left = row[x - 1] if x > 0 else 0
                row[x] = (row[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif ft == 4:
            for x in range(stride):
                left = row[x - 1] if x > 0 else 0
                up = prev[x]
                up_left = prev[x - 1] if x > 0 else 0
                row[x] = (row[x] + _paeth(left, up, up_left)) & 0xFF
        else:
            raise AssetError(f"invalid PNG filter type {ft} on row {y}")
        out[y * stride:(y + 1) * stride] = row
        prev = row
    return bytes(out)


def parse_png(data: bytes) -> PngImage:
    if not data.startswith(PNG_SIGNATURE):
        raise AssetError("missing PNG signature")
    pos = len(PNG_SIGNATURE)
    ihdr: bytes | None = None
    plte: bytes | None = None
    trns: bytes | None = None
    idat = bytearray()
    seen_iend = False
    first = True
    while pos < len(data):
        if pos + 8 > len(data):
            raise AssetError("truncated PNG chunk header")
        length = _be32(data, pos)
        ctype = data[pos + 4:pos + 8]
        pos += 8
        if pos + length + 4 > len(data):
            raise AssetError("truncated PNG chunk data")
        chunk = data[pos:pos + length]
        pos += length
        stored_crc = _be32(data, pos)
        pos += 4
        actual_crc = zlib.crc32(ctype + chunk) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise AssetError(f"CRC mismatch in PNG chunk {ctype.decode('ascii', 'replace')}")
        if first and ctype != b"IHDR":
            raise AssetError("IHDR must be the first PNG chunk")
        first = False
        if ctype == b"IHDR":
            if ihdr is not None:
                raise AssetError("duplicate IHDR chunk")
            if length != 13:
                raise AssetError("IHDR chunk must be 13 bytes")
            ihdr = chunk
        elif ctype == b"PLTE":
            if plte is not None:
                raise AssetError("duplicate PLTE chunk")
            if length == 0 or length % 3 != 0 or length > 768:
                raise AssetError("PLTE must contain 1..256 RGB entries")
            plte = chunk
        elif ctype == b"tRNS":
            if trns is not None:
                raise AssetError("duplicate tRNS chunk")
            trns = chunk
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            if length != 0:
                raise AssetError("IEND chunk must be empty")
            seen_iend = True
            break
        else:
            # Unknown critical chunks are rejected; ancillary chunks are skipped.
            if (ctype[0] & 0x20) == 0:
                raise AssetError(f"unknown critical PNG chunk {ctype!r}")
    if not seen_iend:
        raise AssetError("missing IEND chunk")
    if pos != len(data):
        raise AssetError("trailing bytes after IEND")
    if ihdr is None:
        raise AssetError("missing IHDR chunk")
    width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(">IIBBBBB", ihdr)
    if color_type != 3:
        raise AssetError(f"PNG must be indexed (colour type 3), found {color_type}")
    if bit_depth != 8:
        raise AssetError(f"PNG bit depth must be 8, found {bit_depth}")
    if comp != 0 or filt != 0:
        raise AssetError("unsupported PNG compression/filter method")
    if interlace != 0:
        raise AssetError("interlaced PNG sources are not supported")
    if width < 1 or height < 1 or width > 1024 or height > 1024:
        raise AssetError(f"PNG dimensions {width}x{height} out of range")
    if plte is None:
        raise AssetError("indexed PNG requires a PLTE chunk")
    if len(plte) != 768:
        raise AssetError("PLTE must contain exactly 256 entries (768 bytes)")
    palette = [(plte[i * 3], plte[i * 3 + 1], plte[i * 3 + 2]) for i in range(256)]
    transparent = None
    if trns is not None:
        if len(trns) > 256:
            raise AssetError("tRNS chunk is too long for an indexed PNG")
        for idx, alpha in enumerate(trns):
            if alpha == 0:
                transparent = idx
                break
    if not idat:
        raise AssetError("PNG has no IDAT data")
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error as exc:
        raise AssetError(f"invalid IDAT zlib stream: {exc}") from exc
    pixels = _unfilter(raw, width, height)
    return PngImage(width, height, palette, pixels, transparent)


def png_to_ktex(image: PngImage, name: str, kind: str, transparent: int | None = None) -> str:
    if not _is_ident(name):
        raise AssetError(f"invalid texture name `{name}`")
    if kind not in ("texture", "sprite"):
        raise AssetError("kind must be `texture` or `sprite`")
    if image.width % 8 != 0 or image.height % 8 != 0 or not (8 <= image.width <= 128 and 8 <= image.height <= 128):
        raise AssetError(f"size {image.width}x{image.height} must be multiples of 8 in 8..=128")
    if kind == "texture":
        if image.width != 64 or image.height != 64:
            raise AssetError("texture kind requires size 64 64")
        if transparent is not None and transparent != -1:
            raise AssetError("texture kind requires transparent = -1 (opaque)")
        trans = -1
    else:
        if transparent is None:
            transparent = image.transparent
        if transparent is None:
            raise AssetError("sprite PNG needs a tRNS transparent index or --transparent N")
        if not (0 <= transparent <= 255):
            raise AssetError("transparent must be in 0..=255")
        trans = transparent
    lines = [
        "kiln-texture 1",
        "[texture]",
        f"name = {name}",
        f"kind = {kind}",
        f"size = {image.width} {image.height}",
        "frames = 1",
        f"transparent = {trans}",
        "[frame]",
    ]
    for y in range(image.height):
        row = image.pixels[y * image.width:(y + 1) * image.width]
        lines.append(" ".join(f"{b:02X}" for b in row))
    return "\n".join(lines) + "\n"


def _is_ident(name: str) -> bool:
    if not name or len(name) > 32:
        return False
    if not ("a" <= name[0] <= "z"):
        return False
    return all(("a" <= c <= "z") or ("0" <= c <= "9") or c == "_" for c in name[1:])


def parse_wav_source(data: bytes) -> WavData:
    """Parse a PCM WAV source, tolerating extra chunks and mono/stereo."""
    if len(data) < 12:
        raise AssetError("WAV file is shorter than 12 bytes")
    if data[0:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise AssetError("missing RIFF/WAVE header")
    riff_size = _u32(data, 4)
    if riff_size + 8 > len(data):
        raise AssetError("RIFF chunk size exceeds file size")
    pos = 12
    fmt: tuple[int, int, int, int, int, int] | None = None
    pcm: bytes | None = None
    end = 8 + riff_size
    while pos + 8 <= end:
        cid = data[pos:pos + 4]
        csize = _u32(data, pos + 4)
        pos += 8
        if pos + csize > len(data):
            raise AssetError("truncated WAV chunk")
        chunk = data[pos:pos + csize]
        pos += csize + (csize & 1)
        if cid == b"fmt ":
            if len(chunk) < 16:
                raise AssetError("fmt chunk is shorter than 16 bytes")
            fmt = struct.unpack_from("<HHIIHH", chunk, 0)
        elif cid == b"data":
            if pcm is not None:
                raise AssetError("duplicate data chunk")
            pcm = chunk
        # Other chunks (LIST, fact, JUNK, ...) are ignored for source import.
    if fmt is None:
        raise AssetError("missing fmt chunk")
    if pcm is None:
        raise AssetError("missing data chunk")
    audio_format, channels, sample_rate, byte_rate, block_align, bits = fmt
    if audio_format != 1:
        raise AssetError(f"WAV must be PCM format 1, found {audio_format}")
    if channels not in (1, 2):
        raise AssetError(f"WAV must be mono or stereo, found {channels} channels")
    if bits not in (8, 16):
        raise AssetError(f"WAV bits per sample must be 8 or 16, found {bits}")
    if sample_rate not in ALLOWED_RATES:
        raise AssetError(f"unsupported WAV sample rate {sample_rate}")
    expected_align = channels * (bits // 8)
    expected_rate = sample_rate * expected_align
    if block_align != expected_align or byte_rate != expected_rate:
        raise AssetError("WAV block align/byte rate do not match format")
    if len(pcm) == 0 or len(pcm) % expected_align != 0:
        raise AssetError("WAV data size is not a positive multiple of block align")
    duration = len(pcm) / expected_rate
    if not (0.0 < duration <= MAX_WAV_SECONDS):
        raise AssetError(f"WAV duration {duration:.3}s must be > 0 and <= 60")
    return WavData(sample_rate=sample_rate, bits=bits, channels=channels, data=pcm)


def normalize_wav(data: bytes) -> bytes:
    src = parse_wav_source(data)
    channels = src.channels
    bits = src.bits
    if channels == 1:
        mono = src.data
    else:
        step = bits // 8
        frames = len(src.data) // (step * 2)
        out = bytearray(frames * step)
        if bits == 16:
            for i in range(frames):
                l = struct.unpack_from("<h", src.data, i * 4)[0]
                r = struct.unpack_from("<h", src.data, i * 4 + 2)[0]
                avg = (l + r) // 2
                struct.pack_into("<h", out, i * 2, max(-32768, min(32767, avg)))
        else:
            for i in range(frames):
                l = src.data[i * 2]
                r = src.data[i * 2 + 1]
                avg = (l + r) // 2
                out[i] = max(0, min(255, avg))
        mono = bytes(out)
    if len(mono) > MAX_WAV_DATA:
        raise AssetError("canonical WAV data exceeds 4000000 bytes")
    byte_rate = src.sample_rate * (bits // 8)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(mono), b"WAVE", b"fmt ", 16, 1, 1,
        src.sample_rate, byte_rate, bits // 8, bits, b"data", len(mono),
    )
    result = header + mono
    validate_canonical_wav(result)
    return result


def validate_canonical_wav(data: bytes) -> dict[str, int]:
    """Validate the exact 44-byte canonical mono PCM WAV of FORMATS.md §6.1."""
    if len(data) < 44:
        raise AssetError("canonical WAV header is shorter than 44 bytes")
    (riff, riff_size, wave, fmt_id, fmt_size, audio_format, channels,
     sample_rate, byte_rate, block_align, bits, data_id, data_size) = struct.unpack_from(
        "<4sI4s4sIHHIIHH4sI", data, 0
    )
    if riff != b"RIFF":
        raise AssetError("missing RIFF chunk id")
    if wave != b"WAVE":
        raise AssetError("missing WAVE format")
    if fmt_id != b"fmt ":
        raise AssetError("missing fmt subchunk")
    if fmt_size != 16:
        raise AssetError("fmt subchunk size must be 16")
    if audio_format != 1:
        raise AssetError("audio format must be PCM (1)")
    if channels != 1:
        raise AssetError("canonical WAV must be mono")
    if sample_rate not in ALLOWED_RATES:
        raise AssetError(f"unsupported sample rate {sample_rate}")
    if bits not in (8, 16):
        raise AssetError(f"bits per sample must be 8 or 16, found {bits}")
    if block_align != bits // 8:
        raise AssetError("block align must equal bits / 8")
    if byte_rate != sample_rate * (bits // 8):
        raise AssetError("byte rate must equal sample_rate * block_align")
    if data_id != b"data":
        raise AssetError("missing data subchunk")
    if data_size == 0:
        raise AssetError("empty sample data")
    if data_size % block_align != 0:
        raise AssetError("data size is not a multiple of block align")
    if data_size > MAX_WAV_DATA:
        raise AssetError("data size exceeds 4000000 bytes")
    if len(data) != 44 + data_size:
        raise AssetError("file size does not equal 44 + data size")
    if riff_size != 36 + data_size:
        raise AssetError("RIFF chunk size must equal 36 + data size")
    duration = data_size / byte_rate
    if not (0.0 < duration <= MAX_WAV_SECONDS):
        raise AssetError("WAV duration must be > 0 and <= 60 seconds")
    return {
        "sample_rate": sample_rate,
        "bits": bits,
        "channels": channels,
        "data_bytes": data_size,
    }


def _cmd_png_to_ktex(args: argparse.Namespace) -> int:
    data = Path(args.input).read_bytes()
    image = parse_png(data)
    text = png_to_ktex(image, args.name, args.kind, args.transparent)
    Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    print(
        f"PNG OK: {image.width}x{image.height} indexed palette=256 "
        f"transparent={image.transparent if image.transparent is not None else -1}"
    )
    return 0


def _cmd_wav_normalize(args: argparse.Namespace) -> int:
    data = Path(args.input).read_bytes()
    result = normalize_wav(data)
    Path(args.out).write_bytes(result)
    info = validate_canonical_wav(result)
    print(
        f"WAV OK: {info['sample_rate']} Hz {info['bits']}-bit mono "
        f"{info['data_bytes']} bytes"
    )
    return 0


def _cmd_validate_png(args: argparse.Namespace) -> int:
    image = parse_png(Path(args.input).read_bytes())
    print(
        f"PNG OK: {image.width}x{image.height} indexed palette=256 "
        f"transparent={image.transparent if image.transparent is not None else -1}"
    )
    return 0


def _cmd_validate_wav(args: argparse.Namespace) -> int:
    data = Path(args.input).read_bytes()
    if args.canonical:
        info = validate_canonical_wav(data)
    else:
        src = parse_wav_source(data)
        info = {
            "sample_rate": src.sample_rate,
            "bits": src.bits,
            "channels": src.channels,
            "data_bytes": len(src.data),
        }
    print(
        f"WAV OK: {info['sample_rate']} Hz {info['bits']}-bit "
        f"{info['channels']}-channel {info['data_bytes']} bytes"
    )
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.path)
    data = path.read_bytes()
    if path.suffix.lower() == ".png":
        image = parse_png(data)
        print(f"PNG OK: {image.width}x{image.height} indexed palette=256")
        return 0
    if path.suffix.lower() == ".wav":
        info = validate_canonical_wav(data)
        print(f"WAV OK: {info['sample_rate']} Hz {info['bits']}-bit mono")
        return 0
    raise AssetError(f"unsupported source extension `{path.suffix}`")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="assets.py", description="Keel source asset import/validation")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("png-to-ktex", help="convert an indexed PNG to .ktex")
    p.add_argument("input")
    p.add_argument("--name", required=True)
    p.add_argument("--kind", required=True, choices=["texture", "sprite"])
    p.add_argument("--out", required=True)
    p.add_argument("--transparent", type=int, default=None)
    p.set_defaults(func=_cmd_png_to_ktex)

    p = sub.add_parser("wav-normalize", help="normalize a PCM WAV to canonical 44-byte mono")
    p.add_argument("input")
    p.add_argument("--out", required=True)
    p.set_defaults(func=_cmd_wav_normalize)

    p = sub.add_parser("validate-png", help="validate an indexed PNG source")
    p.add_argument("input")
    p.set_defaults(func=_cmd_validate_png)

    p = sub.add_parser("validate-wav", help="validate a WAV source")
    p.add_argument("input")
    p.add_argument("--canonical", action="store_true")
    p.set_defaults(func=_cmd_validate_wav)

    p = sub.add_parser("validate", help="validate a .png or canonical .wav")
    p.add_argument("path")
    p.set_defaults(func=_cmd_validate)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (AssetError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
