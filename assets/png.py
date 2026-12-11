"""Dead-simple PNG writer (RGB/RGBA, 8-bit, no deps) - used for icon + screenshots."""
from __future__ import annotations

import struct
import zlib


def _chunk(tag: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path: str, width: int, height: int, rows: list[bytes], alpha: bool = False) -> str:
    """`rows` = one bytes object per scanline, RGB (3 B/px) or RGBA (4 B/px)."""
    color_type = 6 if alpha else 2
    raw = b"".join(b"\x00" + r for r in rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(_chunk(b"IHDR", ihdr))
        fh.write(_chunk(b"IDAT", zlib.compress(raw, 9)))
        fh.write(_chunk(b"IEND", b""))
    return path


def bmp_to_png(bmp_path: str, png_path: str, crop: tuple[int, int, int, int] | None = None) -> str:
    """Convert a 24/32-bit BMP (as produced by desktop capture) to PNG."""
    with open(bmp_path, "rb") as fh:
        data = fh.read()
    if data[:2] != b"BM":
        raise ValueError("not a BMP")
    off = struct.unpack_from("<I", data, 10)[0]
    hdr = struct.unpack_from("<IiiHH", data, 14)
    width, height, bpp = hdr[1], hdr[2], hdr[4]
    top_down = height < 0
    height = abs(height)
    step = bpp // 8
    stride = ((width * bpp + 31) // 32) * 4

    x0, y0, w, h = crop if crop else (0, 0, width, height)
    w = min(w, width - x0)
    h = min(h, height - y0)
    rows = []
    for yy in range(h):
        src_y = y0 + yy if top_down else (height - 1 - (y0 + yy))
        base = off + src_y * stride + x0 * step
        line = data[base:base + w * step]
        if bpp == 32:
            px = bytearray()
            for i in range(0, len(line), 4):
                px += bytes((line[i + 2], line[i + 1], line[i]))
            rows.append(bytes(px))
        else:
            px = bytearray()
            for i in range(0, len(line), 3):
                px += bytes((line[i + 2], line[i + 1], line[i]))
            rows.append(bytes(px))
    return write_png(png_path, w, h, rows)


def write_ico(path: str, size: int, rgba: list[tuple[int, int, int, int]]) -> str:
    """32bpp BGRA .ico with straight alpha, one 256px frame (what Windows wants)."""
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0 if size >= 256 else size, 0 if size >= 256 else size,
                        0, 0, 1, 32, size * size * 4 + size * size // 8, 22)
    bih = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0,
                      size * size * 4, 0, 0, 0, 0)
    xor = bytearray()
    for y in range(size - 1, -1, -1):
        for x in range(size):
            r, g, b, a = rgba[y * size + x]
            xor += bytes((b, g, r, a))
    and_mask = b"\x00" * (size * size // 8)
    with open(path, "wb") as fh:
        fh.write(header + entry + bih + bytes(xor) + and_mask)
    return path
