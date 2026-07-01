# Todo++ Pro

A robust single-user in-memory todo app built with Python + Flask.

## Requirements
- Python 3.11+
- Flask >= 3.0

## Install
```bash
cd todo-pro-flask
pip install -r requirements.txt
```

## Run
```bash
python app.py
```
Open http://localhost:5001

## Test
```bash
pytest
```

## Demo Steps
1. Add a task with the input box (Enter or Add button)
2. Try adding a duplicate or a short title — see inline error
3. Click a task title to edit inline; press Esc to cancel or Enter to save
4. Toggle, Pin, Delete tasks using the row buttons
5. Use All / Active / Completed filter tabs (clears search)
6. Press `/` to focus search; type to filter; Esc to clear
7. Use ↑↓ to navigate, Space to toggle the selected task
8. Press Ctrl+Z to undo, Ctrl+Shift+Z to redo
9. Click Export JSON to download current state
10. Click Import JSON and choose a .json file to replace state
11. Click Seed 1000 — watch latency log for sub-100 ms operations

## Ordering Rule
Pinned tasks appear before unpinned. Within each group: active tasks are sorted by createdAt ascending; completed tasks appear after active ones, ordered by the time they were completed.

## AI Usage Note
- **Prompts used:** Full specification provided in a single detailed planning prompt; follow-up prompts applied corrections (port, import behaviour, test alignment).
- **What didn't work out of the box:** The initial plan proposed using CORS; this was unnecessary and removed after review.
- **Bug found & debugged:** The inline-edit `blur` handler fired before the `Enter` keydown handler in some browsers, causing double-submit. Fixed with a `committed` flag and a `setTimeout` delay on blur.
- **Prompt iteration example:** The import behaviour description was ambiguous — "invalid JSON returns empty list" was corrected to "invalid JSON keeps current state unchanged", which required updating both the service, validation return value, and three test cases.
- **Time breakdown:** AI generation ~70% | Manual review + debugging ~20% | Test tuning ~10%
