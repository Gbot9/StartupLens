# X / Mastodon thread

**1/**
Task Manager's Startup tab is a partial view.
Registry RunOnce, the 32-bit Run key, logon scheduled tasks, auto-start services — none of it is
there. That is where nagware lives.
{{NAME}} lists all four and toggles them reversibly. 7 MB, no installer.
{{DOWNLOAD_URL}}

**2/**
Four sources, one table:
· HKCU / HKLM `Run` + `RunOnce` (+ Wow6432Node view)
· Startup folders (user + all users)
· scheduled tasks with logon / boot triggers
· auto-start services (opt-in)

**3/**
"Disable" is a move, not a delete:
· registry value → `<key>\Disabled` (value type preserved)
· Startup file → `Startup\Disabled\`
· task → `schtasks /change /disable`
· service → `Start` 2 ↔ 4

**4/**
The column that earned its keep: **does the target still exist?**
On my machine 8 of 34 entries pointed at exes that are long gone. Dead autostart entries still cost
logon time and make audits noisy.

**5/**
Numbers: 34 entries in 3.8 s, 281 with services. Nearly all of it is Windows' own
`schtasks /query /v`.
Scriptable too: `--cli list --json startup.json` → id, source, kind, command, status, target exists.

**6/**
MIT, stdlib Python + tkinter, no network code at all. Source + build script:
{{REPO_URL}}

**Hashtags:** #Windows11 #sysadmin #OpenSource #Python
