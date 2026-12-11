"""Catalog + CLI tests. Registry tests use a throwaway HKCU key and clean up after themselves."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import winreg
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from startuplens.catalog import (Entry, disable_registry, disable_startup_file,    # noqa: E402
                                 enable_registry, enable_startup_file, parse_command,
                                 parse_tasks_csv, read_disabled_values, read_run_values,
                                 resolve_env, set_enabled, summarise, target_exists)

ok = fail = 0


def check(name, fn):
    global ok, fail
    try:
        fn()
        ok += 1
        print(f"[ok]   {name}")
    except Exception as e:  # noqa: BLE001
        fail += 1
        print(f"[FAIL] {name}: {e!r}")


def test_parse_command():
    assert parse_command('"C:\\Program Files\\App\\app.exe" --tray') == ("C:\\Program Files\\App\\app.exe", "--tray")
    assert parse_command(r"C:\Tools\run.exe") == (r"C:\Tools\run.exe", "")
    assert parse_command(r"C:\Tools\run.exe -silent") == (r"C:\Tools\run.exe", "-silent")
    assert parse_command("rundll32 shell32.dll,Control_RunDLL")[0] == "rundll32 shell32.dll,Control_RunDLL"
    print("       quoted + unquoted + arg splitting ok")


def test_env_expand_and_exists():
    os.environ["SL_TEST_DIR"] = r"C:\Windows"
    assert resolve_env(r"%SL_TEST_DIR%\System32") == r"C:\Windows\System32"
    assert target_exists(r'"C:\Windows\System32\notepad.exe"') is True
    assert target_exists(r"C:\definitely\not\here\x.exe") is False
    assert target_exists("notepad.exe") is True     # bare name resolves via PATH/System32


def test_tasks_parser():
    sample = (
        "HostName,TaskName,Status,Schedule Type,Task To Run,Author\r\n"
        "PC,\\Microsoft\\Windows\\Defrag\\ScheduledDefrag,Ready,At 02:00,DEFRAG.EXE,Microsoft\r\n"
        "PC,\\SyncHealth,Ready,At logon time,health.exe --check,Corp\r\n"
        "PC,\\Nightly,Disabled,At 23:00,backup.exe,Corp\r\n"
        "PC,\\BootAgent,Ready,At system startup,agent.exe,Corp\r\n"
    )
    rows = parse_tasks_csv(sample)
    names = [r["name"] for r in rows]
    assert r"\SyncHealth" in names and r"\BootAgent" in names, names
    assert r"\Nightly" not in names, "one-time schedule must be filtered out"
    assert r"\Microsoft\Windows\Defrag\ScheduledDefrag" not in names, "OS tasks are filtered"
    print(f"       kept {len(rows)} logon/boot tasks")


def test_registry_roundtrip():
    base = r"Software\StartupLensTests\Run"
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, base)
    except OSError:
        pass
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, base, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "DemoApp", 0, winreg.REG_SZ, r'"C:\Windows\System32\notepad.exe" /x')
    try:
        assert dict(read_run_values(base))["DemoApp"]
        disable_registry(base, "DemoApp")
        assert "DemoApp" not in dict(read_run_values(base)), "value still in Run"
        assert dict(read_disabled_values(base))["DemoApp"], "value not backed up"
        enable_registry(base, "DemoApp")
        assert dict(read_run_values(base))["DemoApp"], "value not restored"
        assert "DemoApp" not in dict(read_disabled_values(base)), "backup not cleaned"
        print("       disable -> backup -> enable round-trip ok")
    finally:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, base + r"\Disabled")
        except OSError:
            pass
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, base)
        except OSError:
            pass


def test_startup_folder_roundtrip():
    folder = tempfile.mkdtemp(prefix="sl_startup_")
    Path(folder, "demo.lnk").write_text("x")
    disable_startup_file(folder, "demo.lnk")
    assert not Path(folder, "demo.lnk").exists()
    assert Path(folder, "Disabled", "demo.lnk").exists()
    enable_startup_file(folder, "demo.lnk")
    assert Path(folder, "demo.lnk").exists()
    assert not Path(folder, "Disabled", "demo.lnk").exists()
    print("       startup folder disable -> enable ok")


def test_set_enabled_entry():
    """The public toggle path used by the CLI and GUI."""
    base = r"Software\StartupLensTests\Run2"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, base, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "Toggle", 0, winreg.REG_SZ, r"C:\Windows\notepad.exe")
    entry = Entry(id="t1", name="Toggle", source="Run (HKCU tests)", kind="registry",
                  command=r"C:\Windows\notepad.exe", status="enabled",
                  meta={"root": "HKCU", "path": base, "value": "Toggle"})
    try:
        ok1, msg1 = set_enabled(entry, False)
        assert ok1, msg1
        got = read_disabled_values(base)
        assert [n for n, _v in got] == ["Toggle"], got
        ok2, msg2 = set_enabled(entry, True)
        assert ok2, msg2
        assert [n for n, _v in read_run_values(base)] == ["Toggle"]
    finally:
        for p in (base + r"\Disabled", base):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, p)
            except OSError:
                pass


def test_summarise():
    entries = [
        Entry("a", "A", "Run (HKCU)", "registry", "x", "enabled", exists=True),
        Entry("b", "B", "Task Scheduler", "task", "y", "disabled", exists=True),
        Entry("c", "C", "Run (HKLM)", "registry", "z", "enabled", exists=False),
    ]
    s = summarise(entries)
    assert (s["total"], s["enabled"], s["disabled"], s["missing"]) == (3, 2, 1, 1), s


def _run(args):
    return subprocess.run([sys.executable, str(ROOT / "app.py"), *args],
                          capture_output=True, text=True, timeout=180)


def test_cli_list_json():
    out = Path(tempfile.mkdtemp()) / "startup.json"
    p = _run(["--cli", "list", "--json", str(out), "--quiet"])
    assert p.returncode == 0, p.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["entries"], "catalog came back empty"
    required = {"id", "name", "source", "kind", "command", "status", "detail", "exists"}
    assert required <= set(data["entries"][0]), data["entries"][0]
    kinds = {e["kind"] for e in data["entries"]}
    assert "registry" in kinds, f"no registry entries found: {kinds}"
    print(f"       {len(data['entries'])} entries, kinds={sorted(kinds)}")


def test_cli_bad_id():
    p = _run(["--cli", "disable", "--id", "nope:nothing"])
    assert p.returncode == 1, p.returncode
    assert "no entry matches" in p.stdout


if __name__ == "__main__":
    check("parse command lines", test_parse_command)
    check("env expansion + target existence", test_env_expand_and_exists)
    check("scheduled-task CSV filter", test_tasks_parser)
    check("registry disable/enable round-trip", test_registry_roundtrip)
    check("startup folder disable/enable", test_startup_folder_roundtrip)
    check("set_enabled() on an entry", test_set_enabled_entry)
    check("summary counters", test_summarise)
    check("cli list --json", test_cli_list_json)
    check("cli with unknown id exits 1", test_cli_bad_id)
    print(f"\n{ok} passed, {fail} failed")
    sys.exit(1 if fail else 0)
