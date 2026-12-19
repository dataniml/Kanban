"""
Kanban Board v2.0
Lightweight desktop Kanban board built with Python and Tkinter:
- Six scrollable columns (Backlog, To do, In progress, Review, Done, Blocked)
- Add, edit (double-click or button), multi-select move (preserving order), and delete tasks
- Project notes tab with unsaved-changes tracking and Undo history (Ctrl+Z)
- UTF-8 atomic JSON persistence (backward compatible with v1.0 board files)
"""

from __future__ import annotations

import json
import os
import secrets
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any


# =============================================================================
# Constants & configuration
# =============================================================================

APP_TITLE = "Kanban Board v2.0"
FILE_TYPES = [("JSON files", "*.json"), ("All files", "*.*")]
STATE_FILE = Path(__file__).resolve().parent / "kanban_last_path.dat"

MAX_UNDO_STEPS = 30

# Ordered column definitions: (display_name, v1_legacy_key, default_move_target)
COLUMNS: list[tuple[str, str, str]] = [
    ("Backlog", "listbox1", "To do"),
    ("To do", "listbox2", "In progress"),
    ("In progress", "listbox3", "Review"),
    ("Review", "listbox4", "Done"),
    ("Done", "listbox5", "Review"),
    ("Blocked", "listbox6", "In progress"),
]

COLUMN_NAMES: list[str] = [name for name, _, _ in COLUMNS]
LEGACY_KEY_MAP: dict[str, str] = {legacy: name for name, legacy, _ in COLUMNS}


# =============================================================================
# Persistence helpers (UTF-8, atomic save, v1/v2 JSON compatibility)
# =============================================================================

def atomic_write_json(target_path: Path, payload: dict[str, Any]) -> None:
    """Write JSON data atomically in UTF-8 via a temporary sibling file."""
    tmp_path = target_path.with_name(
        f".{target_path.name}.{secrets.token_hex(6)}.tmp"
    )
    try:
        serialized = json.dumps(payload, ensure_ascii=False, indent=2)
        with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(serialized)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def parse_board_json(data: Any) -> tuple[dict[str, list[str]], str]:
    """
    Validate and parse a Kanban board JSON object.
    Supports both v2.0 format ({"version": 2, "columns": {...}, "notes": ...})
    and v1.0 legacy format ({"listbox1": [...], ..., "notes": ...}).
    """
    if not isinstance(data, dict):
        raise ValueError("Invalid Kanban file: root JSON element must be an object.")

    columns_data: dict[str, list[str]] = {name: [] for name in COLUMN_NAMES}

    if "columns" in data:
        raw_cols = data["columns"]
        if not isinstance(raw_cols, dict):
            raise ValueError("Invalid Kanban file: 'columns' must be an object.")
        for name in COLUMN_NAMES:
            if name in raw_cols:
                items = raw_cols[name]
                if not isinstance(items, list):
                    raise ValueError(
                        f"Invalid Kanban file: column '{name}' must be a list."
                    )
                columns_data[name] = [str(item) for item in items]
    else:
        found_legacy = any(legacy in data for legacy in LEGACY_KEY_MAP)
        if not found_legacy and "notes" not in data:
            raise ValueError(
                "Unrecognized JSON file: no Kanban columns or notes found."
            )
        for legacy_key, name in LEGACY_KEY_MAP.items():
            if legacy_key in data:
                items = data[legacy_key]
                if not isinstance(items, list):
                    raise ValueError(
                        f"Invalid Kanban file: '{legacy_key}' must be a list."
                    )
                columns_data[name] = [str(item) for item in items]

    raw_notes = data.get("notes", "")
    if raw_notes is None:
        notes_text = ""
    elif isinstance(raw_notes, str):
        notes_text = raw_notes
    else:
        raise ValueError("Invalid Kanban file: 'notes' must be a string.")

    return columns_data, notes_text


