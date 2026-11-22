"""Native Tkinter homework task tracker.

Run with ``python3 gui.py``. Tasks are stored in ``homework.json`` beside this
file, using the keys from the original command-line application.
"""

from __future__ import annotations

import json
import os
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Any


HOMEWORK_FILE = Path(__file__).resolve().with_name("homework.json")

COLORS = {
    "background": "#171923",
    "sidebar": "#10121b",
    "panel": "#1d202e",
    "panel_alt": "#222637",
    "input": "#151824",
    "line": "#34384a",
    "text": "#e9e5dd",
    "muted": "#9b9eac",
    "faint": "#74798a",
    "accent": "#e78362",
    "accent_hover": "#f09270",
    "accent_text": "#1b1b25",
    "green": "#63b49a",
    "red": "#e57175",
    "selected": "#303447",
    "completed": "#858897",
}

Task = dict[str, Any]


def load_hw(filename: str | os.PathLike[str] = HOMEWORK_FILE) -> list[Task]:
    """Load homework from the original JSON file, or return an empty list."""

    path = Path(filename)
    if not path.exists():
        return []

    with path.open("r", encoding="utf-8") as file:
        loaded = json.load(file)

    if not isinstance(loaded, list):
        raise ValueError("homework.json must contain a list of tasks.")

    tasks: list[Task] = []
    for index, item in enumerate(loaded, start=1):
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise ValueError(f"Task {index} must be an object with a name.")
        task = dict(item)
        task.setdefault("due date", 0)
        task.setdefault("subject", "General")
        task.setdefault("points", 0)
        task.setdefault("completed?", False)
        tasks.append(task)
    return tasks


def save_hw(
    homework: list[Task],
    filename: str | os.PathLike[str] = HOMEWORK_FILE,
) -> None:
    """Save tasks atomically in the original JSON format."""

    path = Path(filename)
    temporary_path = path.with_name(f".{path.name}.tmp")
    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(homework, file, indent=2, ensure_ascii=False)
        file.write("\n")
    os.replace(temporary_path, path)


def due_label(days: int) -> str:
    if days < 0:
        count = abs(days)
        return f"{count} {'day' if count == 1 else 'days'} overdue"
    if days == 0:
        return "Due today"
    if days == 1:
        return "Due tomorrow"
    return f"Due in {days} days"


