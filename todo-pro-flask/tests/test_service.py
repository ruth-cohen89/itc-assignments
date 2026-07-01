"""Unit tests for TodoService, validation, and history."""
import json
import time
from datetime import datetime, timezone, timedelta

import pytest

from todo.service import TodoService, SEED_COUNT


# ── Helpers ────────────────────────────────────────────────────────

def add(svc, title):
    task, err = svc.add_task(title)
    assert err is None, err
    return task


# ── Add ────────────────────────────────────────────────────────────

def test_add_valid(svc):
    task, err = svc.add_task("Buy milk")
    assert err is None
    assert task["title"] == "Buy milk"
    assert task["completed"] is False
    assert task["pinned"] is False
    assert "id" in task
    assert "createdAt" in task


def test_add_trims_title(svc):
    task, err = svc.add_task("  Hello  ")
    assert err is None
    assert task["title"] == "Hello"


def test_add_short_title(svc):
    _, err = svc.add_task("ab")
    assert err is not None
    assert "3" in err


def test_add_empty_title(svc):
    _, err = svc.add_task("")
    assert err is not None


def test_add_duplicate_title_case_insensitive(svc):
    add(svc, "Walk the dog")
    _, err = svc.add_task("walk the dog")
    assert err is not None
    assert "already exists" in err.lower() or "duplicate" in err.lower()


def test_add_duplicate_after_trim(svc):
    add(svc, "Walk the dog")
    _, err = svc.add_task("  Walk the dog  ")
    assert err is not None


# ── Edit ───────────────────────────────────────────────────────────

def test_edit_valid(svc):
    t = add(svc, "Original title")
    updated, err = svc.edit_task(t["id"], "Updated title")
    assert err is None
    assert updated["title"] == "Updated title"


def test_edit_trims(svc):
    t = add(svc, "Original")
    updated, err = svc.edit_task(t["id"], "  New title  ")
    assert err is None
    assert updated["title"] == "New title"


def test_edit_short_title(svc):
    t = add(svc, "Original")
    _, err = svc.edit_task(t["id"], "ab")
    assert err is not None


def test_edit_duplicate_other_task(svc):
    add(svc, "Task One")
    t2 = add(svc, "Task Two")
    _, err = svc.edit_task(t2["id"], "task one")
    assert err is not None


def test_edit_same_title_is_ok(svc):
    t = add(svc, "Keep This")
    updated, err = svc.edit_task(t["id"], "Keep This")
    assert err is None
    assert updated["title"] == "Keep This"


def test_edit_nonexistent(svc):
    _, err = svc.edit_task("nonexistent-id", "Some title")
    assert err is not None


# ── Toggle + ordering ──────────────────────────────────────────────

def test_toggle_completed(svc):
    t = add(svc, "Do laundry")
    updated, err = svc.toggle_task(t["id"])
    assert err is None
    assert updated["completed"] is True


def test_toggle_back_to_active(svc):
    t = add(svc, "Do laundry")
    svc.toggle_task(t["id"])
    updated, err = svc.toggle_task(t["id"])
    assert err is None
    assert updated["completed"] is False


def test_toggle_completed_ordering(svc):
    """Completed task moves behind active ones within its pin group."""
    t1 = add(svc, "Task A")
    t2 = add(svc, "Task B")
    t3 = add(svc, "Task C")
    svc.toggle_task(t1["id"])

    tasks = svc.get_tasks()["tasks"]
    ids = [t["id"] for t in tasks]
    # t1 is now completed; should appear after t2 and t3
    assert ids.index(t1["id"]) > ids.index(t2["id"])
    assert ids.index(t1["id"]) > ids.index(t3["id"])


def test_toggle_pin_status_unchanged_on_toggle(svc):
    t = add(svc, "Important")
    svc.pin_task(t["id"])
    updated, _ = svc.toggle_task(t["id"])
    assert updated["pinned"] is True


# ── Pin / ordering ────────────────────────────────────────────────

def test_pin_ordering(svc):
    t1 = add(svc, "Normal task")
    t2 = add(svc, "Pinned task")
    svc.pin_task(t2["id"])

    tasks = svc.get_tasks()["tasks"]
    ids = [t["id"] for t in tasks]
    assert ids.index(t2["id"]) < ids.index(t1["id"])


