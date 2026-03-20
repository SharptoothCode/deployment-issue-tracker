"""
Deployment Issue Tracker
Version: 1.1.2
Released: 2026-02-05

Dynamark Media
https://dynamarkmedia.com

Run:
  python tracker.py
"""

from __future__ import annotations

import datetime as dt
import os
import tkinter as tk
import webbrowser
from dataclasses import dataclass
from tkinter import filedialog, messagebox
from tkinter import ttk
from typing import List, Optional, Tuple


APP_TITLE = "Deployment Issue Tracker"
DEFAULT_ISSUES_FILE = "deployment.issues"

TABLE_HEADER_NEW = ["id", "timestamp", "fixed", "checked", "bookmark", "description", "notes"]


def now_timestamp() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def bool_from_text(s: str) -> bool:
    return (s or "").strip().lower() in {"yes", "y", "true", "1", "checked", "☑", "x"}


def bool_to_yesno(v: bool) -> str:
    return "yes" if v else "no"


def next_issue_id(issues: List["Issue"]) -> str:
    max_id = 0
    for it in issues:
        try:
            max_id = max(max_id, int(it.issue_id))
        except Exception:
            pass
    return f"{max_id + 1:03d}"


def parse_entry_text(text: str) -> Tuple[str, str]:
    s = text.strip()
    if not s:
        return "", ""

    if s.startswith('"'):
        end = s.find('"', 1)
        if end == -1:
            return s, ""
        desc = s[1:end].strip()
        rest = s[end + 1 :].lstrip()
        if rest.startswith(";"):
            return desc, rest[1:].strip()
        return desc, ""

    if ";" in s:
        d, n = s.split(";", 1)
        return d.strip(), n.strip()

    return s, ""


@dataclass
class Issue:
    issue_id: str
    timestamp: str
    description: str
    fixed: bool = False
    checked: bool = False
    bookmark: bool = False
    notes: str = ""


class MarkdownStore:
    @staticmethod
    def parse_markdown_table(text: str) -> Tuple[List[Issue], bool]:
        lines = text.splitlines()
        header_idx = -1

        for i, ln in enumerate(lines):
            if "|" in ln and "timestamp" in ln.lower():
                header_idx = i
                break

        if header_idx == -1:
            return [], False

        headers = [h.strip().lower() for h in lines[header_idx].strip("|").split("|")]
        col = {name: idx for idx, name in enumerate(headers)}

        issues: List[Issue] = []
        upgraded = False

        for ln in lines[header_idx + 2 :]:
            if "|" not in ln:
                continue
            parts = [p.strip() for p in ln.strip("|").split("|")]

            def get(name, default=""):
                idx = col.get(name)
                return parts[idx] if idx is not None and idx < len(parts) else default

            issue_id = get("id", "")
            if not issue_id:
                upgraded = True

            issues.append(
                Issue(
                    issue_id=issue_id,
                    timestamp=get("timestamp", now_timestamp()),
                    fixed=bool_from_text(get("fixed")),
                    checked=bool_from_text(get("checked")),
                    bookmark=bool_from_text(get("bookmark")),
                    description=get("description"),
                    notes=get("notes"),
                )
            )

        if any(not it.issue_id for it in issues):
            for i, it in enumerate(issues, start=1):
                it.issue_id = f"{i:03d}"

        return issues, upgraded

    @staticmethod
    def serialize_markdown(issues: List[Issue]) -> str:
        header = "# Deployment Issues\n\n"
        table = [
            " | ".join(TABLE_HEADER_NEW),
            " | ".join(["---"] * len(TABLE_HEADER_NEW)),
        ]

        for it in issues:
            table.append(
                " | ".join(
                    [
                        it.issue_id,
                        it.timestamp,
                        bool_to_yesno(it.fixed),
                        bool_to_yesno(it.checked),
                        bool_to_yesno(it.bookmark),
                        it.description.replace("|", "/"),
                        it.notes.replace("|", "/"),
                    ]
                )
            )

        return header + "\n".join(table) + "\n"


class EditDialog(tk.Toplevel):
    def __init__(self, parent, title, initial):
        super().__init__(parent)
        self.title(title)
        self.result = None

        txt = tk.Text(self, wrap="word", height=10, width=70)
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        txt.insert("1.0", initial)
        txt.focus_set()

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(btns, text="OK", command=lambda: self._ok(txt)).pack(side="right", padx=6)
        ttk.Button(btns, text="Cancel", command=self._cancel).pack(side="right")

        self.transient(parent)
        self.grab_set()
        self.wait_window()

    def _ok(self, txt):
        self.result = txt.get("1.0", "end").rstrip("\n")
        self.destroy()

    def _cancel(self):
        self.destroy()


class IssueTrackerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1200x650")

        self.issues: List[Issue] = []
        self.file_path: Optional[str] = None
        self.dirty = False

        self.filter_var = tk.StringVar(value="all")
        self.status_var = tk.StringVar(value="")
        self._status_after_id = None

        self._setup_styles()
        self._build_menu()
        self._build_ui()
        self._bind_events()

        self._auto_open_default()
        self._refresh_table()
        self._update_status()

    # ---------- STATUS ----------
    def _update_status(self):
        name = os.path.basename(self.file_path) if self.file_path else "No file"
        state = "modified" if self.dirty else "saved"
        self.status_var.set(f"{name}   {state}")

    def _show_action_status(self, message: str, timeout_ms: int = 2500):
        if self._status_after_id:
            self.after_cancel(self._status_after_id)
            self._status_after_id = None

        self.status_var.set(message)

        def restore():
            self._status_after_id = None
            self._update_status()

        self._status_after_id = self.after(timeout_ms, restore)

    # ---------- STYLES ----------
    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("default")

        style.configure(
            "Treeview",
            rowheight=30,
            background="#252526",
            fieldbackground="#252526",
            foreground="#f0f0f0",
        )
        style.configure(
            "Treeview.Heading",
            background="#333333",
            foreground="#ffffff",
        )
        style.map(
            "Treeview",
            background=[("selected", "#094771")],
            foreground=[("selected", "#ffffff")],
        )

    # ---------- MENU ----------
    def _build_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open", command=self.on_open)
        file_menu.add_command(label="Save", command=self.on_save)
        file_menu.add_command(label="Save As", command=self.on_save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.config(menu=menubar)

    def show_about(self):
        win = tk.Toplevel(self)
        win.title("About")

        lbl = ttk.Label(
            win,
            text="Deployment Issue Tracker\n\n© Dynamark Media\nhttps://dynamarkmedia.com",
            justify="center",
            padding=20,
            cursor="hand2",
        )
        lbl.pack()
        lbl.bind("<Button-1>", lambda e: webbrowser.open("https://dynamarkmedia.com"))

    # ---------- UI ----------
    def _build_ui(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        self.new_issue_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.new_issue_var).pack(side="left", fill="x", expand=True)
        ttk.Button(top, text="Add", command=self.on_add_issue).pack(side="left", padx=8)

        ttk.Label(
            top,
            text='Use ";" to add notes — or "quoted description";notes',
            foreground="#aaaaaa",
        ).pack(side="left", padx=12)

        mid = ttk.Frame(self, padding=(10, 0, 10, 10))
        mid.pack(fill="both", expand=True)

        cols = ("id", "timestamp", "description", "fixed", "checked", "bookmark", "notes")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings")

        self.tree.heading("id", text="ID")
        self.tree.heading("timestamp", text="Timestamp")
        self.tree.heading("description", text="Description")
        self.tree.heading("fixed", text="F")
        self.tree.heading("checked", text="C")
        self.tree.heading("bookmark", text="★")
        self.tree.heading("notes", text="Notes")

        self.tree.column("id", width=60, anchor="center")
        self.tree.column("timestamp", width=150)
        self.tree.column("fixed", width=40, anchor="center")
        self.tree.column("checked", width=40, anchor="center")
        self.tree.column("bookmark", width=40, anchor="center")
        self.tree.column("description", width=420)
        self.tree.column("notes", width=300)

        vsb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        mid.grid_rowconfigure(0, weight=1)
        mid.grid_columnconfigure(0, weight=1)

        bottom = ttk.Frame(self, padding=10)
        bottom.pack(fill="x")

        ttk.Label(bottom, text="Filter").pack(side="left")

        for text, val in [
            ("All", "all"),
            ("Unaddressed", "unaddressed"),
            ("Fixed Needs Check", "fixed_needs_check"),
            ("Checked", "checked"),
            ("Bookmarked", "bookmark"),
        ]:
            ttk.Radiobutton(
                bottom, text=text, value=val, variable=self.filter_var, command=self._refresh_table
            ).pack(side="left", padx=6)

        ttk.Button(bottom, text="Copy Summary", command=self.copy_summary).pack(side="right", padx=6)
        ttk.Button(bottom, text="Copy Detailed", command=self.copy_detailed).pack(side="right", padx=6)

        ttk.Label(bottom, textvariable=self.status_var).pack(side="right", padx=12)

    # ---------- EVENTS ----------
    def _bind_events(self):
        self.tree.bind("<Button-1>", self.on_tree_click)
        self.tree.bind("<Double-1>", self.on_tree_double_click)
        self.bind("<Return>", lambda e: self.on_add_issue())

    # ---------- TABLE ----------
    def _passes_filter(self, it: Issue) -> bool:
        f = self.filter_var.get()
        if f == "all":
            return True
        if f == "bookmark":
            return it.bookmark
        if f == "checked":
            return it.checked
        if f == "fixed_needs_check":
            return it.fixed and not it.checked
        if f == "unaddressed":
            return not it.fixed and not it.checked
        return True

    def _refresh_table(self):
        self.tree.delete(*self.tree.get_children())

        visible = [it for it in self.issues if self._passes_filter(it)]

        for idx, it in enumerate(visible):
            iid = self.issues.index(it)
            bg = "#2d2d30" if idx % 2 else "#252526"
            fg = "#f0f0f0"
            if it.checked and not it.bookmark:
                fg = "#9a9a9a"

            self.tree.insert(
                "",
                "end",
                iid=str(iid),
                values=(
                    it.issue_id,
                    it.timestamp,
                    it.description,
                    "■" if it.fixed else "",
                    "■" if it.checked else "",
                    "■" if it.bookmark else "",
                    it.notes,
                ),
                tags=(str(iid),),
            )
            self.tree.tag_configure(str(iid), background=bg, foreground=fg)

    # ---------- ACTIONS ----------
    def on_add_issue(self):
        raw = self.new_issue_var.get().strip()
        if not raw:
            return

        desc, notes = parse_entry_text(raw)

        self.issues.append(
            Issue(
                issue_id=next_issue_id(self.issues),
                timestamp=now_timestamp(),
                description=desc,
                notes=notes,
            )
        )
        self.new_issue_var.set("")
        self.dirty = True
        self._refresh_table()
        self._update_status()

    def on_tree_click(self, event):
        row = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if not row:
            return

        it = self.issues[int(row)]
        message = None

        if col == "#4":
            it.fixed = not it.fixed
            message = f"Issue {it.issue_id} {'marked' if it.fixed else 'unmarked'} FIXED"
        elif col == "#5":
            it.checked = not it.checked
            message = f"Issue {it.issue_id} {'marked' if it.checked else 'unmarked'} CHECKED"
        elif col == "#6":
            it.bookmark = not it.bookmark
            message = f"Issue {it.issue_id} {'bookmarked' if it.bookmark else 'unbookmarked'}"
        else:
            return

        self.dirty = True
        self._show_action_status(message)
        self._refresh_table()

    def on_tree_double_click(self, event):
        row = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if not row:
            return

        it = self.issues[int(row)]

        if col == "#3":
            dlg = EditDialog(self, "Edit Description", it.description)
            if dlg.result is not None:
                it.description = dlg.result
        elif col == "#7":
            dlg = EditDialog(self, "Edit Notes", it.notes)
            if dlg.result is not None:
                it.notes = dlg.result
        else:
            return

        self.dirty = True
        self._refresh_table()
        self._update_status()

    # ---------- CLIPBOARD ----------
    def _visible_issues(self):
        return [it for it in self.issues if self._passes_filter(it)]

    def copy_summary(self):
        self._copy("\n".join(f"{it.issue_id} – {it.description}" for it in self._visible_issues()))

    def copy_detailed(self):
        out = []
        for it in self._visible_issues():
            block = f"{it.issue_id} – {it.description}"
            if it.notes:
                block += f"\n    {it.notes}"
            out.append(block)
        self._copy("\n\n".join(out))

    def _copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()

    # ---------- FILE ----------
    def _auto_open_default(self):
        if os.path.exists(DEFAULT_ISSUES_FILE):
            with open(DEFAULT_ISSUES_FILE, "r", encoding="utf-8") as f:
                self.issues, _ = MarkdownStore.parse_markdown_table(f.read())
                self.file_path = DEFAULT_ISSUES_FILE

    def on_open(self):
        path = filedialog.askopenfilename(filetypes=[("Issue files", "*.issues")])
        if not path:
            return
        with open(path, "r", encoding="utf-8") as f:
            self.issues, _ = MarkdownStore.parse_markdown_table(f.read())
        self.file_path = path
        self.dirty = False
        self._refresh_table()
        self._update_status()

    def on_save(self):
        if not self.file_path:
            self.on_save_as()
            return
        with open(self.file_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(MarkdownStore.serialize_markdown(self.issues))
        self.dirty = False
        self._update_status()

    def on_save_as(self):
        path = filedialog.asksaveasfilename(defaultextension=".issues")
        if not path:
            return
        self.file_path = path
        self.on_save()


def main():
    IssueTrackerApp().mainloop()


if __name__ == "__main__":
    main()