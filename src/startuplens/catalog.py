"""Autostart enumeration + enable/disable for the four places Windows hides them.

Sources covered:
  registry  HKCU/HKLM  ...\\CurrentVersion\\Run and RunOnce (both 64- and 32-bit views)
  folder    user + all-users Startup folders
  task      scheduled tasks triggered at logon / boot  (schtasks /query /v /fo csv)
  service   auto-start services from HKLM\\SYSTEM\\CurrentControlSet\\Services

Disabling is reversible and non-destructive: registry values move into a "Disabled" subkey,
Startup files move into a "Disabled" subfolder, tasks are disabled through schtasks, services
flip their Start value to 4 (needs admin).
"""
from __future__ import annotations

import csv
import io
import os
import shutil
import subprocess
import winreg
from dataclasses import dataclass, field

RUN_PATHS = [
    (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run",
     "Run (HKCU)", winreg.KEY_WOW64_64KEY),
    (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\RunOnce",
     "RunOnce (HKCU)", winreg.KEY_WOW64_64KEY),
    (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run",
     "Run (HKLM)", winreg.KEY_WOW64_64KEY),
    (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\RunOnce",
     "RunOnce (HKLM)", winreg.KEY_WOW64_64KEY),
    (winreg.HKEY_LOCAL_MACHINE,
     r"Software\Wow6432Node\Microsoft\Windows\CurrentVersion\Run",
     "Run (HKLM 32-bit)", winreg.KEY_WOW64_32KEY),
]

DISABLED_SUB = "Disabled"
CREATE_NO_WINDOW = 0x08000000


@dataclass
class Entry:
    id: str
    name: str
    source: str                 # human label, e.g. "Run (HKCU)"
    kind: str                   # registry | folder | task | service
    command: str
    status: str = "enabled"     # enabled | disabled | unknown
    detail: str = ""            # resolved target path, publisher-ish hint, or task trigger
    exists: bool | None = None
    meta: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "source": self.source, "kind": self.kind,
            "command": self.command, "status": self.status, "detail": self.detail,
            "exists": self.exists, "meta": self.meta,
        }


# --------------------------------------------------------------- parsing
def parse_command(raw: str) -> tuple[str, str]:
    """Split a Run value like '"C:\\Program Files\\App\\app.exe" --tray' into (exe, args)."""
    raw = (raw or "").strip()
    if raw.startswith('"'):
        end = raw.find('"', 1)
        if end > 0:
            return raw[1:end], raw[end + 1:].strip()
        return raw.strip('"'), ""
    low = raw.lower()
    for ext in (".exe", ".cmd", ".bat", ".com", ".ps1"):
        i = low.find(ext + " ")
        if i > 0:
            cut = i + len(ext)
            return raw[:cut], raw[cut:].strip()
    return raw, ""


def resolve_env(text: str) -> str:
    return os.path.expandvars(text or "")


def target_exists(command: str) -> bool | None:
    exe, _args = parse_command(command)
    exe = resolve_env(exe)
    if not exe:
        return None
    if os.path.exists(exe):
        return True
    if not os.path.dirname(exe):
        # bare names ("explorer.exe", "rundll32") resolve through PATH, then System32
        if shutil.which(exe):
            return True
        system32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
        for cand in (exe, exe + ".exe"):
            if os.path.exists(os.path.join(system32, cand)):
                return True
        return False
    return False


TASK_TRIGGERS_OF_INTEREST = ("at logon", "at startup", "at system startup", "at boot",
                             "on an event")


def parse_tasks_csv(text: str) -> list[dict]:
    """Keep only tasks whose schedule fires at logon/boot. Tolerates localised headers."""
    rows = []
    try:
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            norm = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            name = norm.get("taskname") or norm.get("task name") or ""
            if not name or name.lower().startswith("\\microsoft\\windows\\"):
                continue
            schedule = (norm.get("schedule type") or norm.get("schedule") or "").lower()
            if not any(t in schedule for t in TASK_TRIGGERS_OF_INTEREST):
                continue
            rows.append({
                "name": name,
                "schedule": schedule,
                "status": (norm.get("status") or "").lower(),
                "command": norm.get("task to run") or norm.get("task to run ") or "",
                "author": norm.get("author") or "",
            })
    except csv.Error:
        return []
    return rows


# --------------------------------------------------------------- registry ops
def _open(path: str, root=winreg.HKEY_CURRENT_USER, access=winreg.KEY_READ):
    return winreg.OpenKey(root, path, 0, access)


def read_run_values(path: str, root=winreg.HKEY_CURRENT_USER) -> list[tuple[str, str]]:
    out = []
    try:
        key = _open(path, root)
    except OSError:
        return out
    with key:
        i = 0
        while True:
            try:
                name, value, _t = winreg.EnumValue(key, i)
            except OSError:
                break
            out.append((name, value))
            i += 1
    return out


