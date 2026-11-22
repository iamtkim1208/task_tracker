# Task Tracker

A native Python desktop app for creating, organizing, and completing homework assignments.

## Run & Operate

- Run the `Task Tracker Desktop` workflow, or launch with `python3 gui.py`.
- `python3 -m py_compile gui.py` — check Python syntax.
- Tasks are stored in `homework.json` beside `gui.py`.

## Stack

- Python 3.12
- Native `tkinter` and `ttk` widgets with Python's standard library
- JSON file persistence; no API or database is required by the desktop app

## Where things live

- `gui.py` — desktop interface, task operations, and JSON load/save helpers
- `homework.json` — task data, created beside the app on first save

## Architecture decisions

- Keep the active app native: do not add JavaScript, web UI frameworks, or a server for the task tracker.
- Preserve the existing JSON keys: `name`, `due date`, `subject`, `points`, and `completed?`.
- Keep the previous removals: no slogan label, “Small ritual” card/text, or brand icon beside the app name.
- Existing browser artifacts and workspace files are preserved but are not the active app.

## Product

- Add, search, filter, edit, reorder, complete, and delete assignments.
- Review due dates and points, with changes saved locally.
- Open Analytics to review earned versus possible points, assignment totals, and subject shares.

## User preferences

- Use native Tkinter/ttk for the desktop interface. Do not use JavaScript, TypeScript, React, HTML, CSS, Node.js, or web frameworks for the active app.

## Gotchas

- Run the VNC desktop workflow rather than a browser preview.
- Tkinter requires the full Python build with Tcl/Tk support in this environment.

## Pointers

- The active workflow is `Task Tracker Desktop`.
