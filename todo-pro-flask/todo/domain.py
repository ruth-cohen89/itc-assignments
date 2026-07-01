from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Task:
    id: str
    title: str
    completed: bool = False
    pinned: bool = False
    createdAt: str = ""
    # Internal ordering counter for completed tasks; not exported.
    completedOrder: Optional[int] = field(default=None, repr=False)

    def to_dict(self) -> dict:
        """Public serialisation — matches the export schema exactly."""
        return {
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
            "pinned": self.pinned,
            "createdAt": self.createdAt,
        }
