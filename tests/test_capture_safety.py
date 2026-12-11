"""Regression test: documentation screenshots must never be screen captures.

An earlier version of assets/shot.py captured the screen DC over the window rectangle. When the
window failed to come forward, that produced images of the user's actual desktop. This test pins
the invariant that keeps it from coming back.
"""
from __future__ import annotations

import sys
import zlib
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'assets'))

ok = fail = 0


def check(name, fn):
    global ok, fail
    try:
        fn()
        ok += 1
        print(f'[ok]   {name}')
    except Exception as e:  # noqa: BLE001
        fail += 1
        print(f'[FAIL] {name}: {e!r}')


def test_no_screen_blit():
    src = (ROOT / 'assets' / 'shot.py').read_text(encoding='utf-8')
    assert 'PrintWindow' in src, 'shot.py must render the window with PrintWindow'
    assert 'BitBlt(' not in src, 'shot.py must not blit from a screen DC'
    assert 'SRCCOPY' not in src, 'shot.py must not copy screen pixels'
    assert 'render_window(' in src and 'verify(' in src


def test_png_is_window_only():
    path = ROOT / 'docs' / 'screenshot.png'
    data = path.read_bytes()
    pos, idat, w, h, ct = 8, b'', 0, 0, None
    while pos < len(data):
        ln, = struct.unpack_from('>I', data, pos)
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if tag == b'IHDR':
            w, h, _bd, ct = struct.unpack('>IIBB', body[:10])
        elif tag == b'IDAT':
            idat += body
        pos += 12 + ln
    bpp = 3 if ct == 2 else 4
    raw = zlib.decompress(idat)
    rows = [raw[i * (w * bpp + 1) + 1:(i + 1) * (w * bpp + 1)] for i in range(h)]
    assert 600 < w < 2600 and 400 < h < 1600, f'implausible size {w}x{h}'
    # the header band must be the app's own ink colour - a desktop capture would not be
    ink = (17, 24, 39)
    band = [tuple(rows[y][o:o + 3]) for y in range(40, 90) for o in range(0, w * bpp, bpp)]
    hits = sum(1 for p in band if p == ink)
    assert hits / len(band) > 0.4, f'header ink not dominant ({hits}/{len(band)})'


if __name__ == '__main__':
    check('shot.py uses PrintWindow, never a screen BitBlt', test_no_screen_blit)
    check('docs/screenshot.png is a window-only render', test_png_is_window_only)
    print(f'\n{ok} passed, {fail} failed')
    sys.exit(1 if fail else 0)