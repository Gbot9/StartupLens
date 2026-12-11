# Roadmap

## 1.1 - the gaps users will hit first
- [ ] Code signing (SmartScreen)
- [ ] Signature check: "is this exe signed, and by whom" without any network call
- [ ] Sortable columns by click, and a "logon delay" column (tasks with `Delay`)
- [ ] Export/import a *profile*: which entries you disabled, so a new machine can be matched

## 1.2 - the parts Autoruns still wins
- [ ] UWP / packaged-app startup tasks (`%LOCALAPPDATA%\Packages\…\Startup`)
- [ ] Trigger detail per task (logon user, delay, conditions) from the task XML
- [ ] "Explain this entry" panel: what the exe is, when it was installed, signer name
- [ ] Boot time report (Event Log 100/101) so "did disabling help?" is answerable

## 1.3 - if the above land
- [ ] Compare two machines' autostart lists (JSON diff)
- [ ] Watch mode: alert when a new autostart entry appears
- [ ] Winget manifest
- [ ] Handler for `autoruns`-style `.arn` files (no - out of scope, that is Autoruns' format)

## Explicitly not planned
- Deleting anything (values and files are always *moved*, never removed)
- Bundled "PC tune-up", registry cleaner, or driver updater
- Uploading program lists anywhere, ever
- Auto-disable suggestions without the user reading the row