def disable_registry(path: str, name: str, root=winreg.HKEY_CURRENT_USER) -> str:
    """Move a value into <path>\\Disabled. Returns the stored value on success."""
    with _open(path, root, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        value, vtype = winreg.QueryValueEx(key, name)
    backup_path = path + "\\" + DISABLED_SUB
    with winreg.CreateKeyEx(root, backup_path, 0, winreg.KEY_SET_VALUE) as bak:
        winreg.SetValueEx(bak, name, 0, vtype, value)
    with _open(path, root, winreg.KEY_SET_VALUE) as key:
        winreg.DeleteValue(key, name)
    return value


def enable_registry(path: str, name: str, root=winreg.HKEY_CURRENT_USER) -> str:
    """Move a value back out of <path>\\Disabled."""
    backup_path = path + "\\" + DISABLED_SUB
    with _open(backup_path, root, winreg.KEY_READ | winreg.KEY_WRITE) as bak:
        value, vtype = winreg.QueryValueEx(bak, name)
    with winreg.CreateKeyEx(root, path, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, name, 0, vtype, value)
    with _open(backup_path, root, winreg.KEY_SET_VALUE) as bak:
        winreg.DeleteValue(bak, name)
    return value


def read_disabled_values(path: str, root=winreg.HKEY_CURRENT_USER) -> list[tuple[str, str]]:
    return read_run_values(path + "\\" + DISABLED_SUB, root)


# --------------------------------------------------------------- folders
def startup_folders() -> list[tuple[str, str]]:
    appdata = os.environ.get("APPDATA", "")
    programdata = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
    return [
        (os.path.join(appdata, r"Microsoft\Windows\Start Menu\Programs\Startup"), "Startup (user)"),
        (os.path.join(programdata, r"Microsoft\Windows\Start Menu\Programs\Startup"), "Startup (all users)"),
    ]


def disable_startup_file(folder: str, filename: str) -> str:
    src = os.path.join(folder, filename)
    dst_dir = os.path.join(folder, DISABLED_SUB)
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, filename)
    if os.path.exists(dst):
        raise FileExistsError(dst)
    os.rename(src, dst)
    return dst


def enable_startup_file(folder: str, filename: str) -> str:
    src = os.path.join(folder, DISABLED_SUB, filename)
    dst = os.path.join(folder, filename)
    if os.path.exists(dst):
        raise FileExistsError(dst)
    os.rename(src, dst)
    return dst


# --------------------------------------------------------------- tasks / services
def _run(args: list[str]) -> tuple[int, str]:
    try:
        p = subprocess.run(args, capture_output=True, timeout=45, creationflags=CREATE_NO_WINDOW)
        out = (p.stdout or b"").decode("oem", "replace")
        err = (p.stderr or b"").decode("oem", "replace")
        return p.returncode, out or err
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


def list_tasks() -> list[dict]:
    code, out = _run(["schtasks", "/query", "/fo", "csv", "/v"])
    if code != 0:
        return []
    return parse_tasks_csv(out)


def set_task_enabled(task_name: str, enabled: bool) -> tuple[bool, str]:
    flag = "/enable" if enabled else "/disable"
    code, out = _run(["schtasks", "/change", "/tn", task_name, flag])
    return code == 0, out.strip()


def list_auto_services() -> list[dict]:
    base = r"SYSTEM\CurrentControlSet\Services"
    out = []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base)
    except OSError:
        return out
    with root:
        i = 0
        while True:
            try:
                name = winreg.EnumKey(root, i)
            except OSError:
                break
            i += 1
            try:
                with winreg.OpenKey(root, name) as svc:
                    start, _ = winreg.QueryValueEx(svc, "Start")
                    if start not in (0, 1, 2):        # boot, system, auto
                        continue
                    image, _ = winreg.QueryValueEx(svc, "ImagePath")
            except OSError:
                continue
            out.append({"name": name, "start": start, "image": image})
    return out


def set_service_start(service: str, start: int) -> tuple[bool, str]:
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            rf"SYSTEM\CurrentControlSet\Services\{service}", 0,
                            winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "Start", 0, winreg.REG_DWORD, start)
        return True, ""
    except OSError as e:
        return False, str(e)


