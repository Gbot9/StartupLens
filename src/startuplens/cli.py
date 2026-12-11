"""Headless: list autostart entries, toggle them, export JSON/CSV.

    startuplens --cli list
    startuplens --cli list --services --json startup.json
    startuplens --cli disable --id "reg:Run (HKCU):Discord"
    startuplens --cli enable  --id "task:\\MyTask"
"""
from __future__ import annotations

import argparse
import csv
import json
import sys

from . import __version__
from .catalog import build_catalog, is_admin, set_enabled, summarise


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="startuplens --cli",
                                description="List and toggle Windows autostart entries.")
    p.add_argument("--version", action="version", version=f"StartupLens {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    lst = sub.add_parser("list", help="show every autostart entry")
    lst.add_argument("--services", action="store_true", help="include auto-start services")
    lst.add_argument("--json", metavar="FILE")
    lst.add_argument("--csv", metavar="FILE")
    lst.add_argument("--source", default="", help="filter by source substring, e.g. HKCU")
    lst.add_argument("--only-enabled", action="store_true")
    lst.add_argument("--quiet", action="store_true")

    for name, help_ in (("disable", "stop an entry from starting"),
                        ("enable", "restore a disabled entry"),
                        ("toggle", "flip the state")):
        t = sub.add_parser(name, help=help_)
        t.add_argument("--id", dest="entry_id", required=True,
                       help="entry id as printed by 'list' (or its exact name)")
        t.add_argument("--services", action="store_true")
        t.add_argument("--json", metavar="FILE")
    return p


def find_entry(entries, key: str, services: bool):
    for e in entries:
        if e.id == key:
            return e
    matches = [e for e in entries if e.name.lower() == key.lower()]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        print(f"ambiguous name, use the id instead: {', '.join(e.id for e in matches)}")
        return None
    return None


def cmd_list(a) -> int:
    entries = build_catalog(include_services=a.services)
    if a.source:
        entries = [e for e in entries if a.source.lower() in e.source.lower()]
    if a.only_enabled:
        entries = [e for e in entries if e.status == "enabled"]
    st = summarise(entries)
    if not a.quiet:
        print(f"StartupLens {__version__} - {st['total']} entries"
              f" ({st['enabled']} enabled, {st['disabled']} disabled, {st['missing']} missing target)"
              f"{'' if is_admin() else '  [not elevated: services read-only]'}")
        print(f"{'STATUS':<9} {'SOURCE':<20} {'NAME':<34} COMMAND")
        for e in entries:
            flag = "   " if e.exists is not False else " ! "
            print(f"{e.status:<9} {e.source:<20} {e.name[:34]:<34}{flag}{e.command[:70]}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"version": __version__, "summary": st, "admin": is_admin(),
                       "entries": [e.as_dict() for e in entries]}, fh, indent=2, ensure_ascii=False)
        print(f"  json -> {a.json}")
    if a.csv:
        with open(a.csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["status", "source", "kind", "name", "command", "target_exists", "id"])
            for e in entries:
                w.writerow([e.status, e.source, e.kind, e.name, e.command, e.exists, e.id])
        print(f"  csv  -> {a.csv}")
    return 0


def cmd_toggle(a) -> int:
    entries = build_catalog(include_services=a.services or True)
    entry = find_entry(entries, a.entry_id, a.services)
    if entry is None:
        print(f"no entry matches: {a.entry_id}")
        return 1
    target = not (entry.status == "enabled") if a.cmd == "toggle" else (a.cmd == "enable")
    ok, msg = set_enabled(entry, target)
    print(("ok   " if ok else "FAIL ") + msg)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"id": entry.id, "ok": ok, "message": msg,
                       "status_after": "enabled" if target else "disabled"}, fh, indent=2)
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "list":
        return cmd_list(args)
    return cmd_toggle(args)


if __name__ == "__main__":
    sys.exit(main())