class TaskTracker(tk.Tk):
    """Single-window dark-mode task tracker built with standard Tk widgets."""

    FILTERS = {
        "All": "All assignments",
        "Active": "In progress",
        "Completed": "Completed",
    }

    def __init__(self) -> None:
        super().__init__()
        self.title("Task Tracker")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = max(740, min(1280, screen_width - 40))
        height = max(520, min(860, screen_height - 60))
        self.geometry(f"{width}x{height}")
        self.minsize(740, 520)
        self.configure(background=COLORS["background"])

        self.tasks: list[Task] = []
        self.selected_task: Task | None = None
        self._task_by_iid: dict[str, Task] = {}
        self._drag_iid: str | None = None
        self._drag_start_y = 0
        self._dragging = False
        self._compact_layout = False
        self._status_after_id: str | None = None
        self._analytics_window: tk.Toplevel | None = None
        self._analytics_subject_counts: dict[str, int] = {}
        self._analytics_total_assignments = 0
        self.filter_var = tk.StringVar(value="All")
        self.search_var = tk.StringVar()

        self._configure_styles()
        self._build_menu()
        self._build_layout()
        self._bind_shortcuts()
        self.bind("<Configure>", self._on_root_configure, add="+")

        try:
            self.tasks = load_hw()
        except (OSError, ValueError, json.JSONDecodeError) as error:
            messagebox.showerror(
                "Could not load homework.json",
                f"The task file could not be read:\n\n{error}",
                parent=self,
            )
            self._set_status("Task file could not be loaded.", error=True)

        self._refresh()
        self.name_entry.focus_set()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            ".",
            background=COLORS["background"],
            foreground=COLORS["text"],
            font=("TkDefaultFont", 10),
        )
        style.configure(
            "Dark.TEntry",
            fieldbackground=COLORS["input"],
            foreground=COLORS["text"],
            insertcolor=COLORS["text"],
            bordercolor=COLORS["line"],
            lightcolor=COLORS["line"],
            darkcolor=COLORS["line"],
            padding=(9, 8),
        )
        style.map(
            "Dark.TEntry",
            bordercolor=[("focus", COLORS["accent"])],
            lightcolor=[("focus", COLORS["accent"])],
            darkcolor=[("focus", COLORS["accent"])],
        )
        style.configure(
            "Dark.Treeview",
            background=COLORS["panel"],
            fieldbackground=COLORS["panel"],
            foreground=COLORS["text"],
            borderwidth=0,
            rowheight=42,
            font=("TkDefaultFont", 10),
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=COLORS["panel_alt"],
            foreground=COLORS["muted"],
            relief="flat",
            borderwidth=0,
            padding=(9, 11),
            font=("TkDefaultFont", 9, "bold"),
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", COLORS["selected"])],
            foreground=[("selected", COLORS["text"])],
        )
        style.map(
            "Dark.Treeview.Heading",
            background=[("active", COLORS["panel_alt"])],
        )
        style.configure(
            "Dark.Vertical.TScrollbar",
            background=COLORS["panel_alt"],
            troughcolor=COLORS["panel"],
            bordercolor=COLORS["panel"],
            arrowcolor=COLORS["muted"],
        )

    def _button(
        self,
        parent: tk.Misc,
        text: str,
        command: Any,
        *,
        primary: bool = False,
        danger: bool = False,
        compact: bool = False,
        anchor: str = "center",
    ) -> tk.Button:
        if primary:
            background = COLORS["accent"]
            foreground = COLORS["accent_text"]
            active_background = COLORS["accent_hover"]
        elif danger:
            background = COLORS["panel"]
            foreground = COLORS["red"]
            active_background = "#39282f"
        else:
            background = COLORS["panel_alt"]
            foreground = COLORS["text"]
            active_background = "#2b3041"
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=background,
            fg=foreground,
            activebackground=active_background,
            activeforeground=foreground,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            padx=11 if compact else 15,
            pady=6 if compact else 9,
            cursor="hand2",
            anchor=anchor,
            font=("TkDefaultFont", 9, "bold"),
        )

    @staticmethod
    def _panel(parent: tk.Misc, *, background: str | None = None) -> tk.Frame:
        color = background or COLORS["panel"]
        return tk.Frame(
            parent,
            bg=color,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            highlightcolor=COLORS["line"],
        )

    def _build_menu(self) -> None:
        menu = tk.Menu(
            self,
            tearoff=False,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["selected"],
            activeforeground=COLORS["text"],
            relief="flat",
            borderwidth=0,
        )
        file_menu = tk.Menu(
            menu,
            tearoff=False,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["selected"],
            activeforeground=COLORS["text"],
        )
        file_menu.add_command(
            label="New assignment",
            command=self._focus_new_task,
            accelerator="Ctrl+N",
        )
        file_menu.add_command(label="Save", command=self._save_tasks)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menu.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(
            menu,
            tearoff=False,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["selected"],
            activeforeground=COLORS["text"],
        )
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

        view_menu = tk.Menu(
            menu,
            tearoff=False,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["selected"],
            activeforeground=COLORS["text"],
        )
        for value, label in self.FILTERS.items():
            view_menu.add_radiobutton(
                label=label,
                variable=self.filter_var,
                value=value,
                command=self._refresh,
            )
        menu.add_cascade(label="View", menu=view_menu)

        help_menu = tk.Menu(
            menu,
            tearoff=False,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["selected"],
            activeforeground=COLORS["text"],
        )
        help_menu.add_command(label="Keyboard shortcuts", command=self._show_help)
        help_menu.add_command(label="About", command=self._show_about)
        menu.add_cascade(label="Help", menu=help_menu)
        self.configure(menu=menu)

    def _build_layout(self) -> None:
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar = tk.Frame(self, bg=COLORS["sidebar"], width=190)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(5, weight=1)

        self._build_sidebar()

        self.workspace = tk.Frame(self, bg=COLORS["background"])
        self.workspace.grid(row=0, column=1, sticky="nsew")
        self.workspace.grid_columnconfigure(0, weight=1)
        self.workspace.grid_rowconfigure(3, weight=1)
        self._build_workspace()

    def _build_sidebar(self) -> None:
        tk.Label(
            self.sidebar,
            text="Task tracker",
            bg=COLORS["sidebar"],
            fg=COLORS["text"],
            font=("Georgia", 18, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=18, pady=(22, 32))
        tk.Label(
            self.sidebar,
            text="YOUR WORKSPACE",
            bg=COLORS["sidebar"],
            fg=COLORS["faint"],
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=25, pady=(0, 10))

        self.sidebar_nav: dict[str, tk.Frame] = {}
        self.sidebar_count_labels: dict[str, tk.Label] = {}
        for row, (value, label) in enumerate(self.FILTERS.items(), start=2):
            nav_row = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
            nav_row.grid(row=row, column=0, sticky="ew", padx=14, pady=3)
            nav_row.grid_columnconfigure(0, weight=1)
            button = tk.Button(
                nav_row,
                text=label,
                command=lambda selected=value: self._set_filter(selected),
                bg=COLORS["sidebar"],
                fg=COLORS["muted"],
                activebackground=COLORS["panel_alt"],
                activeforeground=COLORS["text"],
                relief="flat",
                borderwidth=0,
                highlightthickness=0,
                anchor="w",
                padx=12,
                pady=11,
                cursor="hand2",
                font=("TkDefaultFont", 9, "bold"),
            )
            button.grid(row=0, column=0, sticky="ew")
            count = tk.Label(
                nav_row,
                text="0",
                bg=COLORS["sidebar"],
                fg=COLORS["faint"],
                font=("TkFixedFont", 9),
                padx=12,
            )
            count.grid(row=0, column=1)
            nav_row.button = button  # type: ignore[attr-defined]
            self.sidebar_nav[value] = nav_row
            self.sidebar_count_labels[value] = count

        tk.Frame(self.sidebar, bg=COLORS["line"], height=1).grid(
            row=6, column=0, sticky="ew", padx=25, pady=(21, 16)
        )
        footer = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        footer.grid(row=7, column=0, sticky="ew", padx=25, pady=(0, 22))
        tk.Label(
            footer,
            text="●",
            bg=COLORS["sidebar"],
            fg=COLORS["green"],
            font=("TkDefaultFont", 10),
        ).pack(side="left", padx=(0, 8))
        tk.Label(
            footer,
            text="Saved locally",
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 9),
        ).pack(side="left")

    def _build_workspace(self) -> None:
        content = tk.Frame(self.workspace, bg=COLORS["background"])
        self.workspace_content = content
        content.grid(row=0, column=0, sticky="nsew", padx=17, pady=(13, 13))
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(3, weight=1)

        topbar = tk.Frame(content, bg=COLORS["background"])
        topbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.edit_selected_button = self._button(
            topbar,
            "Edit selected",
            self._edit_selected,
            compact=True,
        )
        self.edit_selected_button.pack(side="right", padx=(9, 0))
        self.edit_selected_button.configure(state="disabled")
        self.toggle_selected_button = self._button(
            topbar,
            "Toggle status",
            self._toggle_selected,
            compact=True,
        )
        self.toggle_selected_button.pack(side="right", padx=(9, 0))
        self.toggle_selected_button.configure(state="disabled")
        self._button(
            topbar,
            "Clear completed",
            self._clear_completed,
            compact=True,
        ).pack(side="right", padx=(9, 0))
        self._button(
            topbar,
            "View Analytics",
            self._show_analytics,
            compact=True,
        ).pack(side="right")

        self._build_add_card(content)
        self._build_toolbar(content)
        self._build_main_panels(content)
        self._build_footer(content)

    def _build_add_card(self, parent: tk.Misc) -> None:
        card = self._panel(parent)
        card.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)

        header = tk.Frame(card, bg=COLORS["panel"])
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(11, 6))
        tk.Label(
            header,
            text="+  Add an assignment",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("TkDefaultFont", 10, "bold"),
        ).pack(side="left")
        tk.Label(
            header,
            text="Press Enter to add",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
        ).pack(side="right")

        fields = tk.Frame(card, bg=COLORS["panel"])
        fields.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 9))
        for column, weight in enumerate((1, 2, 1, 0)):
            fields.grid_columnconfigure(column, weight=weight)

        self.name_entry = self._labeled_entry(
            fields,
            "Task name",
            row=0,
            column=0,
            columnspan=4,
        )
        self.due_entry = self._labeled_entry(
            fields,
            "Due in days",
            row=1,
            column=0,
            width=9,
        )
        self.subject_entry = self._labeled_entry(
            fields,
            "Subject",
            row=1,
            column=1,
        )
        self.points_entry = self._labeled_entry(
            fields,
            "Points",
            row=1,
            column=2,
            width=8,
        )
        self.name_entry.bind("<Return>", lambda _event: self._add_task())
        self.due_entry.bind("<Return>", lambda _event: self._add_task())
        self.subject_entry.bind("<Return>", lambda _event: self._add_task())
        self.points_entry.bind("<Return>", lambda _event: self._add_task())

        self._button(
            fields,
            "+  Add task",
            self._add_task,
            primary=True,
        ).grid(row=1, column=3, sticky="ew", padx=(10, 0), pady=(16, 0))

    def _labeled_entry(
        self,
        parent: tk.Misc,
        label: str,
        row: int,
        column: int,
        *,
        width: int | None = None,
        columnspan: int = 1,
    ) -> ttk.Entry:
        wrapper = tk.Frame(parent, bg=COLORS["panel"])
        wrapper.grid(
            row=row,
            column=column,
            columnspan=columnspan,
            sticky="ew",
            padx=(0, 10 if column < 3 else 0),
            pady=(0, 5 if row == 0 else 0),
        )
        wrapper.grid_columnconfigure(0, weight=1)
        tk.Label(
            wrapper,
            text=label.upper(),
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))
        entry = ttk.Entry(wrapper, style="Dark.TEntry", width=width or 16)
        entry.grid(row=1, column=0, sticky="ew")
        return entry

    def _build_toolbar(self, parent: tk.Misc) -> None:
        toolbar = tk.Frame(parent, bg=COLORS["background"])
        toolbar.grid(row=2, column=0, sticky="ew", pady=(0, 5))
        tabs = tk.Frame(
            toolbar,
            bg=COLORS["panel_alt"],
            highlightthickness=1,
            highlightbackground=COLORS["line"],
        )
        tabs.pack(side="left")

        self.filter_buttons: dict[str, tk.Button] = {}
        self.filter_count_labels: dict[str, tk.Label] = {}
        for value in self.FILTERS:
            tab = tk.Frame(tabs, bg=COLORS["panel_alt"])
            tab.pack(side="left", padx=2, pady=2)
            button = tk.Button(
                tab,
                text=value,
                command=lambda selected=value: self._set_filter(selected),
                bg=COLORS["panel_alt"],
                fg=COLORS["muted"],
                activebackground=COLORS["panel"],
                activeforeground=COLORS["text"],
                relief="flat",
                borderwidth=0,
                highlightthickness=0,
                padx=10,
                pady=7,
                cursor="hand2",
                font=("TkDefaultFont", 9, "bold"),
            )
            button.pack(side="left")
            count = tk.Label(
                tab,
                text="0",
                bg=COLORS["panel_alt"],
                fg=COLORS["muted"],
                font=("TkFixedFont", 8),
            )
            count.pack(side="left", padx=(0, 8))
            self.filter_buttons[value] = button
            self.filter_count_labels[value] = count

        search = tk.Frame(toolbar, bg=COLORS["background"])
        search.pack(side="right", fill="x", expand=True, padx=(24, 0))
        search.grid_columnconfigure(0, weight=1)
        self.search_entry = ttk.Entry(
            search,
            textvariable=self.search_var,
            style="Dark.TEntry",
        )
        self.search_entry.grid(row=0, column=0, sticky="ew")
        self.search_entry.insert(0, "")
        self.search_entry.bind("<Escape>", lambda _event: self.search_var.set(""))
        self.search_var.trace_add("write", lambda *_args: self._populate_task_list())

    def _build_main_panels(self, parent: tk.Misc) -> None:
        panels = tk.Frame(parent, bg=COLORS["background"])
        panels.grid(row=3, column=0, sticky="nsew")
        panels.grid_rowconfigure(0, weight=1)
        panels.grid_columnconfigure(0, weight=3)
        panels.grid_columnconfigure(1, weight=2)

        self.list_panel = self._panel(panels)
        self.list_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        self.list_panel.grid_rowconfigure(1, weight=1)
        self.list_panel.grid_columnconfigure(0, weight=1)

        list_heading = tk.Frame(self.list_panel, bg=COLORS["panel"])
        list_heading.grid(row=0, column=0, sticky="ew", padx=17, pady=10)
        tk.Label(
            list_heading,
            text="Assignments",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Georgia", 14, "bold"),
        ).pack(side="left")
        self.showing_label = tk.Label(
            list_heading,
            text="0 showing",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
        )
        self.showing_label.pack(side="right")

        table_frame = tk.Frame(self.list_panel, bg=COLORS["panel"])
        table_frame.grid(row=1, column=0, sticky="nsew", padx=9, pady=(0, 10))
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        columns = ("name", "due", "subject", "points", "status")
        self.task_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            style="Dark.Treeview",
            selectmode="browse",
        )
        self.task_tree.heading("name", text="ASSIGNMENT", anchor="w")
        self.task_tree.heading("due", text="DUE", anchor="w")
        self.task_tree.heading("subject", text="SUBJECT", anchor="w")
        self.task_tree.heading("points", text="POINTS", anchor="center")
        self.task_tree.heading("status", text="STATUS", anchor="center")
        self.task_tree.column("name", width=245, minwidth=150, anchor="w", stretch=True)
        self.task_tree.column("due", width=100, minwidth=83, anchor="w", stretch=False)
        self.task_tree.column("subject", width=105, minwidth=85, anchor="w", stretch=False)
        self.task_tree.column("points", width=67, minwidth=55, anchor="center", stretch=False)
        self.task_tree.column("status", width=77, minwidth=65, anchor="center", stretch=False)
        self.task_tree.tag_configure("completed", foreground=COLORS["completed"])
        self.task_tree.tag_configure("overdue", foreground=COLORS["red"])
        self.task_tree.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.task_tree.yview,
            style="Dark.Vertical.TScrollbar",
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.task_tree.configure(yscrollcommand=scrollbar.set)
        self.task_tree.bind("<<TreeviewSelect>>", self._selection_changed)
        self.task_tree.bind("<Double-1>", self._double_click_task)
        self.task_tree.bind("<Button-3>", self._show_context_menu)
        self.task_tree.bind("<ButtonPress-1>", self._drag_start, add="+")
        self.task_tree.bind("<B1-Motion>", self._drag_motion, add="+")
        self.task_tree.bind("<ButtonRelease-1>", self._drag_end, add="+")
        self.empty_label = tk.Label(
            table_frame,
            text="No assignments yet.\nAdd the next thing you need to do above.",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkDefaultFont", 10),
            justify="center",
        )
        self.empty_label.place(relx=0.5, rely=0.53, anchor="center")

        self.detail_panel = self._panel(panels)
        self.detail_panel.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        self.detail_panel.grid_columnconfigure(0, weight=1)
        self.detail_panel.grid_rowconfigure(1, weight=1)

        detail_heading = tk.Frame(self.detail_panel, bg=COLORS["panel"])
        detail_heading.grid(row=0, column=0, sticky="ew", padx=17, pady=14)
        tk.Label(
            detail_heading,
            text="Assignment details",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Georgia", 14, "bold"),
        ).pack(side="left")
        self.close_detail_button = tk.Button(
            detail_heading,
            text="×",
            command=self._clear_selection,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            activebackground=COLORS["panel_alt"],
            activeforeground=COLORS["text"],
            relief="flat",
            borderwidth=0,
            font=("TkDefaultFont", 16),
            cursor="hand2",
        )
        self.close_detail_button.pack(side="right")

        self.detail_empty = tk.Frame(self.detail_panel, bg=COLORS["panel"])
        self.detail_empty.grid(row=1, column=0, sticky="nsew")
        self.detail_empty.grid_columnconfigure(0, weight=1)
        self.detail_empty.grid_rowconfigure(0, weight=1)
        tk.Label(
            self.detail_empty,
            text="▦",
            bg=COLORS["panel"],
            fg=COLORS["accent"],
            font=("TkDefaultFont", 24),
        ).grid(row=0, column=0, sticky="s", pady=(0, 12))
        tk.Label(
            self.detail_empty,
            text="Pick an assignment",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Georgia", 14, "bold"),
        ).grid(row=1, column=0, sticky="n", pady=(0, 7))
        tk.Label(
            self.detail_empty,
            text="Select a row to edit its details.",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkDefaultFont", 9),
        ).grid(row=2, column=0, sticky="n")

        self.detail_form = tk.Frame(self.detail_panel, bg=COLORS["panel"])
        self.detail_form.grid_columnconfigure(0, weight=1)
        self.detail_form.grid_columnconfigure(1, weight=1)
        self._build_detail_form()

    def _build_detail_form(self) -> None:
        tk.Label(
            self.detail_form,
            text="SELECTED ASSIGNMENT",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(11, 5))

        self.detail_name = ttk.Entry(self.detail_form, style="Dark.TEntry")
        self.detail_name.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=20,
            pady=(0, 16),
        )

        self.status_button = self._button(
            self.detail_form,
            "Mark as completed",
            self._toggle_selected,
            compact=True,
        )
        self.status_button.grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=20,
            pady=(0, 17),
        )

        self.detail_due = self._detail_field(self.detail_form, "DUE IN DAYS", 0, 3)
        self.detail_points = self._detail_field(self.detail_form, "POINTS", 1, 3)
        self.detail_subject = self._detail_field(
            self.detail_form,
            "SUBJECT",
            0,
            5,
            columnspan=2,
        )

        divider = tk.Frame(self.detail_form, bg=COLORS["line"], height=1)
        divider.grid(row=7, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 14))

        self._button(
            self.detail_form,
            "Delete assignment",
            self._delete_selected,
            danger=True,
            compact=True,
            anchor="w",
        ).grid(row=8, column=0, sticky="w", padx=20, pady=(0, 20))
        self._button(
            self.detail_form,
            "✓  Save changes",
            self._save_selected,
            primary=True,
            compact=True,
        ).grid(row=8, column=1, sticky="e", padx=20, pady=(0, 20))

    def _detail_field(
        self,
        parent: tk.Misc,
        label: str,
        column: int,
        row: int,
        *,
        columnspan: int = 1,
    ) -> ttk.Entry:
        wrapper = tk.Frame(parent, bg=COLORS["panel"])
        wrapper.grid(
            row=row,
            column=column,
            columnspan=columnspan,
            sticky="ew",
            padx=(20 if column == 0 else 7, 20 if columnspan == 2 else 7),
            pady=(0, 13),
        )
        wrapper.grid_columnconfigure(0, weight=1)
        tk.Label(
            wrapper,
            text=label,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 6))
        entry = ttk.Entry(wrapper, style="Dark.TEntry")
        entry.grid(row=1, column=0, sticky="ew")
        return entry

    def _build_footer(self, parent: tk.Misc) -> None:
        footer = tk.Frame(parent, bg=COLORS["background"])
        footer.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        footer.grid_columnconfigure(1, weight=1)
        self.status_label = tk.Label(
            footer,
            text="Saved locally",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="w")
        self.summary_label = tk.Label(
            footer,
            text="",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
            anchor="e",
        )
        self.summary_label.grid(row=0, column=1, sticky="e")

    def _on_root_configure(self, event: tk.Event[Any]) -> None:
        if event.widget is not self:
            return
        compact = event.width < 1080
        if compact == self._compact_layout:
            return

        self._compact_layout = compact
        if compact:
            self.workspace_content.grid_configure(padx=12, pady=(8, 8))
            self.detail_panel.grid_remove()
            self.list_panel.grid_configure(column=0, columnspan=2, padx=0)
            self.workspace_content.grid_rowconfigure(3, weight=1)
            self.sidebar.configure(width=190)
            self.workspace.grid_columnconfigure(0, weight=1)
            self.task_tree.configure(height=7)
            self.task_tree.heading("points", text="PTS")
            for column, width, minwidth, stretch in (
                ("name", 170, 110, True),
                ("due", 82, 68, False),
                ("subject", 84, 65, False),
                ("points", 52, 48, False),
                ("status", 70, 65, False),
            ):
                self.task_tree.column(
                    column,
                    width=width,
                    minwidth=minwidth,
                    stretch=stretch,
                )
            panels = self.list_panel.master
            panels.grid_columnconfigure(0, weight=1, minsize=0)
            panels.grid_columnconfigure(1, weight=0, minsize=0)
        else:
            self.workspace_content.grid_configure(padx=30, pady=(24, 20))
            self.list_panel.grid_configure(column=0, columnspan=1, padx=(0, 9))
            self.detail_panel.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
            self.sidebar.configure(width=230)
            self.task_tree.configure(height=14)
            self.task_tree.heading("points", text="POINTS")
            for column, width, minwidth, stretch in (
                ("name", 245, 150, True),
                ("due", 100, 83, False),
                ("subject", 105, 85, False),
                ("points", 67, 55, False),
                ("status", 77, 65, False),
            ):
                self.task_tree.column(
                    column,
                    width=width,
                    minwidth=minwidth,
                    stretch=stretch,
                )
            panels = self.list_panel.master
            panels.grid_columnconfigure(0, weight=3, minsize=360)
            panels.grid_columnconfigure(1, weight=2, minsize=300)
        self._update_toolbar_state()
        self._render_detail()

    def _bind_shortcuts(self) -> None:
        self.bind_all("<Control-n>", lambda _event: self._focus_new_task())
        self.bind_all("<Control-f>", lambda _event: self._focus_search())
        self.bind_all("<F2>", lambda _event: self._edit_selected())
        self.bind_all("<Delete>", lambda _event: self._delete_selected())
        self.bind_all("<Control-Shift-D>", lambda _event: self._clear_completed())
        self.bind_all("<space>", self._toggle_selected_from_keyboard)

    def _visible_tasks(self) -> list[Task]:
        selected_filter = self.filter_var.get()
        query = self.search_var.get().strip().lower()
        visible: list[Task] = []
        for task in self.tasks:
            is_completed = bool(task.get("completed?", False))
            if selected_filter == "Active" and is_completed:
                continue
            if selected_filter == "Completed" and not is_completed:
                continue
            searchable = " ".join(
                str(task.get(key, ""))
                for key in ("name", "subject", "due date", "points")
            ).lower()
            if query and query not in searchable:
                continue
            visible.append(task)
        return visible

    def _refresh(self) -> None:
        if self.selected_task not in self.tasks:
            self.selected_task = None
        self._update_counts()
        self._populate_task_list()
        self._update_toolbar_state()
        self._render_detail()
        self._update_summary()
        self._refresh_analytics()

    def _update_counts(self) -> None:
        completed = sum(bool(task.get("completed?", False)) for task in self.tasks)
        counts = {
            "All": len(self.tasks),
            "Active": len(self.tasks) - completed,
            "Completed": completed,
        }
        for value, count in counts.items():
            self.sidebar_count_labels[value].configure(text=str(count))
            button = self.sidebar_nav[value].button  # type: ignore[attr-defined]
            active = self.filter_var.get() == value
            button.configure(
                bg=COLORS["panel_alt"] if active else COLORS["sidebar"],
                fg=COLORS["text"] if active else COLORS["muted"],
            )
            self.sidebar_nav[value].configure(
                bg=COLORS["panel_alt"] if active else COLORS["sidebar"],
            )
            self.filter_count_labels[value].configure(text=str(count))
            self.filter_buttons[value].configure(
                bg=COLORS["panel"] if active else COLORS["panel_alt"],
                fg=COLORS["text"] if active else COLORS["muted"],
            )
            self.filter_count_labels[value].configure(
                bg=COLORS["panel"] if active else COLORS["panel_alt"],
                fg=COLORS["accent"] if active else COLORS["muted"],
            )

    def _populate_task_list(self) -> None:
        for iid in self.task_tree.get_children():
            self.task_tree.delete(iid)
        self._task_by_iid.clear()

        visible = self._visible_tasks()
        self.showing_label.configure(text=f"{len(visible)} showing")
        self.empty_label.configure(
            text=(
                "No assignments yet.\nAdd the next thing you need to do above."
                if not self.tasks
                else "Nothing matches that view.\nTry another filter or search."
            )
        )
        if visible:
            self.empty_label.place_forget()
        else:
            self.empty_label.place(relx=0.5, rely=0.53, anchor="center")

        selected_iid: str | None = None
        for task in visible:
            iid = str(id(task))
            self._task_by_iid[iid] = task
            days = self._safe_int(task.get("due date", 0))
            completed = bool(task.get("completed?", False))
            tags: tuple[str, ...]
            if completed:
                tags = ("completed",)
            elif days < 0:
                tags = ("overdue",)
            else:
                tags = ()
            self.task_tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    str(task.get("name", "")),
                    due_label(days),
                    str(task.get("subject", "General")),
                    str(task.get("points", 0)),
                    "✓ Done" if completed else "○ Active",
                ),
                tags=tags,
            )
            if task is self.selected_task:
                selected_iid = iid

        if selected_iid is not None:
            self.task_tree.selection_set(selected_iid)
            self.task_tree.focus(selected_iid)
            self.task_tree.see(selected_iid)
        else:
            self.task_tree.selection_remove(self.task_tree.selection())

    @staticmethod
    def _safe_int(value: Any) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    def _render_detail(self) -> None:
        if self._compact_layout:
            return
        if self.selected_task is None:
            self.detail_form.grid_forget()
            self.detail_empty.grid(row=1, column=0, sticky="nsew")
            return

        self.detail_empty.grid_forget()
        self.detail_form.grid(row=1, column=0, sticky="nsew")
        task = self.selected_task
        self._replace_entry(self.detail_name, str(task.get("name", "")))
        self._replace_entry(self.detail_due, str(task.get("due date", 0)))
        self._replace_entry(self.detail_subject, str(task.get("subject", "General")))
        self._replace_entry(self.detail_points, str(task.get("points", 0)))
        completed = bool(task.get("completed?", False))
        self.status_button.configure(
            text="✓  Completed — mark active" if completed else "○  Mark as completed",
            bg=COLORS["panel_alt"] if completed else "#24352f",
            fg=COLORS["green"] if completed else COLORS["green"],
            activebackground=COLORS["selected"],
        )

    @staticmethod
    def _replace_entry(entry: ttk.Entry, value: str) -> None:
        entry.delete(0, "end")
        entry.insert(0, value)

    def _update_summary(self) -> None:
        active = sum(not bool(task.get("completed?", False)) for task in self.tasks)
        visible_points = sum(
            self._safe_int(task.get("points", 0)) for task in self._visible_tasks()
        )
        self.summary_label.configure(
            text=(
                f"{active} active  /  {len(self.tasks)} total"
                f"   ·   {visible_points} points in view"
            )
        )

    def _show_analytics(self) -> None:
        if self._analytics_window is not None and self._analytics_window.winfo_exists():
            self._analytics_window.deiconify()
            self._analytics_window.lift()
            self._refresh_analytics()
            return

        window = tk.Toplevel(self)
        self._analytics_window = window
        window.title("Homework Analytics")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = max(620, min(720, screen_width - 60))
        height = max(480, min(560, screen_height - 60))
        window.geometry(f"{width}x{height}")
        window.minsize(620, 480)
        window.configure(bg=COLORS["background"])
        window.transient(self)
        window.protocol("WM_DELETE_WINDOW", self._close_analytics)
        window.grid_columnconfigure(0, weight=1)
        window.grid_rowconfigure(2, weight=1)

        heading = tk.Frame(window, bg=COLORS["background"])
        heading.grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 14))
        heading.grid_columnconfigure(0, weight=1)
        tk.Label(
            heading,
            text="Analytics",
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Georgia", 21, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        tk.Label(
            heading,
            text="Your assignment progress at a glance",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("TkDefaultFont", 9),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self._button(
            heading,
            "Close",
            self._close_analytics,
            compact=True,
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        cards = tk.Frame(window, bg=COLORS["background"])
        cards.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 14))
        cards.grid_columnconfigure(0, weight=1, uniform="analytics")
        cards.grid_columnconfigure(1, weight=1, uniform="analytics")

        points_card = self._panel(cards)
        points_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        tk.Label(
            points_card,
            text="TOTAL POINTS EARNED",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        self.analytics_points_value = tk.Label(
            points_card,
            text="0 / 0",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Georgia", 23, "bold"),
            anchor="w",
        )
        self.analytics_points_value.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=16,
        )
        self.analytics_points_detail = tk.Label(
            points_card,
            text="0 earned out of 0 possible",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkDefaultFont", 9),
            anchor="w",
        )
        self.analytics_points_detail.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=16,
            pady=(3, 11),
        )

        assignments_card = self._panel(cards)
        assignments_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        tk.Label(
            assignments_card,
            text="ASSIGNMENTS LOGGED",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkFixedFont", 8),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        self.analytics_assignments_value = tk.Label(
            assignments_card,
            text="0",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Georgia", 23, "bold"),
            anchor="w",
        )
        self.analytics_assignments_value.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=16,
        )
        self.analytics_assignments_detail = tk.Label(
            assignments_card,
            text="0 completed · 0 active",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkDefaultFont", 9),
            anchor="w",
        )
        self.analytics_assignments_detail.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=16,
            pady=(3, 11),
        )

        subject_panel = self._panel(window)
        subject_panel.grid(row=2, column=0, sticky="nsew", padx=22, pady=(0, 18))
        subject_panel.grid_columnconfigure(0, weight=1)
        subject_panel.grid_rowconfigure(2, weight=1)
        subject_heading = tk.Frame(subject_panel, bg=COLORS["panel"])
        subject_heading.grid(row=0, column=0, sticky="ew", padx=17, pady=(12, 9))
        tk.Label(
            subject_heading,
            text="Assignments by subject",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Georgia", 13, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        tk.Label(
            subject_heading,
            text="Share of all logged assignments",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("TkDefaultFont", 9),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(3, 0))

        chart_area = tk.Frame(subject_panel, bg=COLORS["panel"])
        chart_area.grid(row=2, column=0, sticky="nsew", padx=(10, 7), pady=(0, 9))
        chart_area.grid_columnconfigure(0, weight=1)
        chart_area.grid_rowconfigure(0, weight=1)
        self.analytics_canvas = tk.Canvas(
            chart_area,
            bg=COLORS["panel"],
            highlightthickness=0,
            borderwidth=0,
        )
        self.analytics_canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            chart_area,
            orient="vertical",
            command=self.analytics_canvas.yview,
            style="Dark.Vertical.TScrollbar",
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.analytics_canvas.configure(yscrollcommand=scrollbar.set)
        self.analytics_scrollbar = scrollbar
        self.analytics_canvas.bind("<Configure>", self._draw_analytics_bars)
        window.bind("<Escape>", lambda _event: self._close_analytics())
        self._refresh_analytics()

    def _close_analytics(self) -> None:
        if self._analytics_window is not None:
            window = self._analytics_window
            self._analytics_window = None
            if window.winfo_exists():
                window.destroy()

    def _refresh_analytics(self) -> None:
        window = self._analytics_window
        if window is None or not window.winfo_exists():
            return

        possible_points = sum(
            max(0, self._safe_int(task.get("points", 0))) for task in self.tasks
        )
        earned_points = sum(
            max(0, self._safe_int(task.get("points", 0)))
            for task in self.tasks
            if task.get("completed?", False)
        )
        completed_count = sum(
            bool(task.get("completed?", False)) for task in self.tasks
        )
        self.analytics_points_value.configure(
            text=f"{earned_points:,} / {possible_points:,}"
        )
        self.analytics_points_detail.configure(
            text=(
                f"{earned_points:,} points earned out of "
                f"{possible_points:,} possible"
            )
        )
        self.analytics_assignments_value.configure(text=f"{len(self.tasks):,}")
        self.analytics_assignments_detail.configure(
            text=(
                f"{completed_count:,} completed · "
                f"{len(self.tasks) - completed_count:,} active"
            )
        )

        subject_counts: dict[str, int] = {}
        for task in self.tasks:
            subject = str(task.get("subject", "General")).strip() or "General"
            subject_counts[subject] = subject_counts.get(subject, 0) + 1
        self._analytics_subject_counts = subject_counts
        self._analytics_total_assignments = len(self.tasks)
        if hasattr(self, "analytics_canvas"):
            self._draw_analytics_bars()

    def _draw_analytics_bars(self, _event: tk.Event[Any] | None = None) -> None:
        canvas = getattr(self, "analytics_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        canvas.delete("all")
        width = max(1, canvas.winfo_width())
        counts = self._analytics_subject_counts
        total = self._analytics_total_assignments
        if total == 0:
            scrollbar = getattr(self, "analytics_scrollbar", None)
            if scrollbar is not None:
                scrollbar.grid_remove()
            canvas.create_text(
                width // 2,
                max(54, canvas.winfo_height() // 2),
                text="Add assignments to see your subject breakdown.",
                fill=COLORS["muted"],
                font=("TkDefaultFont", 10),
            )
            canvas.configure(scrollregion=(0, 0, width, canvas.winfo_height()))
            return

        row_height = 48
        top = 8
        bar_left = 18
        bar_right = max(bar_left + 1, width - 18)
        bar_width = bar_right - bar_left
        for row, (subject, count) in enumerate(
            sorted(counts.items(), key=lambda item: (-item[1], item[0].casefold()))
        ):
            y = top + row * row_height
            percentage = count / total
            label = subject if len(subject) <= 28 else f"{subject[:25]}…"
            canvas.create_text(
                bar_left,
                y + 7,
                text=label,
                fill=COLORS["text"],
                anchor="w",
                font=("TkDefaultFont", 9),
            )
            canvas.create_text(
                bar_right,
                y + 7,
                text=f"{percentage:.0%} · {count}",
                fill=COLORS["muted"],
                anchor="e",
                font=("TkFixedFont", 8),
            )
            track_top = y + 19
            track_bottom = track_top + 9
            canvas.create_rectangle(
                bar_left,
                track_top,
                bar_right,
                track_bottom,
                fill=COLORS["panel_alt"],
                outline="",
            )
            canvas.create_rectangle(
                bar_left,
                track_top,
                bar_left + max(3, bar_width * percentage),
                track_bottom,
                fill=COLORS["accent"],
                outline="",
            )

        content_height = top + len(counts) * row_height + 7
        canvas.configure(scrollregion=(0, 0, width, content_height))
        scrollbar = getattr(self, "analytics_scrollbar", None)
        if scrollbar is not None:
            if content_height > canvas.winfo_height():
                scrollbar.grid()
            else:
                scrollbar.grid_remove()

    def _selection_changed(self, _event: tk.Event[Any] | None = None) -> None:
        selection = self.task_tree.selection()
        self.selected_task = self._task_by_iid.get(selection[0]) if selection else None
        self._update_toolbar_state()
        self._render_detail()

    def _update_toolbar_state(self) -> None:
        if not hasattr(self, "edit_selected_button"):
            return
        state = "normal" if self.selected_task is not None else "disabled"
        self.edit_selected_button.configure(state=state)
        self.toggle_selected_button.configure(state=state)
        if self.selected_task is not None:
            self.toggle_selected_button.configure(
                text=(
                    "Mark active"
                    if self.selected_task.get("completed?", False)
                    else "Mark complete"
                )
            )
        else:
            self.toggle_selected_button.configure(text="Toggle status")

    def _set_filter(self, value: str) -> None:
        self.filter_var.set(value)
        self._refresh()

    def _add_task(self) -> None:
        name = self.name_entry.get().strip()
        due_text = self.due_entry.get().strip()
        subject = self.subject_entry.get().strip() or "General"
        points_text = self.points_entry.get().strip()
        if not name:
            self._show_validation_error("Task name is required.")
            self.name_entry.focus_set()
            return
        try:
            due_days = int(due_text)
            points = int(points_text)
            if points < 0:
                raise ValueError
        except ValueError:
            self._show_validation_error(
                "Due days must be a whole number and points must be a "
                "non-negative whole number."
            )
            return

        task: Task = {
            "name": name,
            "due date": due_days,
            "subject": subject,
            "points": points,
            "completed?": False,
        }
        self.tasks.append(task)
        if not self._save_tasks():
            self.tasks.remove(task)
            return
        for entry in (
            self.name_entry,
            self.due_entry,
            self.subject_entry,
            self.points_entry,
        ):
            entry.delete(0, "end")
        self.name_entry.focus_set()
        self.selected_task = task
        self._refresh()
        self._set_status("Assignment added.")

    def _save_selected(self) -> None:
        task = self.selected_task
        if task is None:
            return
        name = self.detail_name.get().strip()
        if not name:
            self._show_validation_error("Task name is required.")
            self.detail_name.focus_set()
            return
        try:
            due_days = int(self.detail_due.get().strip())
            points = int(self.detail_points.get().strip())
            if points < 0:
                raise ValueError
        except ValueError:
            self._show_validation_error(
                "Due days must be a whole number and points must be a "
                "non-negative whole number."
            )
            return

        old_values = dict(task)
        task.update(
            {
                "name": name,
                "due date": due_days,
                "subject": self.detail_subject.get().strip() or "General",
                "points": points,
            }
        )
        if not self._save_tasks():
            task.clear()
            task.update(old_values)
            return
        self._refresh()
        self._set_status("Assignment saved.")

    def _toggle_task(self, task: Task) -> None:
        old_value = bool(task.get("completed?", False))
        task["completed?"] = not old_value
        self.selected_task = task
        if not self._save_tasks():
            task["completed?"] = old_value
            return
        self._refresh()
        self._set_status("Assignment status updated.")

    def _toggle_selected(self) -> None:
        if self.selected_task is not None:
            self._toggle_task(self.selected_task)

    def _toggle_selected_from_keyboard(self, event: tk.Event[Any]) -> str | None:
        widget_class = event.widget.winfo_class().lower()
        if any(part in widget_class for part in ("entry", "text", "button", "menu")):
            return None
        if self.selected_task is not None:
            self._toggle_task(self.selected_task)
            return "break"
        return None

    def _clear_completed(self) -> None:
        completed = [task for task in self.tasks if task.get("completed?", False)]
        if not completed:
            self._set_status("There are no completed assignments.")
            return
        answer = messagebox.askyesno(
            "Clear completed",
            f"Remove {len(completed)} completed assignment(s)?",
            parent=self,
        )
        if not answer:
            return

        old_tasks = self.tasks.copy()
        self.tasks = [task for task in self.tasks if not task.get("completed?", False)]
        self.selected_task = None
        if not self._save_tasks():
            self.tasks = old_tasks
            return
        self._refresh()
        self._set_status(f"Cleared {len(completed)} completed assignment(s).")

    def _delete_selected(self) -> None:
        if self.selected_task is None:
            self._set_status("Select an assignment first.", error=True)
            return
        task = self.selected_task
        if not messagebox.askyesno(
            "Delete assignment",
            f"Delete “{task.get('name', '')}”?",
            parent=self,
        ):
            return
        index = self.tasks.index(task)
        self.tasks.remove(task)
        self.selected_task = None
        if not self._save_tasks():
            self.tasks.insert(index, task)
            self.selected_task = task
            return
        self._refresh()
        self._set_status("Assignment deleted.")

    def _save_tasks(self) -> bool:
        try:
            save_hw(self.tasks)
        except OSError as error:
            self._set_status(f"Could not save homework.json: {error}", error=True)
            messagebox.showerror(
                "Save error",
                f"The task file could not be saved:\n\n{error}",
                parent=self,
            )
            return False
        return True

    def _edit_selected(self) -> None:
        if self.selected_task is None:
            self._set_status("Select an assignment first.", error=True)
            return
        if self._compact_layout:
            self._open_edit_dialog(self.selected_task)
            return
        self.detail_name.focus_set()
        self.detail_name.selection_range(0, "end")

    def _double_click_task(self, event: tk.Event[Any]) -> None:
        iid = self.task_tree.identify_row(event.y)
        if iid and iid in self._task_by_iid:
            self.selected_task = self._task_by_iid[iid]
            self._update_toolbar_state()
            if self._compact_layout:
                self._open_edit_dialog(self.selected_task)
                return
            self._render_detail()
            self.detail_name.focus_set()
            self.detail_name.selection_range(0, "end")

    def _open_edit_dialog(self, task: Task) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Edit assignment")
        dialog.geometry("430x420")
        dialog.minsize(390, 390)
        dialog.configure(bg=COLORS["background"])
        dialog.transient(self)
        dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)

        tk.Label(
            dialog,
            text="Edit assignment",
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Georgia", 19, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 18))

        fields: dict[str, ttk.Entry] = {}
        values = (
            ("Task name", "name", str(task.get("name", ""))),
            ("Due in days", "due date", str(task.get("due date", 0))),
            ("Subject", "subject", str(task.get("subject", "General"))),
            ("Points", "points", str(task.get("points", 0))),
        )
        for index, (label, key, value) in enumerate(values):
            label_row = index * 2 + 1
            tk.Label(
                dialog,
                text=label.upper(),
                bg=COLORS["background"],
                fg=COLORS["muted"],
                font=("TkFixedFont", 8),
                anchor="w",
            ).grid(row=label_row, column=0, sticky="ew", padx=24, pady=(0, 5))
            entry = ttk.Entry(dialog, style="Dark.TEntry")
            entry.insert(0, value)
            entry.grid(
                row=label_row + 1,
                column=0,
                sticky="ew",
                padx=24,
                pady=(0, 10),
            )
            fields[key] = entry

        actions = tk.Frame(dialog, bg=COLORS["background"])
        actions.grid(row=9, column=0, sticky="e", padx=24, pady=(10, 20))
        self._button(actions, "Cancel", dialog.destroy, compact=True).pack(
            side="left",
            padx=(0, 8),
        )

        def save_changes() -> None:
            name = fields["name"].get().strip()
            if not name:
                self._show_validation_error("Task name is required.")
                fields["name"].focus_set()
                return
            try:
                due_days = int(fields["due date"].get().strip())
                points = int(fields["points"].get().strip())
                if points < 0:
                    raise ValueError
            except ValueError:
                self._show_validation_error(
                    "Due days must be a whole number and points must be a "
                    "non-negative whole number."
                )
                return

            old_values = dict(task)
            task.update(
                {
                    "name": name,
                    "due date": due_days,
                    "subject": fields["subject"].get().strip() or "General",
                    "points": points,
                }
            )
            if not self._save_tasks():
                task.clear()
                task.update(old_values)
                return
            self.selected_task = task
            dialog.destroy()
            self._refresh()
            self._set_status("Assignment saved.")

        self._button(
            actions,
            "✓  Save changes",
            save_changes,
            primary=True,
            compact=True,
        ).pack(side="left")
        fields["name"].focus_set()
        fields["name"].selection_range(0, "end")
        dialog.bind("<Return>", lambda _event: save_changes())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())

    def _show_context_menu(self, event: tk.Event[Any]) -> None:
        iid = self.task_tree.identify_row(event.y)
        if not iid or iid not in self._task_by_iid:
            return
        self.selected_task = self._task_by_iid[iid]
        self.task_tree.selection_set(iid)
        self._render_detail()
        menu = tk.Menu(
            self,
            tearoff=False,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["selected"],
            activeforeground=COLORS["text"],
        )
        menu.add_command(label="Edit assignment", command=self._edit_selected)
        menu.add_command(
            label="Toggle completion",
            command=self._toggle_selected,
        )
        menu.add_separator()
        menu.add_command(label="Delete assignment", command=self._delete_selected)
        menu.tk_popup(event.x_root, event.y_root)

    def _clear_selection(self) -> None:
        self.selected_task = None
        self.task_tree.selection_remove(self.task_tree.selection())
        self._update_toolbar_state()
        self._render_detail()

    def _drag_start(self, event: tk.Event[Any]) -> None:
        self._drag_iid = self.task_tree.identify_row(event.y)
        self._drag_start_y = event.y
        self._dragging = False

    def _drag_motion(self, event: tk.Event[Any]) -> None:
        if self._drag_iid and abs(event.y - self._drag_start_y) > 7:
            self._dragging = True

    def _drag_end(self, event: tk.Event[Any]) -> None:
        source_iid = self._drag_iid
        was_dragging = self._dragging
        self._drag_iid = None
        self._dragging = False
        if not was_dragging or source_iid not in self._task_by_iid:
            return

        moved_task = self._task_by_iid[source_iid]
        visible = self._visible_tasks()
        remaining = [task for task in visible if task is not moved_task]
        target_iid = self.task_tree.identify_row(event.y)
        insert_at = len(remaining)
        if target_iid in self._task_by_iid:
            target_task = self._task_by_iid[target_iid]
            if target_task in remaining:
                insert_at = remaining.index(target_task)
                bounds = self.task_tree.bbox(target_iid)
                if bounds and event.y > bounds[1] + bounds[3] / 2:
                    insert_at += 1
        remaining.insert(insert_at, moved_task)

        visible_ids = {id(task) for task in visible}
        positions = [
            index for index, task in enumerate(self.tasks) if id(task) in visible_ids
        ]
        old_tasks = self.tasks.copy()
        for position, task in zip(positions, remaining):
            self.tasks[position] = task
        self.selected_task = moved_task
        if not self._save_tasks():
            self.tasks = old_tasks
            return
        self._refresh()
        self._set_status("Assignment order updated.")

    def _focus_new_task(self) -> None:
        self.name_entry.focus_set()

    def _focus_search(self) -> None:
        self.search_entry.focus_set()
        self.search_entry.selection_range(0, "end")

    def _show_validation_error(self, message: str) -> None:
        messagebox.showerror("Invalid assignment", message, parent=self)

    def _set_status(self, message: str, *, error: bool = False) -> None:
        if not hasattr(self, "status_label"):
            return
        if self._status_after_id is not None:
            self.after_cancel(self._status_after_id)
            self._status_after_id = None
        self.status_label.configure(
            text=message,
            fg=COLORS["red"] if error else COLORS["green"],
        )
        if message != "Saved locally":
            self._status_after_id = self.after(
                5000,
                lambda: self.status_label.configure(
                    text="Saved locally",
                    fg=COLORS["muted"],
                ),
            )

    def _show_help(self) -> None:
        messagebox.showinfo(
            "Keyboard shortcuts",
            "Ctrl+N  New assignment\n"
            "Ctrl+F  Search assignments\n"
            "Space  Toggle selected assignment\n"
            "F2  Edit selected assignment\n"
            "Delete  Delete selected assignment\n"
            "Ctrl+Shift+D  Clear completed assignments",
            parent=self,
        )

    def _show_about(self) -> None:
        messagebox.showinfo(
            "About Task Tracker",
            "Task Tracker\nA native Tkinter homework list saved in homework.json.",
            parent=self,
        )


def main() -> None:
    app = TaskTracker()
    app.mainloop()


if __name__ == "__main__":
    main()