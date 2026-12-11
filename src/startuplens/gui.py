"""Tkinter UI: one table of everything that starts with Windows, toggle per row."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import APP_NAME, TAGLINE, __version__
from .catalog import (Entry, build_catalog, is_admin, set_enabled, summarise,
                      target_exists)

BG = "#f5f6fa"
CARD = "#ffffff"
INK = "#111827"
MUTED = "#6b7280"
ACCENT = "#4338ca"      # indigo-700
ACCENT_HI = "#3730a3"
OK = "#15803d"
BAD = "#b91c1c"
WARN = "#a16207"


class StartupLensApp(tk.Tk):
    def __init__(self, demo: bool = False):
        super().__init__()
        self.title(f"{APP_NAME} {__version__} - {TAGLINE}")
        self.geometry("1240x760")
        self.minsize(980, 560)
        self.configure(bg=BG)

        self.entries: list[Entry] = []
        self.visible: list[Entry] = []
        self.admin = False

        self._style()
        self._build()
        if demo:
            self._seed_demo()
        else:
            self.after(120, self.refresh)

    # ------------------------------------------------------------------ ui
    def _style(self) -> None:
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TFrame", background=BG)
        st.configure("Card.TFrame", background=CARD)
        st.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 9))
        st.configure("Card.TLabel", background=CARD, foreground=INK, font=("Segoe UI", 9))
        st.configure("H1.TLabel", background=INK, foreground="#ffffff", font=("Segoe UI Semibold", 15))
        st.configure("Sub.TLabel", background=INK, foreground="#9ca3af", font=("Segoe UI", 9))
        st.configure("Sum.TLabel", background=BG, foreground=INK, font=("Segoe UI Semibold", 10))
        st.configure("TButton", font=("Segoe UI", 9), padding=(10, 4))
        st.configure("Accent.TButton", font=("Segoe UI Semibold", 9), background=ACCENT,
                     foreground="#fff", padding=(14, 6), borderwidth=0)
        st.map("Accent.TButton", background=[("active", ACCENT_HI), ("disabled", "#c7d2fe")])
        st.configure("Treeview", font=("Segoe UI", 9), rowheight=24, background=CARD,
                     fieldbackground=CARD, borderwidth=0)
        st.configure("Treeview.Heading", font=("Segoe UI Semibold", 9), background="#eceefa",
                     foreground=INK, relief="flat")
        st.configure("TCombobox", padding=3)

    def _build(self) -> None:
        head = tk.Frame(self, bg=INK, height=62)
        head.pack(fill="x")
        head.pack_propagate(False)
        left = tk.Frame(head, bg=INK)
        left.pack(side="left", padx=18, pady=9)
        ttk.Label(left, text=APP_NAME, style="H1.TLabel").pack(anchor="w")
        ttk.Label(left, text=TAGLINE, style="Sub.TLabel").pack(anchor="w")
        self.admin_lbl = ttk.Label(head, text="", style="Sub.TLabel")
        self.admin_lbl.pack(side="right", padx=18)

        body = ttk.Frame(self, padding=(16, 12, 16, 10))
        body.pack(fill="both", expand=True)

        bar = ttk.Frame(body)
        bar.pack(fill="x")
        ttk.Label(bar, text="Show").pack(side="left", padx=(0, 6))
        self.filter = tk.StringVar(value="All entries")
        cb = ttk.Combobox(bar, textvariable=self.filter, state="readonly", width=22,
                          values=["All entries", "Enabled only", "Disabled only", "Missing target",
                                  "Registry only", "Startup folders", "Tasks", "Services"])
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda _e: self.render())
        self.services_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text="Include auto-start services", variable=self.services_var,
                        command=self.refresh).pack(side="left", padx=12)
        ttk.Label(bar, text="search").pack(side="left", padx=(8, 4))
        self.search = tk.StringVar()
        ent = ttk.Entry(bar, textvariable=self.search, width=26)
        ent.pack(side="left")
        ent.bind("<KeyRelease>", lambda _e: self.render())
        ttk.Button(bar, text="Refresh (F5)", command=self.refresh).pack(side="right")
        self.toggle_btn = ttk.Button(bar, text="Disable", style="Accent.TButton",
                                     command=self.toggle_selected, state="disabled")
        self.toggle_btn.pack(side="right", padx=8)

        wrap = ttk.Frame(body, style="Card.TFrame")
        wrap.pack(fill="both", expand=True, pady=(10, 8))
        cols = ("status", "source", "command", "target")
        self.tree = ttk.Treeview(wrap, columns=cols, show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Name")
        self.tree.column("#0", width=300, minwidth=180)
        for key, label, w in (("status", "Status", 90), ("source", "Where", 150),
                              ("command", "Command", 430), ("target", "Target", 70)):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=w, anchor="w" if key != "target" else "center",
                             stretch=(key == "command"))
        self.tree.tag_configure("disabled", foreground="#9ca3af")
        self.tree.tag_configure("missing", foreground=BAD)
        vs = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vs.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._on_select())
        self.tree.bind("<space>", lambda _e: self.toggle_selected())
        self.tree.bind("<F5>", lambda _e: self.refresh())

        foot = ttk.Frame(body)
        foot.pack(fill="x")
        self.summary = ttk.Label(foot, text="Loading…", style="Sum.TLabel")
        self.summary.pack(side="left")
        ttk.Button(foot, text="Export CSV", command=self.export_csv).pack(side="right")
        ttk.Button(foot, text="Open file location", command=self.open_location).pack(side="right", padx=8)
        ttk.Button(foot, text="Copy command", command=self.copy_command).pack(side="right")
        self.status = ttk.Label(body, text="", style="TLabel")
        self.status.pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------- helpers
    def _matches(self, e: Entry) -> bool:
        f = self.filter.get()
        if f == "Enabled only" and e.status != "enabled":
            return False
        if f == "Disabled only" and e.status != "disabled":
            return False
        if f == "Missing target" and e.exists is not False:
            return False
        if f == "Registry only" and e.kind != "registry":
            return False
        if f == "Startup folders" and e.kind != "folder":
            return False
        if f == "Tasks" and e.kind != "task":
            return False
        if f == "Services" and e.kind != "service":
            return False
        q = self.search.get().strip().lower()
        if q and q not in f"{e.name} {e.command} {e.source}".lower():
            return False
        return True

    def refresh(self) -> None:
        self.status.configure(text="Enumerating registry, Startup folders, scheduled tasks…")
        self.update_idletasks()
        self.entries = build_catalog(include_services=self.services_var.get())
        self.admin = is_admin()
        self.admin_lbl.configure(text="elevated" if self.admin else "standard user")
        st = summarise(self.entries)
        self.summary.configure(
            text=f"{st['total']} entries  ·  {st['enabled']} enabled  ·  {st['disabled']} disabled"
                 f"  ·  {st['missing']} pointing at a missing file")
        self.status.configure(text="Space or the button toggles the selected row. "
                                   "Registry values move to a Disabled subkey - fully reversible.")
        self.render()

    def render(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.visible = [e for e in self.entries if self._matches(e)]
        for e in self.visible:
            tags = []
            if e.status == "disabled":
                tags.append("disabled")
            if e.exists is False:
                tags.append("missing")
            self.tree.insert("", "end", iid=e.id, text=e.name,
                             values=(e.status, e.source, e.command[:120],
                                     "missing" if e.exists is False else "ok"),
                             tags=tuple(tags))
        self.toggle_btn.configure(state="disabled")

    def _selected(self) -> Entry | None:
        sel = self.tree.selection()
        if not sel:
            return None
        for e in self.visible:
            if e.id == sel[0]:
                return e
        return None

    def _on_select(self) -> None:
        e = self._selected()
        if not e:
            self.toggle_btn.configure(state="disabled")
            return
        self.toggle_btn.configure(text="Enable" if e.status == "disabled" else "Disable",
                                  state="normal")
        self.status.configure(text=f"{e.id}   ·   {e.command[:150]}")

    # ------------------------------------------------------------- actions
    def toggle_selected(self) -> None:
        e = self._selected()
        if not e:
            return
        target = e.status == "disabled"
        if e.kind == "service" and not self.admin:
            messagebox.showwarning("StartupLens", "Services need an elevated StartUpLens "
                                                  "(run as administrator) to change.")
            return
        ok, msg = set_enabled(e, target)
        if ok:
            self.status.configure(text=msg)
            self.refresh()
        else:
            messagebox.showerror("StartupLens", msg)

    def open_location(self) -> None:
        e = self._selected()
        if not e:
            return
        path = e.detail if e.kind == "folder" else e.command
        path = os.path.expandvars(path.strip('"'))
        folder = path if os.path.isdir(path) else os.path.dirname(path)
        try:
            os.startfile(folder)  # noqa: S606 - intended, user-initiated
        except OSError as err:
            messagebox.showerror("StartupLens", str(err))

    def copy_command(self) -> None:
        e = self._selected()
        if not e:
            return
        self.clipboard_clear()
        self.clipboard_append(e.command)
        self.status.configure(text="Command copied to clipboard")

    def export_csv(self) -> None:
        if not self.entries:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            initialfile="startuplens.csv",
                                            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        import csv
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["status", "source", "kind", "name", "command", "target_exists", "id"])
            for e in self.entries:
                w.writerow([e.status, e.source, e.kind, e.name, e.command, e.exists, e.id])
        self.status.configure(text=f"Exported {len(self.entries)} entries to {path}")

    # ---------------------------------------------------------------- demo
    def _seed_demo(self) -> None:
        rows = [
            ("Discord", "Run (HKCU)", "registry", r'"C:\Users\you\AppData\Local\Discord\Update.exe" --processStart Discord.exe', "enabled", True),
            ("OneDrive", "Run (HKCU)", "registry", r'"C:\Program Files\Microsoft OneDrive\OneDrive.exe" /background', "enabled", True),
            ("Spotify", "Run (HKCU)", "registry", r'"C:\Users\you\AppData\Roaming\Spotify\Spotify.exe" --autostart', "disabled", True),
            ("Adobe Updater", "Run (HKLM)", "registry", r'"C:\Program Files\Adobe\Updater\AdobeUpdater.exe" -silent', "enabled", True),
            ("Teams Machine-Wide", "Run (HKLM 32-bit)", "registry", r'"C:\Program Files (x86)\Teams\Update.exe" --processStart', "enabled", False),
            ("Steam", "Run (HKCU)", "registry", r'"C:\Program Files (x86)\Steam\steam.exe" -silent', "enabled", True),
            ("Backup script", "Startup (user)", "folder", r'C:\Users\you\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\backup.lnk', "enabled", True),
            ("nvidia-smi keepalive", "Startup (all users)", "folder", r'C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Startup\nvkeep.cmd', "disabled", True),
            ("\\SyncHealth", "Task Scheduler", "task", r'C:\Program Files\Sync\health.exe --check', "enabled", True),
            ("\\AdobeGCInvoker", "Task Scheduler", "task", r'C:\Program Files (x86)\Common Files\Adobe\GC\invoker.exe', "disabled", True),
            ("AdobeARMservice", "Service (auto)", "service", r'"C:\Program Files (x86)\Common Files\Adobe\ARM\1.0\armsvc.exe"', "enabled", True),
            ("Spooler", "Service (auto)", "service", r'C:\Windows\System32\spoolsv.exe', "enabled", True),
        ]
        self.entries = [
            Entry(id=f"demo:{i}", name=n, source=s, kind=k, command=c, status=st, detail=c, exists=ex)
            for i, (n, s, k, c, st, ex) in enumerate(rows)
        ]
        self.admin = False
        st = summarise(self.entries)
        self.summary.configure(
            text=f"{st['total']} entries  ·  {st['enabled']} enabled  ·  {st['disabled']} disabled"
                 f"  ·  {st['missing']} pointing at a missing file")
        self.admin_lbl.configure(text="standard user")
        self.status.configure(text="Space or the button toggles the selected row. Registry values "
                                   "move to a Disabled subkey - fully reversible.")
        self.render()


def run(demo: bool = False) -> int:
    app = StartupLensApp(demo=demo)
    app.mainloop()
    return 0
