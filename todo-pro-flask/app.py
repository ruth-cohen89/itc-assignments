import json
from datetime import datetime, timezone

from flask import Flask, jsonify, request, send_file, render_template
import io

from todo.service import TodoService

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

# Single shared service instance (in-memory, single-user)
_service = TodoService()


def get_service() -> TodoService:
    return _service


# ------------------------------------------------------------------ #
# HTML entry point
# ------------------------------------------------------------------ #

@app.route("/")
def index():
    return render_template("index.html")


# ------------------------------------------------------------------ #
# Task CRUD
# ------------------------------------------------------------------ #

@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    return jsonify(get_service().get_tasks())


@app.route("/api/tasks", methods=["POST"])
def create_task():
    body = request.get_json(silent=True) or {}
    title = body.get("title", "")
    task, err = get_service().add_task(title)
    if err:
        return jsonify({"error": err}), 400
    return jsonify({"task": task}), 201


@app.route("/api/tasks/<task_id>", methods=["PUT"])
def update_task(task_id):
    body = request.get_json(silent=True) or {}
    title = body.get("title", "")
    task, err = get_service().edit_task(task_id, title)
    if err:
        return jsonify({"error": err}), 400
    return jsonify({"task": task})


@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    ok, err = get_service().delete_task(task_id)
    if err:
        return jsonify({"error": err}), 404
    return jsonify({"ok": True})


@app.route("/api/tasks/<task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    task, err = get_service().toggle_task(task_id)
    if err:
        return jsonify({"error": err}), 404
    return jsonify({"task": task})


@app.route("/api/tasks/<task_id>/pin", methods=["POST"])
def pin_task(task_id):
    task, err = get_service().pin_task(task_id)
    if err:
        return jsonify({"error": err}), 404
    return jsonify({"task": task})


# ------------------------------------------------------------------ #
# Undo / Redo
# ------------------------------------------------------------------ #

@app.route("/api/undo", methods=["POST"])
def undo():
    return jsonify(get_service().undo())


@app.route("/api/redo", methods=["POST"])
def redo():
    return jsonify(get_service().redo())


# ------------------------------------------------------------------ #
# Import / Export
# ------------------------------------------------------------------ #

@app.route("/api/export", methods=["GET"])
def export_tasks():
    data = get_service().export()
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    filename = f"todos-export-{timestamp}.json"
    return send_file(
        io.BytesIO(payload.encode("utf-8")),
        mimetype="application/json",
        as_attachment=True,
        download_name=filename,
    )


@app.route("/api/import", methods=["POST"])
def import_tasks():
    body = request.get_json(silent=True) or {}
    raw = body.get("json", "")
    if not isinstance(raw, str):
        raw = ""
    result = get_service().import_tasks(raw)
    return jsonify(result)


# ------------------------------------------------------------------ #
# Seed
# ------------------------------------------------------------------ #

@app.route("/api/seed", methods=["POST"])
def seed():
    return jsonify(get_service().seed())


# ------------------------------------------------------------------ #
# Run
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
