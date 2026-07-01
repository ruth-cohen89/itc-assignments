import json
from datetime import datetime, timezone
from typing import Optional

from todo.domain import Task


MIN_TITLE_LENGTH = 3


def validate_title(title: str) -> Optional[str]:
    """Return an error string or None if title is valid."""
    trimmed = title.strip()
    if len(trimmed) < MIN_TITLE_LENGTH:
        return f"Title must be at least {MIN_TITLE_LENGTH} characters."
    return None


def check_duplicate_title(
    new_title: str,
    existing_tasks: list,
    exclude_id: Optional[str] = None,
) -> bool:
    """Return True if new_title duplicates an existing task (case-insensitive)."""
    lower = new_title.strip().lower()
    for task in existing_tasks:
        if exclude_id and task.id == exclude_id:
            continue
        if task.title.lower() == lower:
            return True
    return False


def _parse_iso(value: str) -> Optional[datetime]:
    """Parse an ISO-8601 string; return timezone-aware UTC datetime or None on failure."""
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        # Naive datetimes (no tzinfo) are assumed to be UTC.
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, AttributeError):
        return None


def validate_import(raw_json: str) -> tuple:
    """
    Parse and validate an import payload.

    Returns (tasks_or_None, skip_log):
      - tasks_or_None is None when the JSON itself is invalid (caller keeps current state).
      - tasks_or_None is a list[Task] (possibly empty) for valid JSON.
      - skip_log is a list[str] describing skipped entries.
    """
    skip_log: list[str] = []

    try:
        data = json.loads(raw_json)
    except (json.JSONDecodeError, TypeError):
        skip_log.append("invalid JSON")
        return None, skip_log

    if not isinstance(data, dict):
        skip_log.append("invalid schema: top-level must be an object")
        return [], skip_log

    if data.get("version") != 1:
        skip_log.append("invalid schema: version must be 1")
        return [], skip_log

    raw_tasks = data.get("tasks")
    if not isinstance(raw_tasks, list):
        skip_log.append("invalid schema: 'tasks' must be an array")
        return [], skip_log

    now_utc = datetime.now(timezone.utc)
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    tasks: list[Task] = []

    for i, item in enumerate(raw_tasks):
        label = f"task[{i}]"

        if not isinstance(item, dict):
            skip_log.append(f"{label}: invalid schema (not an object)")
            continue

        # Required fields and types
        id_ = item.get("id")
        title = item.get("title")
        completed = item.get("completed")
        pinned = item.get("pinned")
        created_at = item.get("createdAt")

        if not isinstance(id_, str) or not id_.strip():
            skip_log.append(f"{label}: missing or invalid 'id'")
            continue
        if not isinstance(title, str):
            skip_log.append(f"{label}: missing or invalid 'title'")
            continue
        if not isinstance(completed, bool):
            skip_log.append(f"{label}: missing or invalid 'completed'")
            continue
        if not isinstance(pinned, bool):
            skip_log.append(f"{label}: missing or invalid 'pinned'")
            continue
        if not isinstance(created_at, str):
            skip_log.append(f"{label}: missing or invalid 'createdAt'")
            continue

        # Title validation
        title_error = validate_title(title)
        if title_error:
            skip_log.append(f"{label}: invalid title — {title_error}")
            continue

        trimmed_title = title.strip()

        # Duplicate id
        if id_ in seen_ids:
            skip_log.append(f"{label}: duplicate id '{id_}'")
            continue

        # Duplicate title (case-insensitive)
        if trimmed_title.lower() in seen_titles:
            skip_log.append(f"{label}: duplicate title '{trimmed_title}'")
            continue

        # Parse createdAt
        dt = _parse_iso(created_at)
        if dt is None:
            skip_log.append(f"{label}: invalid 'createdAt' format")
            continue

        # Future createdAt → replace with now
        if dt > now_utc:
            skip_log.append(f"{label}: future 'createdAt' replaced with now")
            created_at = now_utc.isoformat()

        seen_ids.add(id_)
        seen_titles.add(trimmed_title.lower())
        tasks.append(
            Task(
                id=id_,
                title=trimmed_title,
                completed=completed,
                pinned=pinned,
                createdAt=created_at,
            )
        )

    return tasks, skip_log
