from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from enum import StrEnum

from backend.domain.work_session import WorkSession


class TaskStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TaskDomainError(ValueError):
    """Base error for invalid task state or data."""


class EmptyTaskTitle(TaskDomainError):
    """Raised when a task does not have a meaningful title."""


class EmptySubtaskTitle(TaskDomainError):
    """Raised when a subtask does not have a meaningful title."""


class CompletedChecklistLocked(TaskDomainError):
    """A completed task must be reopened before changing checklist progress."""


class InvalidPlannedTime(TaskDomainError):
    """Raised when planned time is not a positive number of minutes."""


class SubtaskNotFound(TaskDomainError):
    """Raised when a task does not contain the requested subtask."""


class TaskCompletionBlocked(TaskDomainError):
    """Raised when open subtasks prevent task completion."""

    def __init__(self, open_subtask_count: int) -> None:
        self.open_subtask_count = open_subtask_count
        super().__init__(
            "A task cannot be completed while it has open subtasks."
        )


class TaskStartBlocked(TaskDomainError):
    """Raised when a completed task cannot start a work session."""

    def __init__(self) -> None:
        super().__init__(
            "A completed task cannot start a work session."
        )


class TaskTrashBlockedByActiveWorkSession(TaskDomainError):
    """Raised when an active work session prevents recoverable removal."""

    def __init__(self) -> None:
        super().__init__(
            "A task cannot be moved to trash while a work session is active."
        )


@dataclass(frozen=True, slots=True)
class Subtask:
    id: int
    title: str
    completed: bool = False

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise EmptySubtaskTitle()
        if self.id < 0:
            raise TaskDomainError("A subtask identifier cannot be negative.")

    @classmethod
    def create(cls, title: str) -> Subtask:
        return cls(id=0, title=title.strip())

    def toggle(self) -> Subtask:
        return replace(self, completed=not self.completed)


@dataclass(frozen=True, slots=True)
class Task:
    id: int
    title: str
    description: str | None = None
    priority: TaskPriority | None = None
    planned_time_minutes: int | None = None
    status: TaskStatus = TaskStatus.NOT_STARTED
    planned_date: date | None = None
    due_date: date | None = None
    category_id: int | None = None
    category: str | None = None
    category_color: str | None = None
    created_at: datetime | None = None
    completed_at: datetime | None = None
    trashed_at: datetime | None = None
    subtasks: tuple[Subtask, ...] = ()
    work_sessions: tuple[WorkSession, ...] = ()
    sort_order: int = 0
    archived_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise EmptyTaskTitle()
        if self.id < 0:
            raise TaskDomainError("A task identifier cannot be negative.")
        if (
            self.planned_time_minutes is not None
            and self.planned_time_minutes <= 0
        ):
            raise InvalidPlannedTime()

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

    @property
    def elapsed_time_seconds(self) -> int | None:
        if self.created_at is None:
            return None
        if self.status is TaskStatus.COMPLETED and self.completed_at is None:
            return None
        end = self.completed_at or datetime.now(timezone.utc)
        return max(0, int((end - self.created_at).total_seconds()))

    @property
    def actual_time_seconds(self) -> int:
        return sum(
            session.duration_seconds
            for session in self.work_sessions
            if session.ended_at is not None
        )

    @property
    def active_work_session(self) -> WorkSession | None:
        return next(
            (
                session
                for session in self.work_sessions
                if session.ended_at is None
            ),
            None,
        )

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

    def start(self) -> Task:
        if self.status is TaskStatus.COMPLETED:
            raise TaskStartBlocked()
        if self.status is TaskStatus.IN_PROGRESS:
            return self

        return replace(self, status=TaskStatus.IN_PROGRESS)

    def plan_for(self, planned_date: date | None) -> Task:
        return replace(self, planned_date=planned_date)

    def update_details(
        self,
        title: str,
        description: str,
        priority: TaskPriority | None,
        planned_time_minutes: int | None,
    ) -> Task:
        normalized_description = description.strip() or None
        return replace(
            self,
            title=title.strip(),
            description=normalized_description,
            priority=priority,
            planned_time_minutes=planned_time_minutes,
        )

    def with_due_date(self, due_date: date | None) -> Task:
        return replace(self, due_date=due_date)

    def move_to_trash(self) -> Task:
        if self.trashed_at is not None:
            return self
        return replace(self, trashed_at=datetime.now(timezone.utc))

    def restore_from_trash(self) -> Task:
        if self.trashed_at is None:
            return self
        return replace(self, trashed_at=None)

    def is_planning_missed(self, reference_date: date) -> bool:
        return (
            self.status is not TaskStatus.COMPLETED
            and self.planned_date is not None
            and self.planned_date < reference_date
        )

    def is_overdue(self, reference_date: date) -> bool:
        return (
            self.status is not TaskStatus.COMPLETED
            and self.due_date is not None
            and self.due_date < reference_date
        )

    def add_subtask(self, subtask: Subtask) -> Task:
        return replace(self, subtasks=(*self.subtasks, subtask))

    def toggle_subtask(self, subtask_id: int) -> Task:
        for index, subtask in enumerate(self.subtasks):
            if subtask.id == subtask_id:
                updated_subtasks = list(self.subtasks)
                updated_subtasks[index] = subtask.toggle()
                return replace(self, subtasks=tuple(updated_subtasks))

        raise SubtaskNotFound(
            f"Subtask {subtask_id} was not found in task {self.id}."
        )
