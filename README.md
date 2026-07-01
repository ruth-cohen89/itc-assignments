# Todo Lite

A minimal todo app prototype.

**Stack:** Python + Flask, server-rendered HTML
**Storage:** In-memory only — tasks reset when the app stops

## Run

```bash
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000

## Test

```bash
pytest tests/
```

## Demo

- Add a task using the text input and Add button
- Mark a task done (or undo it) with the Done/Undo button
- Edit a task's text with the Edit button
- Filter the list by All, Active, or Completed
