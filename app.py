import json
import os

from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

TASKS_FILE = "tasks.json"

SORT_MODES = ("default", "alpha", "status")


def load_tasks():
    """Load tasks and derive next_id from disk. Never raises."""
    if not os.path.exists(TASKS_FILE):
        return [], 1
    try:
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError, ValueError):
        return [], 1

    if not isinstance(data, list):
        return [], 1

    loaded = [
        {"id": item["id"], "text": item["text"], "completed": bool(item.get("completed", False))}
        for item in data
        if isinstance(item, dict) and "id" in item and "text" in item
    ]
    return loaded, max((t["id"] for t in loaded), default=0) + 1


def save_tasks():
    """Best-effort save; do not crash the request on write failure."""
    try:
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=2)
    except OSError:
        pass


def sort_tasks(tasks, mode):
    if mode == "alpha":
        return sorted(tasks, key=lambda t: t["text"].casefold())
    if mode == "status":
        return sorted(tasks, key=lambda t: t["completed"])
    return list(tasks)


tasks, next_id = load_tasks()


@app.route("/")
def index():
    filter_param = request.args.get("filter", "all")
    sort_param = request.args.get("sort", "default")
    error = request.args.get("error", "0")

    if filter_param == "active":
        visible = [t for t in tasks if not t["completed"]]
    elif filter_param == "completed":
        visible = [t for t in tasks if t["completed"]]
    else:
        filter_param = "all"
        visible = tasks

    if sort_param not in SORT_MODES:
        sort_param = "default"
    visible = sort_tasks(visible, sort_param)

    return render_template(
        "index.html",
        tasks=visible,
        current_filter=filter_param,
        current_sort=sort_param,
        error=error == "1",
    )


@app.route("/add", methods=["POST"])
def add():
    global next_id
    text = request.form.get("text", "").strip()
    filter_param = request.form.get("filter", "all")
    sort_param = request.form.get("sort", "default")

    if not text:
        return redirect(url_for("index", filter=filter_param, sort=sort_param, error=1))

    tasks.append({"id": next_id, "text": text, "completed": False})
    next_id += 1
    save_tasks()
    return redirect(url_for("index", filter=filter_param, sort=sort_param))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle(task_id):
    filter_param = request.form.get("filter", "all")
    sort_param = request.form.get("sort", "default")
    for t in tasks:
        if t["id"] == task_id:
            t["completed"] = not t["completed"]
            break
    save_tasks()
    return redirect(url_for("index", filter=filter_param, sort=sort_param))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit(task_id):
    task = next((t for t in tasks if t["id"] == task_id), None)
    filter_param = request.args.get("filter", request.form.get("filter", "all"))
    sort_param = request.args.get("sort", request.form.get("sort", "default"))

    if task is None:
        return redirect(url_for("index", filter=filter_param, sort=sort_param))

    if request.method == "POST":
        filter_param = request.form.get("filter", "all")
        sort_param = request.form.get("sort", "default")
        text = request.form.get("text", "").strip()
        if not text:
            return render_template(
                "edit.html",
                task=task,
                current_filter=filter_param,
                current_sort=sort_param,
                error=True,
            )
        task["text"] = text
        save_tasks()
        return redirect(url_for("index", filter=filter_param, sort=sort_param))

    return render_template(
        "edit.html",
        task=task,
        current_filter=filter_param,
        current_sort=sort_param,
        error=False,
    )


if __name__ == "__main__":
    app.run(debug=True)
