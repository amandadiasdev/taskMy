from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone


class NoteDomainError(ValueError):
    """Base error for invalid note data."""


class EmptyNoteTitle(NoteDomainError):
    """Raised when a note does not have a meaningful title."""


@dataclass(frozen=True, slots=True)
class Note:
    id: int
    title: str
    content_markdown: str
    category_id: int | None = None
    task_id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.id < 0:
            raise NoteDomainError("A note identifier cannot be negative.")
        if not self.title.strip():
            raise EmptyNoteTitle()

    @classmethod
    def create(
        cls,
        title: str,
        content_markdown: str,
        category_id: int | None = None,
        task_id: int | None = None,
    ) -> Note:
        now = datetime.now(timezone.utc)
        return cls(
            id=0,
            title=title.strip(),
            content_markdown=content_markdown,
            category_id=category_id,
            task_id=task_id,
            created_at=now,
            updated_at=now,
        )

    def update(
        self,
        title: str,
        content_markdown: str,
        category_id: int | None = None,
        task_id: int | None = None,
    ) -> Note:
        return replace(
            self,
            title=title.strip(),
            content_markdown=content_markdown,
            category_id=category_id,
            task_id=task_id,
            updated_at=datetime.now(timezone.utc),
        )
