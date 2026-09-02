from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import StrEnum


class TaskStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class TaskDomainError(ValueError):
    """Base error for invalid task state or data."""


class EmptyTaskTitle(TaskDomainError):
    """Raised when a task does not have a meaningful title."""


class TaskCompletionBlocked(TaskDomainError):
    """Raised when open subtasks prevent task completion."""

    def __init__(self, open_subtask_count: int) -> None:
        self.open_subtask_count = open_subtask_count
        super().__init__(
            "A task cannot be completed while it has open subtasks."
        )


@dataclass(frozen=True, slots=True)
class Subtask:
    id: int
    title: str
    completed: bool = False


@dataclass(frozen=True, slots=True)
class Task:
    id: int
    title: str
    status: TaskStatus = TaskStatus.NOT_STARTED
    planned_date: str | None = None
    category: str | None = None
    category_color: str | None = None
    created_at: datetime | None = None
    completed_at: datetime | None = None
    subtasks: tuple[Subtask, ...] = ()
    sort_order: int = 0

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise EmptyTaskTitle()
        if self.id < 0:
            raise TaskDomainError("A task identifier cannot be negative.")

    @classmethod
    def create(cls, title: str) -> Task:
        return cls(
            id=0,
            title=title.strip(),
            created_at=datetime.now(timezone.utc),
        )

    @property
    def open_subtask_count(self) -> int:
        return sum(not subtask.completed for subtask in self.subtasks)

    @property
    def completed_subtask_count(self) -> int:
        return sum(subtask.completed for subtask in self.subtasks)

    def complete(self) -> Task:
        open_subtask_count = self.open_subtask_count
        if open_subtask_count:
            raise TaskCompletionBlocked(open_subtask_count)

        if self.status is TaskStatus.COMPLETED:
            return self

        return replace(
            self,
            status=TaskStatus.COMPLETED,
            completed_at=datetime.now(timezone.utc),
        )

    def reopen(self) -> Task:
        if self.status is not TaskStatus.COMPLETED:
            return self

        return replace(
            self,
            status=TaskStatus.NOT_STARTED,
            completed_at=None,
        )

