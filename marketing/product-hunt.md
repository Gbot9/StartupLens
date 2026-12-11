# Product Hunt

**Name:** {{NAME}}

**Tagline (60 char):**
`See and disable every program that starts with Windows`

**Topics:** Windows · Productivity · System Utilities · Open Source

**Description (260 char):**
Autostart manager for Windows: registry Run/RunOnce, Startup folders, logon scheduled tasks and
services in one table — with a reversible on/off switch and JSON export. 7 MB portable exe, MIT, no
telemetry.

**Full description:**

### The problem
Your PC boots slowly and you are not sure why. Task Manager lists *some* startup apps — the ones it
recognises — and stays quiet about `RunOnce` entries, the 32-bit registry view, scheduled tasks with
a logon trigger, and auto-start services. That is exactly where toolbars, updaters and nagware hide.

### The tool
{{NAME}} puts all four sources in one table:

| Source | Shown by Task Manager |
|---|---|
| Registry Run / RunOnce (HKCU, HKLM, 32-bit) | partially |
| Startup folders | yes |
| Logon/boot scheduled tasks | no |
| Auto-start services | no |

Every row has a reversible switch:

- **Registry** values move to `<key>\Disabled` (value type preserved)
- **Startup files** move to `Startup\Disabled\`
- **Tasks** disabled via `schtasks`
- **Services** flip `Start` 2 ↔ 4 (needs admin — the UI says so)

### Why people keep it
- **Nothing is deleted.** Undo is the same button.
- **Dead entries flagged.** 8 of 34 entries on the reference machine pointed at missing exes.
- **JSON for audits.** `--cli list --json` gives id, source, command, status, target-exists.
- **7 MB, portable.** No installer, no driver, no network code.

**First comment (maker):**

The design constraint I refused to relax: "disable" must be a move, never a delete. Deleting a
`Run` value works until you want it back — and then you have lost the original value type too,
which breaks `REG_EXPAND_SZ` entries that depend on `%USERPROFILE%`. Moving it into a `Disabled`
subkey keeps the round-trip lossless. Source: {{REPO_URL}}

**Gallery:**
1. `docs/screenshot.png` — the table with status/source/command
2. A "Task Manager vs StartupLens" side-by-side of sources
3. CLI JSON output excerpt
4. Benchmarks table
5. Icon on plain background
