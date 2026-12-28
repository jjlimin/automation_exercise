"""Business rules with no web or database dependencies."""
from typing import Literal

TaskStatus = Literal["todo", "in_progress", "done"]
TaskPriority = Literal["low", "medium", "high"]

ALLOWED_MOVES: dict[str, set[str]] = {
    "todo": {"in_progress"},
    "in_progress": {"done", "todo"},
    "done": {"in_progress"},
}


def can_move(current: str, new: str) -> bool:
    """Return whether a task may go from one status to another."""
    return new == current or new in ALLOWED_MOVES[current]
