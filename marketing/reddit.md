# r/software (shorten for r/Windows11, r/sysadmin, r/techsupport)

**Title:** `{{NAME}} – see and disable every Windows autostart entry, including the ones Task Manager hides (open source, portable)`

**Body:**

Task Manager's Startup tab is not the whole picture. It misses `RunOnce`, the 32-bit
`Wow6432Node` Run key, scheduled tasks that fire at logon, and auto-start services.

{{NAME}} puts all of them in one table (7 MB portable exe, MIT, no installer):

- **Registry** `Run`/`RunOnce` in HKCU, HKLM and the 32-bit view
- **Startup folders** (user + all users)
- **Scheduled tasks** with logon/boot triggers
- **Services** with `Start=auto` (opt-in — 247 of them on a normal install)

Each row toggles **reversibly**: registry values move to a `Disabled` subkey, Startup files move to
a `Disabled` folder, tasks go through `schtasks`. Nothing is deleted.

The column I use most: **is the target still there?** On my machine 8 of 34 entries pointed at
exes that no longer exist.

Also: `{{NAME}}.exe --cli list --json startup.json` for audits and diffs.

Measured: 34 entries in 3.8 s (that is mostly Windows' own `schtasks`), 281 with services.

Repo + source: {{REPO_URL}}
Direct exe: {{DOWNLOAD_URL}} ({{SIZE_MB}} MB)

Unsigned exe, so SmartScreen warns once. If a toggle refuses on your machine, post the row and the
error — tasks owned by SYSTEM are the usual culprit.

---

**First comment (post yourself):**

Two implementation notes:

1. Disabling a registry entry **moves** the value into a `Disabled` subkey (Autoruns does the same).
   Deleting would work too, but then "undo" is impossible and half the value is lost — including
   the original type, which matters for `REG_EXPAND_SZ` entries that use `%USERPROFILE%`.
2. Services are opt-in because 247 auto-start services would bury the 34 real autostart entries.
   The point of the tool is the short list of things *you* installed.

**r/sysadmin variant title:** `Free portable autostart auditor: registry, Startup folders, logon tasks, services → JSON`
Body swap-in: lead with the JSON export and the "dead entry" detection (useful for fleet audits),
mention it needs no admin except for services.
