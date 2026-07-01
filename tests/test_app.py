import pytest
import app as app_module
from app import app as flask_app


@pytest.fixture(autouse=True)
def reset_state():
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
