from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone


class WorkSessionError(ValueError):
    """Base error for invalid work-session data."""


class FutureWorkSession(WorkSessionError):
    """Raised when a work session uses a future timestamp."""


class InvalidWorkSession(WorkSessionError):
    """Raised when a work session does not contain a positive interval."""


class ActiveWorkSessionExists(WorkSessionError):
    """Raised when the application already has an active work session."""


class WorkSessionNotFound(WorkSessionError):
    """Raised when an active work session cannot be found."""


def _ensure_aware(value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise InvalidWorkSession(
            "Work-session timestamps must include a timezone."
        )


@dataclass(frozen=True, slots=True)
class WorkSession:
    id: int
    task_id: int
    started_at: datetime
    ended_at: datetime | None = None
    historical_category: str | None = None

    def __post_init__(self) -> None:
        if self.id < 0:
            raise InvalidWorkSession(
                "A work-session identifier cannot be negative."
            )
        if self.task_id < 0:
            raise InvalidWorkSession("A task identifier cannot be negative.")
        _ensure_aware(self.started_at)
        if self.ended_at is not None:
            _ensure_aware(self.ended_at)
            if self.ended_at <= self.started_at:
                raise InvalidWorkSession(
                    "A work session must have a positive duration."
                )

    @classmethod
    def start(
        cls,
        task_id: int,
        started_at: datetime,
        historical_category: str | None = None,
        *,
        reference_time: datetime | None = None,
    ) -> WorkSession:
        current_time = reference_time or datetime.now(timezone.utc)
        _ensure_aware(started_at)
        _ensure_aware(current_time)
        if started_at > current_time:
            raise FutureWorkSession(
                "A work session cannot start in the future."
            )
        return cls(
            id=0,
            task_id=task_id,
            started_at=started_at,
            historical_category=historical_category,
        )

    def stop(
        self,
        ended_at: datetime,
        *,
        reference_time: datetime | None = None,
    ) -> WorkSession:
        current_time = reference_time or datetime.now(timezone.utc)
        _ensure_aware(ended_at)
        _ensure_aware(current_time)
        if ended_at > current_time:
            raise FutureWorkSession(
                "A work session cannot end in the future."
            )
        return replace(self, ended_at=ended_at)

    @property
    def duration_seconds(self) -> int:
        if self.ended_at is None:
            return 0
        return int((self.ended_at - self.started_at).total_seconds())
