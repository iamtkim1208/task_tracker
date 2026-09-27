"""CustomTkinter GUI for the homework todo application.

The application keeps the original persistence format used by the CLI:

[
  {
    "name": "Assignment name",
    "due date": 3,
    "subject": "Subject",
    "points": 10,
    "completed?": false
  }
]

Run with:

    python gui.py

The original source supplied with the specification was duplicated and did
not exist as a file in the workspace.  This module keeps its data keys,
``homework.json`` filename, integer due dates/points, and ``make_list`` /
``load_hw`` helpers while putting the user interface in a separate file.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Final

try:
    import customtkinter as ctk
    import tkinter as tk
    from tkinter import messagebox
except ImportError:  # Allows syntax checks on systems without Tk installed.
    ctk = None  # type: ignore[assignment]
    tk = None  # type: ignore[assignment]
    messagebox = None  # type: ignore[assignment]


HOMEWORK_FILE: Final[Path] = Path("homework.json")
ACCENT_COLOR: Final[str] = "#2563EB"
ACCENT_HOVER_COLOR: Final[str] = "#1D4ED8"
SUCCESS_COLOR: Final[str] = "#22C55E"
ERROR_COLOR: Final[str] = "#F87171"
MUTED_COLOR: Final[str] = "#94A3B8"
FONT_FAMILY: Final[str] = "Space Mono"

Task = dict[str, Any]


def make_list() -> None:
    """Print the calendar grid used by the original CLI implementation."""

    x = 1
    calender: list[list[str]] = []
    for i in range(15):
        row: list[str] = []
        for j in range(21):
            # Keep the original calendar logic unchanged, including its
            # truthy ``or 16 or 19`` condition.
            if j == 1 or j == 4 or j == 7 or j == 10 or j == 13 or 16 or 19:
                if (
                    i == 1
                    or i == 4
                    or i == 7
                    or i == 10
                    or i == 13
                    or i == 16
                    or i == 19
                    or i == 22
                ):
                    if len(str(x)) == 1:
                        row.append(f"{x:02d}")
                    else:
                        row.append(str(x))
                    x += 1
                else:
                    row.append("⬜")
            else:
                row.append("⬜")
        calender.append(row)

    for i in range(10):
        print("".join(calender[i]))


def load_hw(filename: str | os.PathLike[str] = HOMEWORK_FILE) -> list[Task]:
    """Load homework from the original JSON file, or return an empty list."""

    path = Path(filename)
    if path.exists():
        with path.open("r", encoding="utf-8") as file:
            loaded = json.load(file)
        if not isinstance(loaded, list):
            raise ValueError("homework.json must contain a list of tasks.")
        return loaded
    return []


def save_hw(
    homework: list[Task],
    filename: str | os.PathLike[str] = HOMEWORK_FILE,
) -> None:
    """Save homework using the original JSON list format."""

    with Path(filename).open("w", encoding="utf-8") as file:
        json.dump(homework, file, indent=2)


class TodoService:
    """Small persistence and data-model layer used by the GUI."""

    def __init__(self, filename: str | os.PathLike[str] = HOMEWORK_FILE) -> None:
        self.filename = Path(filename)

    def load(self) -> list[Task]:
        """Return the persisted tasks without changing their data shape."""

        return load_hw(self.filename)

    def save(self, tasks: list[Task]) -> None:
        """Persist all tasks immediately after a mutation."""

        save_hw(tasks, self.filename)

    @staticmethod
    def create_task(
        name: str,
        due_date: int,
        subject: str,
        points: int,
    ) -> Task:
        """Create a task using the same keys as the original CLI."""

        return {
            "name": name,
            "due date": due_date,
            "subject": subject,
            "points": points,
            "completed?": False,
        }

    @staticmethod
    def add_task(
        tasks: list[Task],
        name: str,
        due_date: int,
        subject: str,
        points: int,
    ) -> Task:
        """Append a task to the in-memory list and return it."""

        task = TodoService.create_task(name, due_date, subject, points)
        tasks.append(task)
        return task

    @staticmethod
    def update_task(
        task: Task,
        name: str,
        due_date: int,
        subject: str,
        points: int,
    ) -> None:
        """Update editable fields while retaining the original data keys."""

        task.update(
            {
                "name": name,
                "due date": due_date,
                "subject": subject,
                "points": points,
            }
        )

    @staticmethod
    def toggle_task(task: Task) -> None:
        """Toggle the original ``completed?`` boolean field."""

        task["completed?"] = not bool(task.get("completed?", False))

    @staticmethod
    def delete_task(tasks: list[Task], task: Task) -> None:
        """Delete the selected task."""

        tasks.remove(task)

    @staticmethod
    def clear_completed(tasks: list[Task]) -> int:
        """Remove all completed tasks and return the number removed."""

        before = len(tasks)
        tasks[:] = [task for task in tasks if not task.get("completed?", False)]
        return before - len(tasks)


_CTK_BASE = ctk.CTk if ctk is not None else object


class TodoApp(_CTK_BASE):
    """Single-window todo application matching the supplied wireframe."""

    def __init__(
        self,
        service: TodoService | None = None,
    ) -> None:
        if ctk is None or tk is None:
            raise RuntimeError(
                "CustomTkinter and Tkinter are required. "
                "Install customtkinter and a Tk runtime, then run python gui.py."
            )

        super().__init__()
        self.service = service or TodoService()
        self.tasks: list[Task] = []
        self.selected_task: Task | None = None
        self._row_widgets: dict[int, Any] = {}
        self._drag_task: Task | None = None
        self._dragging = False
        self._status_after_id: str | None = None

        self._font = ctk.CTkFont(family=FONT_FAMILY, size=14)
        self._small_font = ctk.CTkFont(family=FONT_FAMILY, size=12)
        self._heading_font = ctk.CTkFont(
            family=FONT_FAMILY,
            size=27,
            weight="bold",
        )
        self._bold_font = ctk.CTkFont(
            family=FONT_FAMILY,
            size=14,
            weight="bold",
        )

        self.title("Task Tracker")
        self.geometry("1920x1080")
        self.minsize(800, 500)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        self.filter_var = tk.StringVar(value="All")
        self._build_menu()
        self._build_header()
        self._build_add_form()
        self._build_filter_bar()
        self._build_task_list()
        self._build_status_bar()
        self._bind_shortcuts()

        try:
            self.tasks = self.service.load()
        except (OSError, ValueError, json.JSONDecodeError) as error:
            self._set_status(f"Could not load homework.json: {error}", error=True)
            self.after(
                100,
                lambda: messagebox.showerror(
                    "Load error",
                    f"Could not load homework.json:\n{error}",
                    parent=self,
                ),
            )

        self._refresh_list()

    def _build_menu(self) -> None:
        """Create File, Edit, View, and Help menus."""

        menu = tk.Menu(self, tearoff=False)

        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(
            label="New task",
            command=self._focus_new_task,
            accelerator="Ctrl+N",
        )
        file_menu.add_command(label="Save", command=self._save_tasks)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menu.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(menu, tearoff=False)
        edit_menu.add_command(
            label="Edit selected",
            command=self._edit_selected,
            accelerator="F2",
        )
        edit_menu.add_command(
            label="Delete selected",
            command=self._delete_selected,
            accelerator="Delete",
        )
        edit_menu.add_command(
            label="Clear completed",
            command=self._clear_completed,
            accelerator="Ctrl+Shift+D",
        )
        menu.add_cascade(label="Edit", menu=edit_menu)

        view_menu = tk.Menu(menu, tearoff=False)
        view_menu.add_radiobutton(
            label="All tasks",
            variable=None,
            command=lambda: self._set_filter("All"),
        )
        view_menu.add_radiobutton(
            label="Active tasks",
            variable=None,
            command=lambda: self._set_filter("Active"),
        )
        view_menu.add_radiobutton(
            label="Completed tasks",
            variable=None,
            command=lambda: self._set_filter("Completed"),
        )
        menu.add_cascade(label="View", menu=view_menu)

        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Keyboard shortcuts", command=self._show_help)
        help_menu.add_command(label="About", command=self._show_about)
        menu.add_cascade(label="Help", menu=help_menu)
        self.configure(menu=menu)

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(24, 8))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Task Tracker",
            font=self._heading_font,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Keep assignments visible, current, and easy to finish.",
            font=self._small_font,
            text_color=MUTED_COLOR,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

    def _build_add_form(self) -> None:
        form = ctk.CTkFrame(self, corner_radius=12)
        form.grid(row=1, column=0, sticky="ew", padx=28, pady=(8, 6))
        form.grid_columnconfigure(0, weight=3)
        form.grid_columnconfigure(2, weight=1)
        form.grid_columnconfigure(4, weight=2)
        form.grid_columnconfigure(6, weight=1)

        self.name_entry = self._labeled_entry(form, "Task name", 0, 0)
        self.due_entry = self._labeled_entry(form, "Due in days", 2, 0)
        self.subject_entry = self._labeled_entry(form, "Subject", 4, 0)
        self.points_entry = self._labeled_entry(form, "Points", 6, 0)

        button_frame = ctk.CTkFrame(form, fg_color="transparent")
        button_frame.grid(row=0, column=8, rowspan=2, padx=(18, 18), pady=12)
        ctk.CTkButton(
            button_frame,
            text="Add task",
            width=120,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER_COLOR,
            command=self._add_task,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            button_frame,
            text="Clear",
            width=90,
            fg_color="transparent",
            border_width=1,
            command=self._clear_form,
        ).pack(side="left")

        for entry in (
            self.name_entry,
            self.due_entry,
            self.subject_entry,
            self.points_entry,
        ):
            entry.bind("<Return>", lambda _event: self._add_task())

    def _labeled_entry(
        self,
        parent: Any,
        label: str,
        column: int,
        row: int,
    ) -> Any:
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.grid(
            row=row,
            column=column,
            rowspan=2,
            sticky="ew",
            padx=(18 if column == 0 else 8, 8),
            pady=10,
        )
        wrapper.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            wrapper,
            text=label,
            font=self._small_font,
            text_color=MUTED_COLOR,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        entry = ctk.CTkEntry(wrapper, font=self._font, height=36)
        entry.grid(row=1, column=0, sticky="ew")
        return entry

    def _build_filter_bar(self) -> None:
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=2, column=0, sticky="ew", padx=28, pady=(5, 10))
        controls.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            controls,
            text="Filter:",
            font=self._bold_font,
        ).grid(row=0, column=0, padx=(0, 8))
        self.filter_menu = ctk.CTkOptionMenu(
            controls,
            values=["All", "Active", "Completed"],
            variable=self.filter_var,
            command=self._set_filter,
            width=140,
            font=self._small_font,
        )
        self.filter_menu.grid(row=0, column=1, padx=(0, 20))

        ctk.CTkLabel(
            controls,
            text="Search:",
            font=self._bold_font,
        ).grid(row=0, column=2, padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_args: self._refresh_list())
        self.search_entry = ctk.CTkEntry(
            controls,
            textvariable=self.search_var,
            placeholder_text="Search task, subject, or details...",
            font=self._font,
            height=36,
        )
        self.search_entry.grid(row=0, column=3, sticky="ew")

    def _build_task_list(self) -> None:
        self.list_frame = ctk.CTkScrollableFrame(
            self,
            label_text="Assignments",
            label_font=self._bold_font,
            corner_radius=12,
            orientation="vertical",
        )
        self.list_frame.grid(row=3, column=0, sticky="nsew", padx=28, pady=0)
        self.list_frame.grid_columnconfigure(0, weight=1)

    def _build_status_bar(self) -> None:
        status_frame = ctk.CTkFrame(self, fg_color="transparent")
        status_frame.grid(row=4, column=0, sticky="ew", padx=28, pady=(10, 18))
        status_frame.grid_columnconfigure(0, weight=1)
        self.status_label = ctk.CTkLabel(
            status_frame,
            text="",
            font=self._small_font,
            text_color=MUTED_COLOR,
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="w")
        self.selection_label = ctk.CTkLabel(
            status_frame,
            text="Select a task to edit or delete it.",
            font=self._small_font,
            text_color=MUTED_COLOR,
            anchor="e",
        )
        self.selection_label.grid(row=0, column=1, sticky="e")

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-n>", lambda _event: self._focus_new_task())
        self.bind("<Control-f>", lambda _event: self._focus_search())
        self.bind("<F2>", lambda _event: self._edit_selected())
        self.bind("<Delete>", lambda _event: self._delete_selected())
        self.bind(
            "<Control-Shift-D>",
            lambda _event: self._clear_completed(),
        )
        self.bind("<space>", self._toggle_selected_from_keyboard)

    def _visible_tasks(self) -> list[Task]:
        selected_filter = self.filter_var.get()
        query = self.search_var.get().strip().lower()
        visible: list[Task] = []

        for task in self.tasks:
            completed = bool(task.get("completed?", False))
            if selected_filter == "Active" and completed:
                continue
            if selected_filter == "Completed" and not completed:
                continue

            searchable = " ".join(
                str(task.get(key, ""))
                for key in ("name", "subject", "due date", "points")
            ).lower()
            if query and query not in searchable:
                continue
            visible.append(task)
        return visible

    def _refresh_list(self, select: Task | None = None) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        self._row_widgets.clear()

        if select is not None:
            self.selected_task = select
        elif self.selected_task not in self.tasks:
            self.selected_task = None

        visible_tasks = self._visible_tasks()
        if not visible_tasks:
            empty_text = (
                "No tasks match your filter."
                if self.tasks
                else "No tasks yet. Add one above!"
            )
            ctk.CTkLabel(
                self.list_frame,
                text=empty_text,
                font=self._font,
                text_color=MUTED_COLOR,
            ).grid(row=0, column=0, pady=80)
        else:
            for row_number, task in enumerate(visible_tasks):
                self._create_task_row(task, row_number)

        active_count = sum(
            not bool(task.get("completed?", False)) for task in self.tasks
        )
        self._set_status(f"{active_count} active / {len(self.tasks)} total")
        if self.selected_task is not None:
            self.selection_label.configure(
                text=f"Selected: {self.selected_task.get('name', '')}"
            )
        else:
            self.selection_label.configure(
                text="Select a task to edit or delete it."
            )

    def _create_task_row(self, task: Task, row_number: int) -> None:
        is_selected = task is self.selected_task
        is_completed = bool(task.get("completed?", False))
        row_color = ("#1E3A5F", "#172554") if is_selected else "transparent"
        row = ctk.CTkFrame(
            self.list_frame,
            corner_radius=10,
            fg_color=row_color,
            border_width=1 if is_selected else 0,
            border_color=ACCENT_COLOR,
        )
        row.grid(row=row_number, column=0, sticky="ew", padx=8, pady=5)
        row.grid_columnconfigure(1, weight=1)
        row.grid_columnconfigure(2, weight=0)

        check_var = tk.BooleanVar(value=is_completed)
        checkbox = ctk.CTkCheckBox(
            row,
            text="",
            variable=check_var,
            width=30,
            command=lambda item=task: self._toggle_task(item),
        )
        checkbox.grid(row=0, column=0, rowspan=2, padx=(14, 5), pady=14)

        details = ctk.CTkFrame(row, fg_color="transparent")
        details.grid(row=0, column=1, rowspan=2, sticky="ew", padx=8, pady=12)
        details.grid_columnconfigure(0, weight=1)
        title_label = ctk.CTkLabel(
            details,
            text=str(task.get("name", "")),
            font=self._bold_font,
            anchor="w",
        )
        title_label.grid(row=0, column=0, sticky="ew")
        metadata = (
            f"Due in {task.get('due date', '')} days  •  "
            f"{task.get('subject', '')}  •  "
            f"{task.get('points', '')} points"
        )
        metadata_label = ctk.CTkLabel(
            details,
            text=metadata,
            font=self._small_font,
            text_color=MUTED_COLOR,
            anchor="w",
        )
        metadata_label.grid(row=1, column=0, sticky="ew", pady=(3, 0))

        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.grid(row=0, column=2, rowspan=2, padx=(8, 14), pady=12)
        ctk.CTkButton(
            actions,
            text="Edit",
            width=76,
            height=30,
            command=lambda item=task: self._open_edit_dialog(item),
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            actions,
            text="Delete",
            width=76,
            height=30,
            fg_color="transparent",
            border_width=1,
            hover_color="#7F1D1D",
            command=lambda item=task: self._confirm_delete(item),
        ).pack(side="left", padx=4)

        self._row_widgets[id(task)] = row
        self._bind_row_interactions(row, task)
        self._bind_row_interactions(details, task)
        self._bind_row_interactions(title_label, task)
        self._bind_row_interactions(metadata_label, task)

    def _bind_row_interactions(self, widget: Any, task: Task) -> None:
        widget.bind(
            "<Button-1>",
            lambda event, item=task: self._select_task(item, event),
        )
        widget.bind(
            "<Double-Button-1>",
            lambda _event, item=task: self._begin_inline_edit(item),
        )
        widget.bind(
            "<ButtonPress-1>",
            lambda event, item=task: self._drag_start(item, event),
            add="+",
        )
        widget.bind(
            "<B1-Motion>",
            lambda event, item=task: self._drag_motion(item, event),
            add="+",
        )
        widget.bind(
            "<ButtonRelease-1>",
            lambda event, item=task: self._drag_end(item, event),
            add="+",
        )
        widget.bind(
            "<Button-3>",
            lambda event, item=task: self._show_context_menu(item, event),
        )

    def _select_task(self, task: Task, _event: Any = None) -> None:
        self.selected_task = task
        self._refresh_list(select=task)

    def _toggle_task(self, task: Task) -> None:
        self.selected_task = task
        TodoService.toggle_task(task)
        if self._save_tasks():
            self._refresh_list(select=task)
            self._set_status("Task status updated.")

    def _toggle_selected_from_keyboard(self, event: Any) -> str | None:
        widget_class = event.widget.winfo_class().lower()
        if "entry" in widget_class or "text" in widget_class:
            return None
        if self.selected_task is not None:
            self._toggle_task(self.selected_task)
        return "break"

    def _add_task(self) -> None:
        name = self.name_entry.get().strip()
        subject = self.subject_entry.get().strip()
        due_text = self.due_entry.get().strip()
        points_text = self.points_entry.get().strip()

        if not name:
            self._show_validation_error("Task name is required.")
            self.name_entry.focus_set()
            return
        try:
            due_date = int(due_text)
            points = int(points_text)
        except ValueError:
            self._show_validation_error(
                "Due in days and points must be whole numbers."
            )
            return

        task = TodoService.add_task(
            self.tasks,
            name,
            due_date,
            subject,
            points,
        )
        if not self._save_tasks():
            self.tasks.remove(task)
            return
        self._clear_form()
        self._refresh_list(select=task)
        self._set_status("Task added.")

    def _clear_form(self) -> None:
        for entry in (
            self.name_entry,
            self.due_entry,
            self.subject_entry,
            self.points_entry,
        ):
            entry.delete(0, "end")
        self.name_entry.focus_set()

    def _focus_new_task(self) -> None:
        self.name_entry.focus_set()

    def _focus_search(self) -> None:
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")

    def _set_filter(self, value: str) -> None:
        self.filter_var.set(value)
        self._refresh_list()

    def _edit_selected(self) -> None:
        if self.selected_task is None:
            self._set_status("Select a task first.", error=True)
            return
        self._open_edit_dialog(self.selected_task)

    def _open_edit_dialog(self, task: Task) -> None:
        dialog = ctk.CTkToplevel(self)
        dialog.title("Edit task")
        dialog.geometry("520x390")
        dialog.minsize(440, 350)
        dialog.transient(self)
        dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            dialog,
            text="Edit task",
            font=self._heading_font,
        ).grid(row=0, column=0, sticky="w", padx=28, pady=(24, 18))

        fields: list[tuple[str, str, str]] = [
            ("Task name", "name", str(task.get("name", ""))),
            ("Due in days", "due date", str(task.get("due date", ""))),
            ("Subject", "subject", str(task.get("subject", ""))),
            ("Points", "points", str(task.get("points", ""))),
        ]
        entries: dict[str, Any] = {}
        for row_number, (label, key, value) in enumerate(fields, start=1):
            ctk.CTkLabel(
                dialog,
                text=label,
                font=self._small_font,
                text_color=MUTED_COLOR,
            ).grid(row=row_number, column=0, sticky="w", padx=28, pady=(0, 3))
            entry = ctk.CTkEntry(dialog, font=self._font)
            entry.insert(0, value)
            entry.grid(row=row_number, column=0, sticky="ew", padx=28, pady=(0, 10))
            entries[key] = entry

        buttons = ctk.CTkFrame(dialog, fg_color="transparent")
        buttons.grid(row=5, column=0, sticky="e", padx=28, pady=(8, 24))

        def save_changes() -> None:
            name = entries["name"].get().strip()
            if not name:
                messagebox.showerror(
                    "Invalid task",
                    "Task name is required.",
                    parent=dialog,
                )
                return
            try:
                due_date = int(entries["due date"].get().strip())
                points = int(entries["points"].get().strip())
            except ValueError:
                messagebox.showerror(
                    "Invalid task",
                    "Due in days and points must be whole numbers.",
                    parent=dialog,
                )
                return

            old_values = dict(task)
            TodoService.update_task(
                task,
                name,
                due_date,
                entries["subject"].get().strip(),
                points,
            )
            if self._save_tasks():
                dialog.destroy()
                self._refresh_list(select=task)
                self._set_status("Task updated.")
            else:
                task.clear()
                task.update(old_values)

        ctk.CTkButton(
            buttons,
            text="Cancel",
            width=100,
            fg_color="transparent",
            border_width=1,
            command=dialog.destroy,
        ).pack(side="left", padx=5)
        ctk.CTkButton(
            buttons,
            text="Save changes",
            width=130,
            fg_color=ACCENT_COLOR,
            hover_color=ACCENT_HOVER_COLOR,
            command=save_changes,
        ).pack(side="left", padx=5)
        entries["name"].focus_set()
        dialog.bind("<Return>", lambda _event: save_changes())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())

    def _begin_inline_edit(self, task: Task) -> None:
        """Edit the task title directly in its existing list row."""

        row = self._row_widgets.get(id(task))
        if row is None:
            return
        title_labels = [
            widget
            for widget in row.winfo_children()
            if isinstance(widget, ctk.CTkFrame)
        ]
        if not title_labels:
            return
        details = title_labels[0]
        title_label = next(
            (
                widget
                for widget in details.winfo_children()
                if isinstance(widget, ctk.CTkLabel)
            ),
            None,
        )
        if title_label is None:
            return

        title_label.grid_remove()
        editor = ctk.CTkEntry(details, font=self._bold_font)
        editor.insert(0, str(task.get("name", "")))
        editor.grid(row=0, column=0, sticky="ew")
        editor.focus_set()
        editor.select_range(0, "end")

        finished = False

        def cancel(_event: Any = None) -> str:
            nonlocal finished
            if not finished:
                finished = True
                editor.destroy()
                title_label.grid()
            return "break"

        def commit(_event: Any = None) -> str:
            nonlocal finished
            if finished:
                return "break"
            value = editor.get().strip()
            if not value:
                self._set_status("Task name cannot be empty.", error=True)
                return "break"
            finished = True
            old_name = task.get("name")
            task["name"] = value
            if self._save_tasks():
                self._refresh_list(select=task)
                self._set_status("Task title updated.")
            else:
                task["name"] = old_name
                editor.destroy()
                title_label.grid()
            return "break"

        editor.bind("<Return>", commit)
        editor.bind("<Escape>", cancel)
        editor.bind("<FocusOut>", commit)

    def _confirm_delete(self, task: Task) -> None:
        answer = messagebox.askyesno(
            "Delete task",
            f"Delete “{task.get('name', '')}”?",
            parent=self,
        )
        if answer:
            self._delete_task(task)

    def _delete_selected(self) -> None:
        if self.selected_task is None:
            self._set_status("Select a task first.", error=True)
            return
        self._confirm_delete(self.selected_task)

    def _delete_task(self, task: Task) -> None:
        TodoService.delete_task(self.tasks, task)
        if not self._save_tasks():
            self.tasks.append(task)
            return
        self.selected_task = None
        self._refresh_list()
        self._set_status("Task deleted.")

    def _clear_completed(self) -> None:
        completed_count = sum(
            bool(task.get("completed?", False)) for task in self.tasks
        )
        if completed_count == 0:
            self._set_status("There are no completed tasks.")
            return
        answer = messagebox.askyesno(
            "Clear completed",
            f"Remove {completed_count} completed task(s)?",
            parent=self,
        )
        if not answer:
            return

        original_tasks = self.tasks.copy()
        TodoService.clear_completed(self.tasks)
        if not self._save_tasks():
            self.tasks[:] = original_tasks
            return
        self.selected_task = None
        self._refresh_list()
        self._set_status(f"Cleared {completed_count} completed task(s).")

    def _save_tasks(self, success_message: str | None = None) -> bool:
        try:
            self.service.save(self.tasks)
        except OSError as error:
            self._set_status(f"Could not save homework.json: {error}", error=True)
            messagebox.showerror(
                "Save error",
                f"Could not save homework.json:\n{error}",
                parent=self,
            )
            return False
        if success_message:
            self._set_status(success_message)
        return True

    def _drag_start(self, task: Task, _event: Any) -> None:
        self._drag_task = task
        self._dragging = False
        self.selected_task = task

    def _drag_motion(self, task: Task, event: Any) -> None:
        if self._drag_task is task:
            self._dragging = True
            row = self._row_widgets.get(id(task))
            if row is not None:
                row.configure(border_width=2, border_color=ACCENT_COLOR)

    def _drag_end(self, task: Task, event: Any) -> None:
        if self._drag_task is not task:
            return
        was_dragging = self._dragging
        self._drag_task = None
        self._dragging = False
        if not was_dragging:
            self._refresh_list(select=task)
            return

        visible = self._visible_tasks()
        if task not in visible:
            self._refresh_list(select=task)
            return

        remaining = [item for item in visible if item is not task]
        target_index = len(remaining)
        for index, other_task in enumerate(remaining):
            other_row = self._row_widgets.get(id(other_task))
            if other_row is not None:
                midpoint = other_row.winfo_rooty() + other_row.winfo_height() / 2
                if event.y_root < midpoint:
                    target_index = index
                    break
        remaining.insert(target_index, task)

        visible_ids = {id(item) for item in visible}
        visible_positions = [
            index
            for index, item in enumerate(self.tasks)
            if id(item) in visible_ids
        ]
        for position, item in zip(visible_positions, remaining):
            self.tasks[position] = item

        if self._save_tasks():
            self._refresh_list(select=task)
            self._set_status("Task order updated.")

    def _show_context_menu(self, task: Task, event: Any) -> None:
        self.selected_task = task
        context_menu = tk.Menu(self, tearoff=False)
        context_menu.add_command(
            label="Edit",
            command=lambda: self._open_edit_dialog(task),
        )
        context_menu.add_command(
            label="Toggle complete",
            command=lambda: self._toggle_task(task),
        )
        context_menu.add_separator()
        context_menu.add_command(
            label="Delete",
            command=lambda: self._confirm_delete(task),
        )
        context_menu.tk_popup(event.x_root, event.y_root)

    def _show_help(self) -> None:
        messagebox.showinfo(
            "Keyboard shortcuts",
            "Enter  Add a task from the new task fields\n"
            "Space  Toggle the selected task\n"
            "F2  Edit selected task\n"
            "Delete  Delete selected task\n"
            "Ctrl+F  Focus search\n"
            "Ctrl+Shift+D  Clear completed tasks",
            parent=self,
        )

    def _show_about(self) -> None:
        messagebox.showinfo(
            "About Task Tracker",
            "Task Tracker\n"
            "Offline homework todo list using homework.json.",
            parent=self,
        )

    def _show_validation_error(self, message: str) -> None:
        messagebox.showerror("Invalid task", message, parent=self)

    def _set_status(self, message: str, error: bool = False) -> None:
        if not hasattr(self, "status_label"):
            return
        if self._status_after_id is not None:
            self.after_cancel(self._status_after_id)
            self._status_after_id = None
        self.status_label.configure(
            text=message,
            text_color=ERROR_COLOR if error else SUCCESS_COLOR,
        )
        self._status_after_id = self.after(
            5000,
            lambda: self.status_label.configure(text="", text_color=MUTED_COLOR),
        )


def main() -> int:
    """Launch the GUI and return a process exit code."""

    if ctk is None or tk is None:
        print(
            "This application requires customtkinter and a Tk runtime. "
            "Install the dependency, then run: python gui.py"
        )
        return 1

    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")
    app = TodoApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())