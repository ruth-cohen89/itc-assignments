import copy
from collections import deque

HISTORY_CAPACITY = 20


class History:
    """
    Full-state snapshot undo/redo.
    Each entry is a deep-copy of the task list at a point in time.
    """

    def __init__(self, capacity: int = HISTORY_CAPACITY):
        self._capacity = capacity
        self._undo: deque = deque(maxlen=capacity)
        self._redo: deque = deque(maxlen=capacity)

    def push(self, state: list) -> None:
        """Save current state before a mutation. Clears redo stack."""
        self._undo.append(copy.deepcopy(state))
        self._redo.clear()

    def undo(self, current_state: list) -> list | None:
        """Pop undo stack; push current onto redo. Returns restored state or None."""
        if not self._undo:
            return None
        self._redo.append(copy.deepcopy(current_state))
        return self._undo.pop()

    def redo(self, current_state: list) -> list | None:
        """Pop redo stack; push current onto undo. Returns restored state or None."""
        if not self._redo:
            return None
        self._undo.append(copy.deepcopy(current_state))
        return self._redo.pop()

    @property
    def can_undo(self) -> bool:
        return len(self._undo) > 0

    @property
    def can_redo(self) -> bool:
        return len(self._redo) > 0

    def reset(self) -> None:
        self._undo.clear()
        self._redo.clear()
