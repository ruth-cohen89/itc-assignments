import json

import pytest
import app as app_module
from app import app as flask_app


@pytest.fixture(autouse=True)
def reset_state(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "TASKS_FILE", str(tmp_path / "tasks.json"))
    app_module.tasks.clear()
    app_module.next_id = 1
    yield
    app_module.tasks.clear()
    app_module.next_id = 1


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


# --- Add task ---

def test_add_valid_task(client):
    client.post("/add", data={"text": "Buy milk", "filter": "all"})
    assert len(app_module.tasks) == 1
    assert app_module.tasks[0]["text"] == "Buy milk"
    assert app_module.tasks[0]["completed"] is False


def test_add_empty_task_rejected(client):
    client.post("/add", data={"text": "", "filter": "all"})
    assert len(app_module.tasks) == 0


def test_add_whitespace_task_rejected(client):
    client.post("/add", data={"text": "   ", "filter": "all"})
    assert len(app_module.tasks) == 0


def test_add_empty_redirects_with_error(client):
    rv = client.post("/add", data={"text": "", "filter": "all"})
    assert rv.status_code == 302
    assert "error=1" in rv.headers["Location"]


# --- Toggle task ---

def test_toggle_marks_completed(client):
    client.post("/add", data={"text": "Buy milk", "filter": "all"})
    task_id = app_module.tasks[0]["id"]
    client.post(f"/toggle/{task_id}", data={"filter": "all"})
    assert app_module.tasks[0]["completed"] is True


def test_toggle_twice_returns_to_active(client):
    client.post("/add", data={"text": "Buy milk", "filter": "all"})
    task_id = app_module.tasks[0]["id"]
    client.post(f"/toggle/{task_id}", data={"filter": "all"})
    client.post(f"/toggle/{task_id}", data={"filter": "all"})
    assert app_module.tasks[0]["completed"] is False


# --- Edit task ---

def test_edit_updates_text(client):
    client.post("/add", data={"text": "Buy milk", "filter": "all"})
    task_id = app_module.tasks[0]["id"]
    client.post(f"/edit/{task_id}", data={"text": "Buy oat milk", "filter": "all"})
    assert app_module.tasks[0]["text"] == "Buy oat milk"


def test_edit_empty_text_rejected(client):
    client.post("/add", data={"text": "Buy milk", "filter": "all"})
    task_id = app_module.tasks[0]["id"]
    rv = client.post(f"/edit/{task_id}", data={"text": "", "filter": "all"})
    assert rv.status_code == 200  # re-renders edit page with error
    assert app_module.tasks[0]["text"] == "Buy milk"  # unchanged


def test_edit_whitespace_text_rejected(client):
    client.post("/add", data={"text": "Buy milk", "filter": "all"})
    task_id = app_module.tasks[0]["id"]
    client.post(f"/edit/{task_id}", data={"text": "   ", "filter": "all"})
    assert app_module.tasks[0]["text"] == "Buy milk"  # unchanged


# --- Sorting ---

def test_sort_alpha_orders_case_insensitively(client):
    client.post("/add", data={"text": "banana", "filter": "all", "sort": "default"})
    client.post("/add", data={"text": "Apple", "filter": "all", "sort": "default"})
    client.post("/add", data={"text": "cherry", "filter": "all", "sort": "default"})
    rv = client.get("/?sort=alpha")
    body = rv.get_data(as_text=True)
    assert body.index("Apple") < body.index("banana") < body.index("cherry")


def test_sort_status_puts_active_before_completed_and_is_stable(client):
    client.post("/add", data={"text": "Task A", "filter": "all", "sort": "default"})
    client.post("/add", data={"text": "Task B", "filter": "all", "sort": "default"})
    client.post("/add", data={"text": "Task C", "filter": "all", "sort": "default"})
    b_id = app_module.tasks[1]["id"]
    client.post(f"/toggle/{b_id}", data={"filter": "all", "sort": "default"})
    rv = client.get("/?sort=status")
    body = rv.get_data(as_text=True)
    assert body.index("Task A") < body.index("Task B")
    assert body.index("Task C") < body.index("Task B")
    assert body.index("Task A") < body.index("Task C")


def test_completed_filter_with_default_sort_preserves_insertion_order(client):
    client.post("/add", data={"text": "First", "filter": "all", "sort": "default"})
    client.post("/add", data={"text": "Second", "filter": "all", "sort": "default"})
    for t in app_module.tasks:
        client.post(f"/toggle/{t['id']}", data={"filter": "all", "sort": "default"})
    rv = client.get("/?filter=completed&sort=default")
    body = rv.get_data(as_text=True)
    assert body.index("First") < body.index("Second")


def test_completed_filter_with_zero_matches_shows_empty_state(client):
    client.post("/add", data={"text": "Only task", "filter": "all", "sort": "default"})
    rv = client.get("/?filter=completed&sort=alpha")
    assert b"No tasks here." in rv.data


def test_add_preserves_sort_param_on_redirect(client):
    rv = client.post("/add", data={"text": "Task", "filter": "active", "sort": "alpha"})
    assert "sort=alpha" in rv.headers["Location"]
    assert "filter=active" in rv.headers["Location"]


# --- Persistence ---

def test_save_tasks_writes_valid_json(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "TASKS_FILE", str(tmp_path / "tasks.json"))
    app_module.tasks.clear()
    app_module.tasks.append({"id": 1, "text": "Sample", "completed": False})
    app_module.save_tasks()

    with open(tmp_path / "tasks.json") as f:
        data = json.load(f)
    assert data == [{"id": 1, "text": "Sample", "completed": False}]


def test_load_tasks_restores_list_and_next_id(tmp_path, monkeypatch):
    tasks_file = tmp_path / "tasks.json"
    tasks_file.write_text(json.dumps([{"id": 3, "text": "Old task", "completed": True}]))
    monkeypatch.setattr(app_module, "TASKS_FILE", str(tasks_file))
    loaded, next_id = app_module.load_tasks()
    assert loaded == [{"id": 3, "text": "Old task", "completed": True}]
    assert next_id == 4


def test_load_tasks_handles_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "TASKS_FILE", str(tmp_path / "does_not_exist.json"))
    loaded, next_id = app_module.load_tasks()
    assert loaded == []
    assert next_id == 1


def test_load_tasks_handles_invalid_json(tmp_path, monkeypatch):
    tasks_file = tmp_path / "tasks.json"
    tasks_file.write_text("{not valid json!!!")
    monkeypatch.setattr(app_module, "TASKS_FILE", str(tasks_file))
    loaded, next_id = app_module.load_tasks()
    assert loaded == []
    assert next_id == 1


def test_load_tasks_handles_empty_file(tmp_path, monkeypatch):
    tasks_file = tmp_path / "tasks.json"
    tasks_file.write_text("")
    monkeypatch.setattr(app_module, "TASKS_FILE", str(tasks_file))
    loaded, next_id = app_module.load_tasks()
    assert loaded == []
    assert next_id == 1
