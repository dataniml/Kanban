# Kanban Board v2.0

Kanban Board is a lightweight desktop task-management application built with Python and Tkinter using only the Python standard library. Version 2.0 replaces the v1.0 prototype with a responsive class-based layout (`KanbanApp`), scrollable columns, inline task editing, order-preserving multi-select moves, undo history, and atomic UTF-8 JSON persistence that stays backward compatible with v1.0 board files.

## Features

### Board & Columns
* **Six responsive columns:** `Backlog`, `To do`, `In progress`, `Review`, `Done`, and `Blocked`, each displaying a live task count in its header (for example, `Backlog (3)`).
* **Scrollable lists:** Every column has both vertical and horizontal scrollbars so long task lists and long task descriptions never push controls off-screen or clip text.
* **Project Info tab:** Dedicated multiline notes tab with word wrapping, vertical scrollbar, and native `tk.Text` undo support.
* **Status bar:** Displays the active filename (`*` when modified), total task count, save state (`New`, `Saved`, or `Unsaved changes`), and brief action messages.

### Task Management
* **`Add`:** Opens a dialog to append a new task to the column (strips leading/trailing whitespace and ignores empty input).
* **`Edit` (or double-click):** Updates the selected task in place via a pre-filled dialog.
* **`Move`:** Moves one or more selected tasks to the column chosen in the dropdown **while preserving their original order**. Uses `extended` selection mode (`Ctrl`/`Shift`-click for multi-select).
* **`Delete` (or `Delete` key):** Removes all selected tasks from the column.
* **`Undo` (`Ctrl+Z`):** Keeps up to 30 board history states. When focus is inside the **`Project Info`** notes tab, `Ctrl+Z` uses the text editor's own native undo instead.

### Persistence & Safety
* **Atomic UTF-8 JSON saving:** Writes boards via a temporary sibling file (`os.fsync` + `os.replace`) to prevent file corruption on interrupted saves.
* **v1.0 backward compatibility:** Saves in the v2.0 format (`{"version": 2, "columns": {...}, "notes": "..."}`) and seamlessly opens legacy v1.0 files (`listbox1`–`listbox6`).
* **Input validation:** Rejects non-object JSON files or invalid field types before modifying the currently open board.
* **Remembered last file:** Stores the last opened/saved path in `kanban_last_path.dat` next to the script and automatically reopens it on startup if it still exists.
* **Unsaved-changes protection:** Prompts for confirmation before discarding changes on **`New Board`**, **`Open...`**, **`Close Board`**, or **`Exit`**.

## How to Use

1. Run `Kanban_v2.py`.
2. Start adding tasks on the **`Kanban Board`** tab using each column's **`Add`** button.
3. Double-click a task (or select it and click **`Edit`**) to modify its text.
4. Select one or more tasks (`Ctrl`/`Shift`-click), pick a destination column from the dropdown below the list, and click **`Move`** (or press **`Delete`** / click **`Delete`** to remove them).
5. Use the **`Project Info`** tab for free-form project notes.
6. Save your board with **`File` -> `Save`** (`Ctrl+S`) or **`Save As...`** (`Ctrl+Shift+S`). The file path is remembered so the board reopens automatically next time.

## Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+N` | New / clear board |
| `Ctrl+O` | Open JSON board file |
| `Ctrl+S` | Save board |
| `Ctrl+Shift+S` | Save board as a new file |
| `Ctrl+Z` | Undo last board action (or native text undo in `Project Info`) |
| `Ctrl+Q` | Exit (prompts if unsaved changes exist) |
| `Delete` | Delete selected tasks in the focused column |
| Double-click | Edit selected task |

## Changes from v1.0

* Refactored duplicated `listbox1..6`/`combo1..6` variables, empty spacer grid columns, and `globals()` lookups into `KanbanApp` and `ColumnWidgets`.
* Replaced fixed window sizing (`850x500`) and auto-growing listbox heights with a resizable window (`1180x620`, minimum `920x480`) and per-column vertical/horizontal scrollbars.
* Widened move-target dropdowns so `"In progress"` displays without truncation, added live task counts to column headers, and updated default move targets (`Done` → `Review`, `Blocked` → `In progress`).
* Fixed `move_tasks()` reversing the order of multi-selected tasks when inserting them into the target column.
* Added inline task editing (`Edit` / double-click), whitespace trimming on add/edit, `extended` multi-selection, a 30-step undo stack, and unsaved-changes tracking across both tasks and notes (`"end-1c"`).
* Kept the active file path in memory (`_current_path`) instead of re-reading `path.dat` on every save, anchored `kanban_last_path.dat` to the script directory, added explicit `utf-8` encoding and atomic writes, removed the bare `except:` on save, and fixed the `*.json` file filter in the Save As dialog.
* Added JSON schema validation on open while preserving backward compatibility with v1.0 (`listbox1`–`listbox6`) board files.
* Replaced `command=quit` with `root.destroy()` and replaced the leaked `tempfile.mkstemp()` icon and Windows-only `iconbitmap()` call with an in-memory transparent `PhotoImage`.

## Notes & Limitations

* **No drag-and-drop:** Tasks are moved using the destination dropdown and **`Move`** button rather than dragging cards between columns.
* **Single-line cards:** Each task is a single-line entry inside a `tk.Listbox`; longer details belong in the **`Project Info`** tab.
* **Last-path file location:** `kanban_last_path.dat` is stored next to the script. If the script directory is read-only, saving/loading boards still works normally, though the last path won't be remembered between sessions.

## Requirements & Installation

* **Python 3.10+** (standard library only — includes `tkinter` on standard Windows installs)

No third-party packages are required.

Run the application:

```bash
python Kanban_v2.py
```

*(On Windows, you can rename the file extension to `.pyw` if you prefer launching it without a console window.)*

**© Data Animal 2025**
