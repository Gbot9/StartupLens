"""Generate StartupLens icon.png / icon.ico: indigo tile with a power symbol."""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from png import write_ico, write_png  # noqa: E402

S = 256
SS = 4
TILE_TOP = (67, 56, 202)     # indigo-700
TILE_BOT = (30, 27, 75)      # indigo-950
GLYPH = (255, 255, 255)
GLOW = (199, 210, 254)       # indigo-200, used for the inner disc


def rounded(x, y, x0, y0, x1, y1, r) -> bool:
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def sample(x: float, y: float):
    if not rounded(x, y, 8, 8, 248, 248, 54):
        return (0, 0, 0, 0)
    t = (y - 8) / 240.0
    col = tuple(int(TILE_TOP[i] + (TILE_BOT[i] - TILE_TOP[i]) * t) for i in range(3))

    cx, cy, r, w = 128.0, 140.0, 62.0, 17.0
    dx, dy = x - cx, y - cy
    dist = math.hypot(dx, dy)
    # ring with a gap at the top, where the power bar passes through
    if r - w <= dist <= r:
        ang = abs(math.atan2(dx, -dy))          # 0 = straight up
        if ang > 0.46:
            col = GLYPH
    # the switch bar
    if 118 <= x <= 138 and 52 <= y <= 132:
        col = GLYPH
    return (col[0], col[1], col[2], 255)


def render():
    out, n = [], SS * SS
    for py in range(S):
        for px in range(S):
            pr = pg = pb = pa = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    r, g, b, a = sample(px + (sx + 0.5) / SS, py + (sy + 0.5) / SS)
                    af = a / 255.0
                    pr += r * af
                    pg += g * af
                    pb += b * af
                    pa += af
            if pa <= 0:
                out.append((0, 0, 0, 0))
                continue
            out.append((int(round(pr / pa)), int(round(pg / pa)),
                        int(round(pb / pa)), int(round(255 * pa / n))))
    return out


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    px = render()
    rows = []
    for y in range(S):
        row = bytearray()
        for x in range(S):
            r, g, b, _ = px[y * S + x]
            row += bytes((r, g, b))
        rows.append(bytes(row))
    write_png(os.path.join(here, "icon.png"), S, S, rows)
    write_ico(os.path.join(here, "icon.ico"), S, px)
    print("wrote StartupLens icon.png + icon.ico")
    return 0


if __name__ == "__main__":
    sys.exit(main())
