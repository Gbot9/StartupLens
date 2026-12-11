# Changelog

All notable changes to this project. Format follows [Keep a Changelog](https://keepachangelog.com);
versions follow [SemVer](https://semver.org).

## [1.0.0] - 2026-12-10

First public release. Windows 10/11 x64, portable single file.

### Added
- Enumeration of four autostart families:
  registry `Run` / `RunOnce` in HKCU, HKLM and the `Wow6432Node` 32-bit view; user and all-users
  Startup folders; scheduled tasks whose trigger is *at logon / at startup / at boot*;
  optional auto-start services (`Start = 0|1|2`).
- Reversible toggles: registry values move to a `<key>\Disabled` subkey (value type preserved),
  Startup files move to `Startup\Disabled\`, tasks go through `schtasks /change /disable`,
  services flip `Start` 2↔4 (elevation required, reported honestly).
- GUI (tkinter, stdlib only): sortable table with status/source/command, filters
  (enabled / disabled / missing target / by source / free-text search), `Space` to toggle,
  `F5` to re-enumerate, copy-command and open-file-location actions, CSV export.
- CLI (`--cli list` / `disable` / `enable` / `toggle`): JSON and CSV output with stable field
  names, entry ids (`reg:…`, `lnk:…`, `task:…`, `svc:…`), real exit codes.
- Dead-entry detection: rows whose target executable no longer exists are flagged (`!`,
  `target_exists=false`). 8 of 34 entries on the reference machine were dead.
- Packaging: PyInstaller onefile build (6.7 MB), embedded icon and version resource,
  `SHA256SUMS.txt`, portable zip.
- 9 automated tests: command parsing, env expansion, task-CSV filtering, registry disable/enable
  round-trip against a throwaway HKCU key, Startup-folder round-trip, `set_enabled()` paths,
  summary counters, CLI JSON shape, CLI error exit code.

### Known limitations
- Not code-signed: SmartScreen requires "More info → Run anyway" on first run.
- Task enumeration uses `schtasks` (~3 s on a busy machine) rather than the COM API.
- No UWP/packaged-app startup tasks, no drivers, no signature or VirusTotal checks.
- Service toggles need an elevated session; the UI says so instead of failing silently.

[1.0.0]: ../../releases/tag/v1.0.0
