"""Write assets/version_info.txt (PyInstaller VSVersionInfo) for a given version."""
from __future__ import annotations

import sys
from pathlib import Path

TPL = """VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({vtuple}),
    prodvers=({vtuple}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        u'040904B0',
        [StringStruct(u'CompanyName', u'StartupLens'),
         StringStruct(u'FileDescription', u'StartupLens - duplicate file finder'),
         StringStruct(u'FileVersion', u'{v4}'),
         StringStruct(u'InternalName', u'StartupLens'),
         StringStruct(u'LegalCopyright', u'MIT License'),
         StringStruct(u'OriginalFilename', u'StartupLens.exe'),
         StringStruct(u'ProductName', u'StartupLens'),
         StringStruct(u'ProductVersion', u'{v4}')])
    ]),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
"""


def main(argv: list[str]) -> int:
    version = argv[1] if len(argv) > 1 else "1.0.0"
    parts = [int(p) for p in version.split(".") if p.isdigit()]
    while len(parts) < 4:
        parts.append(0)
    out = Path(__file__).resolve().parent / "version_info.txt"
    out.write_text(TPL.format(vtuple=", ".join(str(p) for p in parts[:4]),
                              v4=".".join(str(p) for p in parts[:4])),
                   encoding="utf-8", newline="\n")
    print(f"version_info.txt -> {version} ({out})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
