import copy
import uuid
from datetime import datetime, timezone
from typing import Optional

from todo.domain import Task
from todo.history import History
from todo.validation import (
    check_duplicate_title,
    validate_import,
    validate_title,
)

SEED_COUNT = 1000


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sort_key(task: Task):
    """
    Canonical ordering:
      1. Pinned tasks before unpinned.
      2. Within each pin group: active tasks before completed.
      3. Active tasks: sorted by createdAt ascending.
      4. Completed tasks: sorted by completedOrder ascending.
    """
    return (
        0 if task.pinned else 1,
        0 if not task.completed else 1,
        task.completedOrder if task.completed else 0,
        task.createdAt,
    )


class TodoService:
    def __init__(self):
        self._tasks: list[Task] = []
        self._history = History()
        self._completion_counter: int = 0

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _find(self, task_id: str) -> Optional[Task]:
        for t in self._tasks:
            if t.id == task_id:
                return t
        return None

    def _sorted(self) -> list[Task]:
        return sorted(self._tasks, key=_sort_key)

    def _snapshot(self) -> None:
        self._history.push(self._tasks)

    def _restore(self, saved: list[Task]) -> None:
        self._tasks = saved
        # Recalculate completion counter to stay consistent after restore
        orders = [t.completedOrder for t in self._tasks if t.completedOrder is not None]
        self._completion_counter = max(orders, default=0)

    def _state_response(self) -> dict:
        return {
            "tasks": [t.to_dict() for t in self._sorted()],
            "canUndo": self._history.can_undo,
            "canRedo": self._history.can_redo,
        }

    # ------------------------------------------------------------------ #
    # Public read
    # ------------------------------------------------------------------ #

    def get_tasks(self) -> dict:
        return self._state_response()

    # ------------------------------------------------------------------ #
    # Mutations
    # ------------------------------------------------------------------ #

    def add_task(self, title: str) -> tuple:
        """Return (task_dict, error_str). One of them is None."""
        trimmed = title.strip()
        err = validate_title(trimmed)
        if err:
            return None, err
        if check_duplicate_title(trimmed, self._tasks):
            return None, "A task with that title already exists."

        self._snapshot()
        task = Task(id=str(uuid.uuid4()), title=trimmed, createdAt=_now_iso())
        self._tasks.append(task)
        return task.to_dict(), None

    def edit_task(self, task_id: str, title: str) -> tuple:
        task = self._find(task_id)
        if task is None:
            return None, "Task not found."
        trimmed = title.strip()
        err = validate_title(trimmed)
        if err:
            return None, err
        if check_duplicate_title(trimmed, self._tasks, exclude_id=task_id):
            return None, "A task with that title already exists."

        self._snapshot()
        task.title = trimmed
        return task.to_dict(), None

    def delete_task(self, task_id: str) -> tuple:
        task = self._find(task_id)
        if task is None:
            return False, "Task not found."
        self._snapshot()
        self._tasks = [t for t in self._tasks if t.id != task_id]
        return True, None

    def toggle_task(self, task_id: str) -> tuple:
        task = self._find(task_id)
        if task is None:
            return None, "Task not found."
        self._snapshot()
        task.completed = not task.completed
        if task.completed:
            self._completion_counter += 1
            task.completedOrder = self._completion_counter
        else:
            task.completedOrder = None
        return task.to_dict(), None

    def pin_task(self, task_id: str) -> tuple:
        task = self._find(task_id)
        if task is None:
            return None, "Task not found."
        self._snapshot()
        task.pinned = not task.pinned
        return task.to_dict(), None

    # ------------------------------------------------------------------ #
    # Undo / Redo
    # ------------------------------------------------------------------ #

    def undo(self) -> dict:
        saved = self._history.undo(self._tasks)
        if saved is not None:
            self._restore(saved)
        return self._state_response()

    def redo(self) -> dict:
        saved = self._history.redo(self._tasks)
        if saved is not None:
            self._restore(saved)
        return self._state_response()

    # ------------------------------------------------------------------ #
    # Import / Export
    # ------------------------------------------------------------------ #

    def export(self) -> dict:
        return {
            "version": 1,
            "tasks": [t.to_dict() for t in self._sorted()],
        }

    def import_tasks(self, raw_json: str) -> dict:
        tasks, skip_log = validate_import(raw_json)

        if tasks is None:
            # Invalid JSON — keep current state unchanged
            result = self._state_response()
            result["skipped"] = skip_log
            return result

        # Valid JSON (possibly empty list) — replace state as one undoable step
        self._snapshot()
        self._tasks = tasks
        self._completion_counter = 0
        # Restore completedOrder for imported completed tasks
        for task in self._tasks:
            if task.completed:
                self._completion_counter += 1
                task.completedOrder = self._completion_counter

        result = self._state_response()
        result["skipped"] = skip_log
        return result

    # ------------------------------------------------------------------ #
    # Seed
    # ------------------------------------------------------------------ #

    def seed(self) -> dict:
        self._snapshot()
        self._tasks = []
        self._completion_counter = 0
        base_time = datetime.now(timezone.utc)
        for i in range(SEED_COUNT):
            ts = base_time.replace(microsecond=i).isoformat()
            self._tasks.append(
                Task(
                    id=str(uuid.uuid4()),
                    title=f"Seeded task {i + 1:04d}",
                    createdAt=ts,
                )
            )
        return self._state_response()

    # ------------------------------------------------------------------ #
    # Test / reset helper
    # ------------------------------------------------------------------ #

    def reset(self) -> None:
        self._tasks = []
        self._history.reset()
        self._completion_counter = 0
