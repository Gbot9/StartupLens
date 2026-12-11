"""Argument routing: GUI by default, CLI when --cli is present."""
from __future__ import annotations

import os
import sys

from . import APP_NAME, TAGLINE, __version__


def _hide_console() -> None:
    """Console-subsystem exe (so CLI callers get real exit codes); GUI hides the window."""
    if os.name != "nt":
        return
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass


HELP = f"""{APP_NAME} {__version__} - {TAGLINE}

Usage:
  startuplens.exe                      open the GUI
  startuplens.exe --demo               GUI demo data (screenshots, no changes)
  startuplens.exe --cli list [--services] [--json FILE] [--csv FILE] [--source HKCU] [--quiet]
  startuplens.exe --cli disable --id "<entry id>"
  startuplens.exe --cli enable  --id "<entry id>"
  startuplens.exe --cli toggle  --id "<entry id>"

Sources: registry Run/RunOnce (HKCU + HKLM + 32-bit view), user and all-users Startup folders,
scheduled tasks triggered at logon/boot, and (opt-in) auto-start services.

Everything is reversible: registry values move to a "Disabled" subkey, Startup files move to a
"Disabled" subfolder, tasks are disabled via schtasks, services need an elevated shell.

Exit codes: 0 ok, 1 error, 2 usage.
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if "--version" in args or "-V" in args:
        print(f"{APP_NAME} {__version__}")
        return 0
    if "--help" in args or "-h" in args:
        print(HELP)
        return 0
    if "--cli" in args:
        args.remove("--cli")
        from .cli import main as cli_main
        if not args:
            print(HELP)
            return 2
        return cli_main(args)

    demo = "--demo" in args
    _hide_console()
    from .gui import run
    return run(demo=demo)


if __name__ == "__main__":
    sys.exit(main())
