<div align="center">

<img src="docs/icon.png" width="96" alt="StartupLens icon">

# StartupLens

**See every program that starts with Windows — including the ones Task Manager hides.**

[![Download](https://img.shields.io/badge/download-StartupLens.exe-4338ca?style=for-the-badge&logo=windows&logoColor=white)](../../releases/latest)
[![Version](https://img.shields.io/badge/version-1.0.0-blue)](../../releases)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011%20x64-lightgrey)](#requirements)
[![No telemetry](https://img.shields.io/badge/telemetry-none-success)](#privacy)

One 7 MB exe that lists **everything** that runs when you log in — registry `Run`/`RunOnce`
(four hives/views), both Startup folders, scheduled tasks triggered at logon or boot, and
optionally every auto-start service — with a reversible on/off switch per row.

<img src="docs/screenshot.png" alt="StartupLens screenshot: autostart entries with status, source and command" width="880">

</div>

---

## Why

Task Manager's *Startup* tab shows you a curated subset: `Run` keys it recognises and Startup
folder shortcuts it can read. It does **not** show you the `RunOnce` entries, the 32-bit
`Wow6432Node` view, scheduled tasks with a logon trigger, or auto-start services — which is
exactly where the nagware lives.

StartupLens lists all of them in one table, marks rows whose target file no longer exists, and
toggles each one **reversibly**:

| Kind | Disable mechanism | Reversible |
|---|---|---|
| Registry `Run` / `RunOnce` | value moved to `<key>\Disabled` | yes, one click |
| Startup folder | file moved to `Startup\Disabled\` | yes |
| Scheduled task | `schtasks /change /disable` | yes |
| Service (opt-in) | `Start` value 2 → 4 (needs admin) | yes |

Nothing is deleted. Ever.

---

## Install

Grab `StartupLens.exe` from [Releases](../../releases/latest) — portable, no installer, no
admin needed for registry / Startup folder / task toggles. Services need an elevated run.

```powershell
Get-FileHash .\StartupLens.exe -Algorithm SHA256   # compare with SHA256SUMS.txt
```

**SmartScreen:** unsigned, so expect one "Windows protected your PC" prompt — **More info → Run
anyway**, or check the hash first.

### Requirements

Windows 10 1809+ / Windows 11 x64. No .NET, no redistributables, no account.

---

## What you are looking at

```
STATUS    SOURCE               NAME                               COMMAND
enabled   Run (HKCU)           Discord                            "…\Discord.exe" --processStart Discord.exe
enabled   Run (HKLM 32-bit)    Teams Machine-Wide                 "…\Update.exe" --processStart Teams.exe   !
enabled   Startup (all users)  nvkeep.cmd                         C:\ProgramData\…\nvkeep.cmd
enabled   Task Scheduler       \SyncHealth                        C:\…\health.exe --check
disabled  Run (HKCU)           Spotify                            "…\Spotify.exe" --autostart
```

- `!` marks a row whose target executable is **missing** — dead autostart entries that still burn
  a registry slot and sometimes a logon delay. On the machine this was written on, 8 of 34 entries
  pointed at files that no longer exist.
- Filter by *Enabled / Disabled / Missing target*, by source, or type to search.
- `Space` toggles the selected row. `F5` re-enumerates.

### CLI

```powershell
# inventory as JSON (id, name, source, kind, command, status, target exists)
StartupLens.exe --cli list --json startup.json

# include auto-start services (read-only unless elevated)
StartupLens.exe --cli list --services --csv startup.csv

# flip one entry - the id is printed by 'list'
StartupLens.exe --cli disable --id "reg:Run (HKCU):Discord"
StartupLens.exe --cli enable  --id "reg:Run (HKCU):Discord"
```

Exit codes: `0` ok, `1` error (unknown id, toggle refused), `2` usage.

---

## Measured performance

i5-10210U, 24 GB RAM, NVMe, Windows 10 19045, default settings:

| Operation | Result |
|---|---|
| Full catalog (registry + Startup folders + logon tasks) | 34 entries in **3.8 s** |
| Same catalog including auto-start services | 281 entries in **3.8 s** |
| Of those entries, targets that no longer exist | **8** (flagged `!`) |
| Test suite | 9/9 pass |

Almost all of the 3.8 s is `schtasks /query /v /fo csv` — Windows' task scheduler is slow to
enumerate, and StartupLens waits for it so the task list is complete rather than partial.

---

## Safety model

- **Reversible by construction.** Registry values are *moved*, not deleted; Startup files are
  *moved* into `Disabled\`; services flip one DWORD.
- **Preserves the value type.** A `REG_EXPAND_SZ` entry stays `REG_EXPAND_SZ` after a round-trip.
- **No elevation required** for the three common sources. Services are the exception, and the UI
  says so instead of failing silently.
- **No delete, no uninstall, no "cleaner".** It only turns autostart on or off.
- **No network code.** Grep the source: no `socket`, `urllib`, `requests`.

## What it does not do

- No signature verification / VirusTotal lookups (Autoruns does that; it needs the network).
- No Windows Store / UWP startup-tasks view (`Startup` app folder for packaged apps).
- No driver enumeration.
- No "optimise my boot time" theatre — it reports what exists, you decide.

## FAQ

**Why does it need a second to list tasks?** `schtasks` is the supported way to read tasks with
their triggers; enumerating the Task Scheduler COM API would need pywin32.

**Are services included by default?** No — 247 auto-start services on the test machine would bury
the 34 real autostart entries. Tick the box when you want the full picture.

**Does disabling a task require admin?** No, for tasks created for the current user. Tasks owned by
SYSTEM will refuse and the row will report the failure.

**How are the screenshots made?**`n`n`docs/screenshot.png` is rendered straight from the running window with `PrintWindow` into an offscreen bitmap - it is never a screen capture, so it cannot contain anything but the app itself. Regenerate with `python assets\shot.py --exe --demo`; `tests/test_capture_safety.py` enforces that.`n`n## Privacy

Local only. Your program list never leaves the machine.

## License

MIT — see [LICENSE](LICENSE).