def test_unpin(svc):
    t = add(svc, "Will be unpinned")
    svc.pin_task(t["id"])
    updated, _ = svc.pin_task(t["id"])  # toggle again
    assert updated["pinned"] is False


def test_pinned_completed_stays_pinned_and_before_unpinned(svc):
    t_pinned = add(svc, "Pinned task")
    t_normal = add(svc, "Normal task")
    svc.pin_task(t_pinned["id"])
    svc.toggle_task(t_pinned["id"])

    tasks = svc.get_tasks()["tasks"]
    ids = [t["id"] for t in tasks]
    # Even though completed, pinned task still appears before unpinned task
    assert ids.index(t_pinned["id"]) < ids.index(t_normal["id"])


# ── Delete ───────────────────────────────────────────────────────

def test_delete_task(svc):
    t = add(svc, "To delete")
    ok, err = svc.delete_task(t["id"])
    assert ok is True
    assert err is None
    assert len(svc.get_tasks()["tasks"]) == 0


def test_delete_nonexistent(svc):
    ok, err = svc.delete_task("bad-id")
    assert ok is False
    assert err is not None


# ── Filter + Search ──────────────────────────────────────────────

def test_filter_all(svc):
    t1 = add(svc, "Active task")
    t2 = add(svc, "Done task")
    svc.toggle_task(t2["id"])
    tasks = svc.get_tasks()["tasks"]
    assert len(tasks) == 2


def test_filter_logic_active(svc):
    t1 = add(svc, "Active task")
    t2 = add(svc, "Done task")
    svc.toggle_task(t2["id"])
    # Service returns all; filtering is client-side. Verify via task fields.
    tasks = svc.get_tasks()["tasks"]
    active = [t for t in tasks if not t["completed"]]
    assert len(active) == 1
    assert active[0]["id"] == t1["id"]


def test_filter_logic_completed(svc):
    t1 = add(svc, "Active task")
    t2 = add(svc, "Done task")
    svc.toggle_task(t2["id"])
    tasks = svc.get_tasks()["tasks"]
    done = [t for t in tasks if t["completed"]]
    assert len(done) == 1
    assert done[0]["id"] == t2["id"]


# ── Undo / Redo ──────────────────────────────────────────────────

def test_undo_add(svc):
    add(svc, "Temporary")
    svc.undo()
    assert len(svc.get_tasks()["tasks"]) == 0


def test_undo_edit(svc):
    t = add(svc, "Original")
    svc.edit_task(t["id"], "Changed")
    svc.undo()
    tasks = svc.get_tasks()["tasks"]
    assert tasks[0]["title"] == "Original"


def test_undo_delete(svc):
    t = add(svc, "Keep me")
    svc.delete_task(t["id"])
    svc.undo()
    tasks = svc.get_tasks()["tasks"]
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Keep me"


def test_undo_toggle(svc):
    t = add(svc, "Toggle me")
    svc.toggle_task(t["id"])
    svc.undo()
    tasks = svc.get_tasks()["tasks"]
    assert tasks[0]["completed"] is False


def test_undo_pin(svc):
    t = add(svc, "Pin me")
    svc.pin_task(t["id"])
    svc.undo()
    tasks = svc.get_tasks()["tasks"]
    assert tasks[0]["pinned"] is False


def test_redo_chain(svc):
    t = add(svc, "Redo me")
    svc.edit_task(t["id"], "Changed")
    svc.undo()
    svc.redo()
    tasks = svc.get_tasks()["tasks"]
    assert tasks[0]["title"] == "Changed"


def test_undo_when_empty_does_not_crash(svc):
    result = svc.undo()
    assert "tasks" in result


def test_redo_when_empty_does_not_crash(svc):
    result = svc.redo()
    assert "tasks" in result


def test_history_capacity(svc):
    from todo.history import HISTORY_CAPACITY
    for i in range(HISTORY_CAPACITY + 5):
        add(svc, f"Task {i:04d}")
    # Should not crash; undo should work up to capacity times
    for _ in range(HISTORY_CAPACITY):
        svc.undo()
    # After exhausting undo, further undos are no-ops
    result = svc.undo()
    assert result["canUndo"] is False


