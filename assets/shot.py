"""Capture ONLY the app window into docs/screenshot.png - never the screen.

Why this file looks the way it does: an earlier version used `BitBlt` from the screen DC over
the window rectangle. If the window failed to come to the foreground (Windows blocks foreground
stealing), that code happily captured whatever was on screen at those coordinates - someone's
desktop. This version cannot do that:

  * `PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT)` asks the window (through DWM) to render
    itself into an offscreen DIB. Other windows, the desktop and the taskbar are not part of
    that surface, so nothing outside our own window can ever land in the image.
  * The result is verified before saving: the window title must be ours, the image must contain
    our header ink colour, and it must have real content (colour variance, distinct colours).
  * There is no screen-capture fallback. If PrintWindow fails, the script fails.

    python assets/shot.py --demo              -> docs/screenshot.png
    python assets/shot.py --exe               -> capture from dist\\StartupLens.exe
"""
from __future__ import annotations

import argparse
import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes as wt
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from png import write_png  # noqa: E402

APP_NAME = "StartupLens"
EXPECT_INK = (17, 24, 39)        # header band colour
TOLERANCE = 26
PW_RENDERFULLCONTENT = 0x00000002

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                ("biClrImportant", wt.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


def dpi_aware() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def find_window(substr: str, timeout: float = 25.0):
    end = time.time() + timeout
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def enum(hwnd, _l):
        n = user32.GetWindowTextLengthW(hwnd)
        if n:
            buf = ctypes.create_unicode_buffer(n + 2)
            user32.GetWindowTextW(hwnd, buf, n + 2)
            if buf.value.startswith(substr) and user32.IsWindowVisible(hwnd):
                found.append((hwnd, buf.value))
                return False
        return True

    while time.time() < end:
        found.clear()
        user32.EnumWindows(enum, 0)
        if found:
            return found[0]
        time.sleep(0.2)
    return None


def render_window(hwnd) -> tuple[int, int, list[bytes]]:
    """PrintWindow the window into a DIB and return top-down RGB rows."""
    user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
    rect = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise OSError("GetWindowRect failed")
    w, h = rect.right - rect.left, rect.bottom - rect.top
    if w < 200 or h < 150:
        raise OSError(f"implausible window size {w}x{h}")

    gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    gdi32.CreateDIBSection.restype = ctypes.c_void_p
    gdi32.CreateDIBSection.argtypes = [ctypes.c_void_p, ctypes.POINTER(BITMAPINFO),
                                       wt.UINT, ctypes.POINTER(ctypes.c_void_p),
                                       ctypes.c_void_p, wt.DWORD]
    gdi32.SelectObject.restype = ctypes.c_void_p
    gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi32.DeleteDC.argtypes = [ctypes.c_void_p]
    user32.GetDC.restype = ctypes.c_void_p
    user32.GetDC.argtypes = [wt.HWND]
    user32.ReleaseDC.argtypes = [wt.HWND, ctypes.c_void_p]
    user32.PrintWindow.argtypes = [wt.HWND, ctypes.c_void_p, wt.UINT]
    user32.PrintWindow.restype = wt.BOOL

    screen = user32.GetDC(None)
    mem = gdi32.CreateCompatibleDC(screen)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h            # top-down
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0        # BI_RGB
    bmi.bmiHeader.biSizeImage = w * h * 4
    bits = ctypes.c_void_p()
    hbmp = gdi32.CreateDIBSection(mem, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    if not hbmp or not bits:
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(None, screen)
        raise OSError("CreateDIBSection failed")
    old = gdi32.SelectObject(mem, hbmp)
    try:
        if not user32.PrintWindow(hwnd, mem, PW_RENDERFULLCONTENT):
            raise OSError("PrintWindow failed - refusing to fall back to screen capture")
        raw = ctypes.string_at(bits, w * h * 4)
    finally:
        gdi32.SelectObject(mem, old)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(None, screen)

    rows = []
    stride = w * 4
    for y in range(h):
        base = y * stride
        line = bytearray()
        for x in range(w):
            o = base + x * 4
            line += bytes((raw[o + 2], raw[o + 1], raw[o]))
        rows.append(bytes(line))
    return w, h, rows


def verify(w: int, h: int, rows: list[bytes]) -> None:
    """Fail loudly instead of saving a blank or foreign image."""
    sample_y = min(h - 10, int(h * 0.09))     # inside the header band
    best = None
    for y in (sample_y, int(h * 0.12), int(h * 0.05)):
        band = rows[y]
        n = len(band) // 3
        picks = [tuple(band[i * 3:i * 3 + 3]) for i in range(0, n, 12)]
        hit = sum(1 for p in picks
                  if all(abs(p[c] - EXPECT_INK[c]) <= TOLERANCE for c in range(3)))
        ratio = hit / max(1, len(picks))
        if best is None or ratio > best[1]:
            best = (y, ratio, picks[0])
    if best[1] < 0.5:
        raise SystemExit(f"verification failed: header ink not found on row {best[0]} "
                         f"(match {best[1]:.0%}) - window did not render")

    distinct = set()
    for y in range(0, h, 7):
        row = rows[y]
        for x in range(0, w, 9):
            o = x * 3
            distinct.add(row[o:o + 3])
    if len(distinct) < 40:
        raise SystemExit(f"verification failed: only {len(distinct)} distinct colours - blank image")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "screenshot.png"))
    ap.add_argument("--exe", action="store_true", help="capture dist/ rather than the source app")
    ap.add_argument("--demo", action="store_true", help="use built-in demo data")
    ap.add_argument("--wait", type=float, default=4.0)
    a = ap.parse_args()

    # deliberately DPI-unaware: a DPI-aware DIB is larger than what the window paints
    if a.exe:
        target = ROOT / "dist" / f"{APP_NAME}.exe"
        if not target.is_file():
            print("dist exe missing - run build.ps1", file=sys.stderr)
            return 1
        args = [str(target)]
    else:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        args = [str(pyw if pyw.exists() else sys.executable), str(ROOT / "app.py")]
    if a.demo:
        args.append("--demo")

    proc = subprocess.Popen(args, cwd=str(ROOT), creationflags=0x00000200,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        hit = find_window(APP_NAME)
        if not hit:
            print(f"window {APP_NAME!r} not found", file=sys.stderr)
            return 1
        hwnd, title = hit
        if APP_NAME not in title:
            print(f"title mismatch: {title!r}", file=sys.stderr)
            return 1
        time.sleep(a.wait)
        w, h, rows = render_window(hwnd)
        verify(w, h, rows)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_png(a.out, w, h, rows)
        print(f"[ok] {a.out}  {w}x{h}  (PrintWindow, window only)")
        return 0
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)


if __name__ == "__main__":
    sys.exit(main())
