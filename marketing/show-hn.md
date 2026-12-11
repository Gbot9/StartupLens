# Show HN

**Title options (≤80 chars):**

1. `Show HN: StartupLens – every Windows autostart entry, including the hidden ones`
2. `Show HN: Task Manager hides half your startup apps, so I wrote a 7 MB lister`
3. `Show HN: Reversible autostart manager for Windows (registry, folders, tasks, services)`

**URL:** {{REPO_URL}}

**Text (first comment):**

Task Manager's Startup tab is a curated view. It covers `Run` keys it recognises and Startup
folder shortcuts it can parse — and silently omits `RunOnce`, the 32-bit `Wow6432Node` view,
scheduled tasks with a logon trigger, and auto-start services. That is exactly where most nagware
sits.

{{NAME}} lists all four families in one table and gives each row a reversible toggle:

- registry `Run` / `RunOnce` → value **moved** to `<key>\Disabled` (type preserved, e.g.
  `REG_EXPAND_SZ` stays expandable)
- Startup folders → file **moved** to `Startup\Disabled\`
- scheduled tasks → `schtasks /change /disable`
- services (opt-in, needs admin) → `Start` 2 ↔ 4

Nothing is deleted anywhere in the codebase.

The most useful column turned out to be the boring one: **does the target still exist?** On the
machine this was built on, 8 of 34 entries pointed at executables that are gone — dead registry
slots that still cost logon time and make audits noisy.

Measurements: 34 entries in 3.8 s, 281 including services. Almost all of that time is
`schtasks /query /v`, which is the supported way to read task triggers without pywin32.

Also a CLI for audits: `{{NAME}}.exe --cli list --json startup.json` returns id, source, kind,
command, status and target-existence per row — handy for diffing two machines.

Deliberate limits: no signature/VirusTotal checks (no network code at all), no UWP startup tasks,
no drivers, no "boot optimizer" theatre. MIT.

Download: {{DOWNLOAD_URL}} (`{{EXE_NAME}}`, {{SIZE_MB}} MB, unsigned — SHA256 in the release)

Happy to go deep on the registry move-not-delete approach, `schtasks` parsing, or why services are
off by default.

---

**Prep answers:**

- *Why not Autoruns?* Autoruns is authoritative and shows ~30 locations. It is also a firehose of
  checkboxes and it does not have a scriptable JSON export. This is the 80/20 version.
- *Does it need admin?* No for registry/folders/tasks. Yes for services, and the UI says so.
- *Is "disable" permanent?* It is a move. The same button moves it back.