# --------------------------------------------------------------- catalog
def _reg_entries(root, path, label, view) -> list[Entry]:
    entries = []
    for name, value in read_run_values(path, root):
        entries.append(Entry(
            id=f"reg:{label}:{name}", name=name, source=label, kind="registry",
            command=value, status="enabled", detail=parse_command(value)[0],
            exists=target_exists(value), meta={"root": "HKCU" if root == winreg.HKEY_CURRENT_USER else "HKLM",
                                              "path": path, "value": name, "view": view}))
    for name, value in read_disabled_values(path, root):
        entries.append(Entry(
            id=f"reg:{label}:{name}", name=name, source=label, kind="registry",
            command=value, status="disabled", detail=parse_command(value)[0],
            exists=target_exists(value), meta={"root": "HKCU" if root == winreg.HKEY_CURRENT_USER else "HKLM",
                                              "path": path, "value": name, "view": view}))
    return entries


def _folder_entries() -> list[Entry]:
    entries = []
    for folder, label in startup_folders():
        if not os.path.isdir(folder):
            continue
        for f in os.listdir(folder):
            full = os.path.join(folder, f)
            if os.path.isfile(full):
                entries.append(Entry(id=f"lnk:{label}:{f}", name=f, source=label, kind="folder",
                                     command=full, status="enabled", detail=full, exists=True,
                                     meta={"folder": folder, "file": f}))
        disabled_dir = os.path.join(folder, DISABLED_SUB)
        if os.path.isdir(disabled_dir):
            for f in os.listdir(disabled_dir):
                full = os.path.join(disabled_dir, f)
                if os.path.isfile(full):
                    entries.append(Entry(id=f"lnk:{label}:{f}", name=f, source=label, kind="folder",
                                         command=full, status="disabled", detail=full, exists=True,
                                         meta={"folder": folder, "file": f}))
    return entries


def _task_entries() -> list[Entry]:
    entries = []
    for t in list_tasks():
        status = "disabled" if "disabled" in t["status"] else "enabled"
        entries.append(Entry(id=f"task:{t['name']}", name=t["name"].split("\\")[-1],
                             source="Task Scheduler", kind="task",
                             command=t["command"], status=status, detail=t["schedule"],
                             exists=target_exists(t["command"]),
                             meta={"task": t["name"], "author": t["author"]}))
    return entries


def _service_entries() -> list[Entry]:
    entries = []
    for s in list_auto_services():
        entries.append(Entry(id=f"svc:{s['name']}", name=s["name"], source="Service (auto)", kind="service",
                             command=s["image"], status="enabled" if s["start"] in (0, 1) else "enabled",
                             detail="boot" if s["start"] == 0 else ("system" if s["start"] == 1 else "auto"),
                             exists=target_exists(s["image"].strip('"')),
                             meta={"service": s["name"], "start": s["start"]}))
    return entries


def build_catalog(include_services: bool = False) -> list[Entry]:
    entries: list[Entry] = []
    for root, path, label, view in RUN_PATHS:
        try:
            entries += _reg_entries(root, path, label, view)
        except OSError:
            pass
    try:
        entries += _folder_entries()
    except OSError:
        pass
    try:
        entries += _task_entries()
    except Exception:  # noqa: BLE001
        pass
    if include_services:
        try:
            entries += _service_entries()
        except OSError:
            pass
    entries.sort(key=lambda e: (e.status != "enabled", e.source, e.name.lower()))
    return entries


# --------------------------------------------------------------- actions
def set_enabled(entry: Entry, enabled: bool) -> tuple[bool, str]:
    """Toggle one entry. Returns (ok, message)."""
    want = "enabled" if enabled else "disabled"
    if entry.status == want:
        return True, "already " + want
    try:
        if entry.kind == "registry":
            root = winreg.HKEY_CURRENT_USER if entry.meta["root"] == "HKCU" else winreg.HKEY_LOCAL_MACHINE
            fn = enable_registry if enabled else disable_registry
            fn(entry.meta["path"], entry.meta["value"], root)
            entry.status = want
            return True, f"{want} {entry.name}"
        if entry.kind == "folder":
            fn = enable_startup_file if enabled else disable_startup_file
            fn(entry.meta["folder"], entry.meta["file"])
            entry.status = want
            return True, f"{want} {entry.name}"
        if entry.kind == "task":
            ok, msg = set_task_enabled(entry.meta["task"], enabled)
            if ok:
                entry.status = want
            return ok, msg or want
        if entry.kind == "service":
            ok, msg = set_service_start(entry.meta["service"], 2 if enabled else 4)
            if ok:
                entry.status = want
            return ok, msg or want
    except OSError as e:
        return False, str(e)
    return False, "unknown entry kind"


def is_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def summarise(entries: list[Entry]) -> dict:
    out = {"total": len(entries), "enabled": 0, "disabled": 0, "missing": 0}
    for e in entries:
        out[e.status] = out.get(e.status, 0) + 1
        if e.exists is False:
            out["missing"] += 1
    return out