def build_board_payload(columns_data: dict[str, list[str]], notes_text: str) -> dict[str, Any]:
    """Build v2.0 JSON payload for saving."""
    return {
        "version": 2,
        "columns": {name: list(columns_data.get(name, [])) for name in COLUMN_NAMES},
        "notes": notes_text,
    }


def save_last_path(filepath: Path) -> None:
    """Persist the last opened/saved file path next to the script."""
    try:
        STATE_FILE.write_text(str(filepath), encoding="utf-8")
    except OSError:
        # Non-fatal if the script directory is read-only
        pass


def load_last_path() -> Path | None:
    """Load the last opened/saved file path if available."""
    try:
        raw = STATE_FILE.read_text(encoding="utf-8").strip()
        return Path(raw) if raw else None
    except OSError:
        return None


def clear_last_path() -> None:
    """Remove the stored last-path file if it exists."""
    try:
        if STATE_FILE.exists():
            STATE_FILE.unlink()
    except OSError:
        pass


# =============================================================================
# Column widget container
# =============================================================================

@dataclass
class ColumnWidgets:
    name: str
    header_var: tk.StringVar
    listbox: tk.Listbox
    target_var: tk.StringVar
    target_combo: ttk.Combobox


# =============================================================================
# Main application
# =============================================================================

class KanbanApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1180x620")
        self.root.minsize(920, 480)

        # In-memory transparent 1x1 icon (no %TEMP% file leak, cross-platform)
        self._icon_img = tk.PhotoImage(width=1, height=1)
        self.root.iconphoto(True, self._icon_img)

        # Application state
        self._current_path: Path | None = None
        self._modified = False
        self._loading = False
        self._undo_stack: list[tuple[dict[str, list[str]], str]] = []
        self._columns: dict[str, ColumnWidgets] = {}
        self._status_var = tk.StringVar(value="New board")

        self._build_menu()
        self._build_ui()
        self._bind_shortcuts()
        self._update_header_counts()
        self._update_title_and_status()

        # Reopen last board if it still exists
        last_path = load_last_path()
        if last_path is not None and last_path.is_file():
            self.open_file(last_path, prompt_discard=False)

    # ------------------------------------------------------------------ UI --

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        self._file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=self._file_menu)
        self._file_menu.add_command(
            label="New Board", accelerator="Ctrl+N", command=self.close_file
        )
        self._file_menu.add_command(
            label="Open...", accelerator="Ctrl+O", command=self.open_file
        )
        self._file_menu.add_separator()
        self._file_menu.add_command(
            label="Save", accelerator="Ctrl+S", command=self.save_file
        )
        self._file_menu.add_command(
            label="Save As...", accelerator="Ctrl+Shift+S", command=self.save_file_as
        )
        self._file_menu.add_command(label="Close Board", command=self.close_file)
        self._file_menu.add_separator()
        self._file_menu.add_command(
            label="Exit", accelerator="Ctrl+Q", command=self._on_closing
        )

        self._edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=self._edit_menu)
        self._edit_menu.add_command(
            label="Undo", accelerator="Ctrl+Z", command=self.undo, state="disabled"
        )

    def _build_ui(self) -> None:
        self._notebook = ttk.Notebook(self.root)
        self._tab_board = ttk.Frame(self._notebook, padding=8)
        self._tab_notes = ttk.Frame(self._notebook, padding=8)
        self._notebook.add(self._tab_board, text="Kanban Board")
        self._notebook.add(self._tab_notes, text="Project Info")
        self._notebook.pack(fill="both", expand=True)

        # Configure 6 equal-width responsive columns
        self._tab_board.rowconfigure(0, weight=1)
        for col_idx, (col_name, _, default_target) in enumerate(COLUMNS):
            self._tab_board.columnconfigure(col_idx, weight=1, uniform="kanban_col")
            self._build_column(col_idx, col_name, default_target)

        # Notes tab (multiline Text + vertical scrollbar)
        self._tab_notes.rowconfigure(0, weight=1)
        self._tab_notes.columnconfigure(0, weight=1)
        self._notes = tk.Text(self._tab_notes, wrap="word", undo=True)
        notes_scroll = ttk.Scrollbar(
            self._tab_notes, orient="vertical", command=self._notes.yview
        )
        self._notes.configure(yscrollcommand=notes_scroll.set)
        self._notes.grid(row=0, column=0, sticky="nsew")
        notes_scroll.grid(row=0, column=1, sticky="ns")
        self._notes.bind("<<Modified>>", self._on_notes_modified)

        # Status bar
        status_bar = ttk.Label(
            self.root,
            textvariable=self._status_var,
            relief="sunken",
            anchor="w",
            padding=(8, 3),
        )
        status_bar.pack(side="bottom", fill="x")

    def _build_column(
        self, col_idx: int, col_name: str, default_target: str
    ) -> None:
        outer = ttk.Frame(self._tab_board, padding=4)
        outer.grid(row=0, column=col_idx, sticky="nsew")
        outer.rowconfigure(1, weight=1)
        outer.columnconfigure(0, weight=1)

        header_var = tk.StringVar(value=f"{col_name} (0)")
        ttk.Label(
            outer,
            textvariable=header_var,
            font=("Segoe UI", 11, "bold"),
            anchor="center",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 6))

        # Scrollable Listbox container
        list_frame = ttk.Frame(outer)
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        listbox = tk.Listbox(
            list_frame,
            selectmode="extended",
            activestyle="dotbox",
            exportselection=False,
        )
        scroll_y = ttk.Scrollbar(list_frame, orient="vertical", command=listbox.yview)
        scroll_x = ttk.Scrollbar(list_frame, orient="horizontal", command=listbox.xview)
        listbox.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        listbox.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        listbox.bind("<Delete>", lambda _e, name=col_name: self.delete_tasks(name))
        listbox.bind("<Double-Button-1>", lambda _e, name=col_name: self.edit_task(name))

        # Action controls (fixed below listbox — never pushed off-screen)
        controls = ttk.Frame(outer, padding=(0, 6, 0, 0))
        controls.grid(row=2, column=0, sticky="ew")
        controls.columnconfigure(0, weight=1)
        controls.columnconfigure(1, weight=1)

        ttk.Button(
            controls, text="Add", command=lambda name=col_name: self.add_task(name)
        ).grid(row=0, column=0, sticky="ew", padx=(0, 2), pady=(0, 4))
        ttk.Button(
            controls, text="Edit", command=lambda name=col_name: self.edit_task(name)
        ).grid(row=0, column=1, sticky="ew", padx=(2, 0), pady=(0, 4))

        other_columns = [c for c in COLUMN_NAMES if c != col_name]
        target_var = tk.StringVar(
            value=default_target if default_target in other_columns else other_columns[0]
        )
        target_combo = ttk.Combobox(
            controls,
            textvariable=target_var,
            values=other_columns,
            state="readonly",
            width=12,
        )
        target_combo.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 4))

        ttk.Button(
            controls, text="Move", command=lambda name=col_name: self.move_tasks(name)
        ).grid(row=2, column=0, sticky="ew", padx=(0, 2))
        ttk.Button(
            controls,
            text="Delete",
            command=lambda name=col_name: self.delete_tasks(name),
        ).grid(row=2, column=1, sticky="ew", padx=(2, 0))

        self._columns[col_name] = ColumnWidgets(
            name=col_name,
            header_var=header_var,
            listbox=listbox,
            target_var=target_var,
            target_combo=target_combo,
        )

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-n>", lambda _e: self.close_file())
        self.root.bind("<Control-o>", lambda _e: self.open_file())
        self.root.bind("<Control-s>", lambda _e: self.save_file())
        self.root.bind("<Control-S>", lambda _e: self.save_file_as())
        self.root.bind("<Control-z>", self._on_ctrl_z)
        self.root.bind("<Control-q>", lambda _e: self._on_closing())
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _on_ctrl_z(self, _event: tk.Event) -> str | None:
        # Let tk.Text handle its own native undo when focused in the Notes tab
        if self.root.focus_get() is self._notes:
            return None
        self.undo()
        return "break"

    # ------------------------------------------------------- State & Undo --

    def _snapshot(self) -> tuple[dict[str, list[str]], str]:
        cols = {
            name: list(widget.listbox.get(0, tk.END))
            for name, widget in self._columns.items()
        }
        notes_text = self._notes.get("1.0", "end-1c")
        return cols, notes_text

    def _apply_snapshot(
        self, columns_data: dict[str, list[str]], notes_text: str
    ) -> None:
        self._loading = True
        try:
            for name, widget in self._columns.items():
                widget.listbox.delete(0, tk.END)
                for item in columns_data.get(name, []):
                    widget.listbox.insert(tk.END, item)
            self._notes.delete("1.0", tk.END)
            self._notes.insert("1.0", notes_text)
            self._notes.edit_modified(False)
        finally:
            self._loading = False
        self._update_header_counts()

    def _push_undo(self) -> None:
        self._undo_stack.append(self._snapshot())
        if len(self._undo_stack) > MAX_UNDO_STEPS:
            self._undo_stack.pop(0)
        self._edit_menu.entryconfig("Undo", state="normal")

    def undo(self) -> None:
        if not self._undo_stack:
            return
        columns_data, notes_text = self._undo_stack.pop()
        self._apply_snapshot(columns_data, notes_text)
        self._edit_menu.entryconfig(
            "Undo", state="normal" if self._undo_stack else "disabled"
        )
        self._mark_modified(True)
        self._update_title_and_status("Undid last board action")

    def _update_header_counts(self) -> None:
        for name, widget in self._columns.items():
            count = widget.listbox.size()
            widget.header_var.set(f"{name} ({count})")

    def _total_task_count(self) -> int:
        return sum(widget.listbox.size() for widget in self._columns.values())

    def _mark_modified(self, flag: bool = True) -> None:
        if self._loading:
            return
        self._modified = flag
        self._update_title_and_status()

    def _on_notes_modified(self, _event: tk.Event) -> None:
        if self._notes.edit_modified():
            if not self._loading:
                self._mark_modified(True)
            self._notes.edit_modified(False)

    def _update_title_and_status(self, message: str | None = None) -> None:
        name = self._current_path.name if self._current_path else "Untitled Board"
        star = "*" if self._modified else ""
        self.root.title(f"{name}{star} — {APP_TITLE}")

        total = self._total_task_count()
        state_txt = "Unsaved changes" if self._modified else "Saved"
        if self._current_path is None and not self._modified:
            state_txt = "New"

        status = f"{name}{star} | Tasks: {total} | {state_txt}"
        if message:
            status = f"{status} | {message}"
        self._status_var.set(status)

    def _confirm_discard_changes(self) -> bool:
        if not self._modified:
            return True
        return messagebox.askyesno(
            "Unsaved Changes",
            "You have unsaved changes. Do you want to discard them?",
            parent=self.root,
        )

    # ------------------------------------------------------- Task actions --

    def add_task(self, column_name: str) -> None:
        text = simpledialog.askstring(
            f"Add Task — {column_name}",
            "Enter task description:",
            parent=self.root,
        )
        if text is None:
            return
        text = text.strip()
        if not text:
            return

        self._push_undo()
        widget = self._columns[column_name]
        widget.listbox.insert(tk.END, text)
        widget.listbox.see(tk.END)
        self._update_header_counts()
        self._mark_modified(True)

    def edit_task(self, column_name: str) -> None:
        widget = self._columns[column_name]
        selected = widget.listbox.curselection()
        if not selected:
            return
        index = selected[0]
        current_text = widget.listbox.get(index)

        updated = simpledialog.askstring(
            f"Edit Task — {column_name}",
            "Update task description:",
            initialvalue=current_text,
            parent=self.root,
        )
        if updated is None:
            return
        updated = updated.strip()
        if not updated or updated == current_text:
            return

        self._push_undo()
        widget.listbox.delete(index)
        widget.listbox.insert(index, updated)
        widget.listbox.selection_set(index)
        self._mark_modified(True)

    def delete_tasks(self, column_name: str) -> None:
        widget = self._columns[column_name]
        selected = widget.listbox.curselection()
        if not selected:
            return

        self._push_undo()
        for index in reversed(selected):
            widget.listbox.delete(index)
        self._update_header_counts()
        self._mark_modified(True)

    def move_tasks(self, source_name: str) -> None:
        source_widget = self._columns[source_name]
        selected = source_widget.listbox.curselection()
        if not selected:
            return

        target_name = source_widget.target_var.get()
        if target_name not in self._columns or target_name == source_name:
            return
        target_widget = self._columns[target_name]

        self._push_undo()
        # Preserve original order when inserting into target, then delete in reverse
        items_in_order = [source_widget.listbox.get(i) for i in selected]
        for item in items_in_order:
            target_widget.listbox.insert(tk.END, item)
        for i in reversed(selected):
            source_widget.listbox.delete(i)

        target_widget.listbox.see(tk.END)
        self._update_header_counts()
        self._mark_modified(True)

    # -------------------------------------------------------- File actions --

    def open_file(
        self, filepath: Path | str | None = None, prompt_discard: bool = True
    ) -> None:
        if prompt_discard and not self._confirm_discard_changes():
            return

        if filepath is None:
            chosen = filedialog.askopenfilename(
                title="Open Kanban Board",
                filetypes=FILE_TYPES,
                parent=self.root,
            )
            if not chosen:
                return
            target = Path(chosen)
        else:
            target = Path(filepath)

        try:
            raw_text = target.read_text(encoding="utf-8")
            raw_data = json.loads(raw_text)
            columns_data, notes_text = parse_board_json(raw_data)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            messagebox.showerror(
                "Open Error", f"Failed to open board:\n{exc}", parent=self.root
            )
            return

        self._apply_snapshot(columns_data, notes_text)
        self._undo_stack.clear()
        self._edit_menu.entryconfig("Undo", state="disabled")
        self._current_path = target
        self._modified = False
        save_last_path(target)
        self._update_title_and_status("Loaded")

    def save_file(self) -> None:
        if self._current_path is None:
            self.save_file_as()
            return
        self._write_board(self._current_path)

    def save_file_as(self) -> None:
        chosen = filedialog.asksaveasfilename(
            title="Save Kanban Board As",
            defaultextension=".json",
            filetypes=FILE_TYPES,
            initialfile=self._current_path.name if self._current_path else "kanban_board.json",
            parent=self.root,
        )
        if not chosen:
            return

        target = Path(chosen)
        if self._write_board(target):
            self._current_path = target
            save_last_path(target)
            self._update_title_and_status("Saved")

    def _write_board(self, target: Path) -> bool:
        columns_data, notes_text = self._snapshot()
        payload = build_board_payload(columns_data, notes_text)
        try:
            atomic_write_json(target, payload)
        except OSError as exc:
            messagebox.showerror(
                "Save Error", f"Failed to save board:\n{exc}", parent=self.root
            )
            return False

        self._modified = False
        self._update_title_and_status("Saved")
        return True

    def close_file(self) -> None:
        if not self._confirm_discard_changes():
            return

        empty_cols = {name: [] for name in COLUMN_NAMES}
        self._apply_snapshot(empty_cols, "")
        self._undo_stack.clear()
        self._edit_menu.entryconfig("Undo", state="disabled")
        self._current_path = None
        self._modified = False
        clear_last_path()
        self._update_title_and_status("Board cleared")

    def _on_closing(self) -> None:
        if not self._confirm_discard_changes():
            return
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    KanbanApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
