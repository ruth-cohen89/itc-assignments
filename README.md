# Todo Lite

A minimal todo app prototype with sorting and optional local persistence.

**Stack:** Python + Flask, server-rendered HTML (no JS, no database, no external services)
**Storage:** In-memory by default; optional local JSON file persistence (see below)

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Open http://localhost:5000

## Test

```bash
pytest tests/
```

## Features

- Add, edit, and toggle (done/undo) tasks
- Required text validation on add and edit
- Filter by All / Active / Completed
- Sort by date added (default), alphabetically (A-Z), or by status (active first)
- Filter and sort selections are preserved across add/toggle/edit actions, and work together (e.g. Active filter + A-Z sort shows only active tasks, sorted alphabetically)
- Keyboard-accessible controls and aria-labels throughout

## Persistence (bonus, optional)

This is an added bonus feature beyond the original MVP requirement, not part of
the core spec. Tasks are saved to a local `tasks.json` file after every add,
toggle, or successful edit, and are reloaded automatically the next time
`python app.py` starts. If `tasks.json` is missing, empty, or contains invalid
JSON, the app safely starts with an empty task list instead of crashing.
Delete `tasks.json` at any time to reset to a clean slate.

## Demo checklist

1. Add two tasks
2. Toggle one task completed
3. Switch between All / Active / Completed filters
4. Edit a task's text
5. Change the sort mode (date added / A-Z / by status)
6. Restart the app (stop and run `python app.py` again) and confirm tasks persist from `tasks.json`
