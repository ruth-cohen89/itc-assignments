"""Integration tests for Flask HTTP routes."""
import json


def _j(res):
    return json.loads(res.data)


# ── GET /api/tasks ───────────────────────────────────────────────

def test_get_tasks_empty(client):
    res = client.get('/api/tasks')
    assert res.status_code == 200
    data = _j(res)
    assert data["tasks"] == []
    assert data["canUndo"] is False
    assert data["canRedo"] is False


# ── POST /api/tasks ──────────────────────────────────────────────

def test_post_task_valid(client):
    res = client.post('/api/tasks', json={"title": "My task"})
    assert res.status_code == 201
    data = _j(res)
    assert data["task"]["title"] == "My task"


def test_post_task_short_title(client):
    res = client.post('/api/tasks', json={"title": "ab"})
    assert res.status_code == 400
    assert "error" in _j(res)


def test_post_task_duplicate(client):
    client.post('/api/tasks', json={"title": "Same"})
    res = client.post('/api/tasks', json={"title": "same"})
    assert res.status_code == 400


def test_post_task_empty_body(client):
    res = client.post('/api/tasks', json={})
    assert res.status_code == 400


# ── PUT /api/tasks/<id> ──────────────────────────────────────────

def test_put_task_valid(client):
    r = client.post('/api/tasks', json={"title": "Original"})
    tid = _j(r)["task"]["id"]
    res = client.put(f'/api/tasks/{tid}', json={"title": "Updated"})
    assert res.status_code == 200
    assert _j(res)["task"]["title"] == "Updated"


def test_put_task_duplicate(client):
    client.post('/api/tasks', json={"title": "Task One"})
    r2 = client.post('/api/tasks', json={"title": "Task Two"})
    tid2 = _j(r2)["task"]["id"]
    res = client.put(f'/api/tasks/{tid2}', json={"title": "task one"})
    assert res.status_code == 400


def test_put_nonexistent(client):
    res = client.put('/api/tasks/bad-id', json={"title": "Anything valid"})
    assert res.status_code == 400


# ── DELETE /api/tasks/<id> ───────────────────────────────────────

def test_delete_task(client):
    r = client.post('/api/tasks', json={"title": "Bye"})
    tid = _j(r)["task"]["id"]
    res = client.delete(f'/api/tasks/{tid}')
    assert res.status_code == 200
    assert _j(res)["ok"] is True


def test_delete_nonexistent(client):
    res = client.delete('/api/tasks/no-such-id')
    assert res.status_code == 404


# ── POST /api/tasks/<id>/toggle ──────────────────────────────────

def test_toggle_task(client):
    r = client.post('/api/tasks', json={"title": "Toggle me"})
    tid = _j(r)["task"]["id"]
    res = client.post(f'/api/tasks/{tid}/toggle')
    assert res.status_code == 200
    assert _j(res)["task"]["completed"] is True


def test_toggle_nonexistent(client):
    res = client.post('/api/tasks/bad/toggle')
    assert res.status_code == 404


# ── POST /api/tasks/<id>/pin ─────────────────────────────────────

def test_pin_task(client):
    r = client.post('/api/tasks', json={"title": "Pin me"})
    tid = _j(r)["task"]["id"]
    res = client.post(f'/api/tasks/{tid}/pin')
    assert res.status_code == 200
    assert _j(res)["task"]["pinned"] is True


# ── Undo / Redo routes ───────────────────────────────────────────

def test_undo_route(client):
    client.post('/api/tasks', json={"title": "Undo target"})
    res = client.post('/api/undo')
    assert res.status_code == 200
    data = _j(res)
    assert data["tasks"] == []


def test_redo_route(client):
    client.post('/api/tasks', json={"title": "Redo target"})
    client.post('/api/undo')
    res = client.post('/api/redo')
    assert res.status_code == 200
    data = _j(res)
    assert len(data["tasks"]) == 1


# ── Export ───────────────────────────────────────────────────────

def test_export_route(client):
    client.post('/api/tasks', json={"title": "Exportable"})
    res = client.get('/api/export')
    assert res.status_code == 200
    assert res.content_type == 'application/json'
    assert 'attachment' in res.headers.get('Content-Disposition', '')
    data = json.loads(res.data)
    assert data["version"] == 1
    assert len(data["tasks"]) == 1
    task = data["tasks"][0]
    assert set(task.keys()) == {"id", "title", "completed", "pinned", "createdAt"}


# ── Import ───────────────────────────────────────────────────────

def test_import_route_valid(client):
    payload = json.dumps({"version": 1, "tasks": [
        {"id": "z1", "title": "Imported", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00+00:00"}
    ]})
    res = client.post('/api/import', json={"json": payload})
    assert res.status_code == 200
    data = _j(res)
    assert len(data["tasks"]) == 1


def test_import_route_invalid_json_keeps_state(client):
    client.post('/api/tasks', json={"title": "Pre-existing"})
    res = client.post('/api/import', json={"json": "not valid json!!"})
    assert res.status_code == 200
    data = _j(res)
    # Current state preserved
    assert len(data["tasks"]) == 1
    assert data["tasks"][0]["title"] == "Pre-existing"
    assert "invalid JSON" in data["skipped"]


def test_import_route_missing_json_field(client):
    res = client.post('/api/import', json={})
    assert res.status_code == 200
    # Empty string treated as invalid JSON
    data = _j(res)
    assert "skipped" in data


# ── Seed ─────────────────────────────────────────────────────────

def test_seed_route(client):
    res = client.post('/api/seed')
    assert res.status_code == 200
    data = _j(res)
    assert len(data["tasks"]) == 1000


# ── HTML route ───────────────────────────────────────────────────

def test_index_route(client):
    res = client.get('/')
    assert res.status_code == 200
    assert b'Todo' in res.data