def test_undo_import(svc):
    add(svc, "Pre-import task")
    payload = json.dumps({"version": 1, "tasks": [
        {"id": "x1", "title": "Imported task", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00+00:00"}
    ]})
    svc.import_tasks(payload)
    svc.undo()
    tasks = svc.get_tasks()["tasks"]
    assert tasks[0]["title"] == "Pre-import task"


# ── Export ───────────────────────────────────────────────────────

def test_export_schema(svc):
    add(svc, "Export me")
    data = svc.export()
    assert data["version"] == 1
    assert isinstance(data["tasks"], list)
    task = data["tasks"][0]
    assert set(task.keys()) == {"id", "title", "completed", "pinned", "createdAt"}


def test_export_no_internal_fields(svc):
    t = add(svc, "Check fields")
    svc.toggle_task(t["id"])
    data = svc.export()
    task = data["tasks"][0]
    assert "completedOrder" not in task


# ── Import ───────────────────────────────────────────────────────

def _valid_import(tasks):
    return json.dumps({"version": 1, "tasks": tasks})


def test_import_valid(svc):
    payload = _valid_import([
        {"id": "a1", "title": "Valid task", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00+00:00"}
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["title"] == "Valid task"


def test_import_invalid_json_keeps_state(svc):
    add(svc, "Existing task")
    result = svc.import_tasks("not json at all!!!")
    # State must be unchanged
    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["title"] == "Existing task"
    assert "invalid JSON" in result["skipped"]


def test_import_skips_missing_fields(svc):
    payload = _valid_import([
        {"id": "b1", "title": "Good task", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00+00:00"},
        {"id": "b2"},  # missing most fields
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 1
    assert len(result["skipped"]) == 1


def test_import_skips_short_title(svc):
    payload = _valid_import([
        {"id": "c1", "title": "ab", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00+00:00"},
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 0
    assert len(result["skipped"]) == 1


def test_import_skips_duplicate_titles(svc):
    payload = _valid_import([
        {"id": "d1", "title": "Same Title", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00+00:00"},
        {"id": "d2", "title": "same title", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:01:00+00:00"},
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["id"] == "d1"
    assert any("duplicate title" in s for s in result["skipped"])


def test_import_skips_duplicate_ids(svc):
    payload = _valid_import([
        {"id": "e1", "title": "First One", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00+00:00"},
        {"id": "e1", "title": "Second One", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:01:00+00:00"},
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["title"] == "First One"
    assert any("duplicate id" in s for s in result["skipped"])


def test_import_future_created_at_replaced(svc):
    future = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
    payload = _valid_import([
        {"id": "f1", "title": "Future task", "completed": False,
         "pinned": False, "createdAt": future},
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 1
    task_time = datetime.fromisoformat(result["tasks"][0]["createdAt"].replace("Z", "+00:00"))
    assert task_time <= datetime.now(timezone.utc)
    assert any("future" in s for s in result["skipped"])


def test_import_wrong_version(svc):
    payload = json.dumps({"version": 2, "tasks": []})
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 0
    assert len(result["skipped"]) > 0


def test_import_not_object(svc):
    payload = json.dumps([1, 2, 3])
    result = svc.import_tasks(payload)
    assert "tasks" in result


def test_import_naive_created_at_does_not_crash(svc):
    """Naive ISO datetime (no timezone) must not crash the comparison with now_utc."""
    payload = _valid_import([
        {"id": "g1", "title": "Naive date task", "completed": False,
         "pinned": False, "createdAt": "2024-01-01T00:00:00"},
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["title"] == "Naive date task"


def test_import_naive_future_created_at_replaced(svc):
    """A naive future timestamp is treated as UTC and replaced with now."""
    far_future = "2099-12-31T23:59:59"
    payload = _valid_import([
        {"id": "g2", "title": "Future naive task", "completed": False,
         "pinned": False, "createdAt": far_future},
    ])
    result = svc.import_tasks(payload)
    assert len(result["tasks"]) == 1
    assert any("future" in s for s in result["skipped"])


# ── Seed ─────────────────────────────────────────────────────────

def test_seed_creates_1000(svc):
    result = svc.seed()
    assert len(result["tasks"]) == SEED_COUNT


def test_seed_is_undoable(svc):
    add(svc, "Before seed")
    svc.seed()
    svc.undo()
    tasks = svc.get_tasks()["tasks"]
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Before seed"


def test_can_undo_redo_flags(svc):
    result = svc.get_tasks()
    assert result["canUndo"] is False
    assert result["canRedo"] is False
    add(svc, "Something")
    result = svc.get_tasks()
    assert result["canUndo"] is True
