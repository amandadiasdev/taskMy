from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from backend.domain.backup import (
    BackupFile,
    BackupKind,
    BackupManifest,
    BackupSettings,
)
from backend.domain.appearance import AppearanceSettings
from backend.domain.category import Category
from backend.domain.note import Note
from backend.domain.task import Task
from backend.domain.work_session import WorkSession


@dataclass(frozen=True, slots=True)
class NoteDocument:
    title: str
    content_markdown: str


class UnsupportedNoteDocumentVersion(ValueError):
    """Raised when a portable note uses an unknown taskMy version."""


class BackupStoreError(RuntimeError):
    """Raised when a backup package operation cannot be completed."""


class BackupSettingsRepository(Protocol):
    """Seam for persisted automatic backup preferences."""

    def get(self) -> BackupSettings:
        ...

    def save(self, settings: BackupSettings) -> BackupSettings:
        ...


class AppearanceSettingsRepository(Protocol):
    """Seam for persisted application appearance preferences."""

    def get(self) -> AppearanceSettings:
        ...

    def save(self, settings: AppearanceSettings) -> AppearanceSettings:
        ...


class BackupStore(Protocol):
    """Seam for versioned backup package operations."""

    def create(
        self,
        *,
        directory: str,
        created_at: datetime,
        installation_id: str,
        kind: BackupKind,
        retention_count: int | None = None,
    ) -> BackupFile:
        ...

    def validate(self, path: str) -> BackupManifest:
        ...

    def restore(self, path: str) -> BackupManifest:
        ...


class NoteFileGateway(Protocol):
    """Seam for transferring a note through a portable document."""

    def read(self, path: str) -> NoteDocument:
        ...

    def write(self, path: str, document: NoteDocument) -> str:
        ...


class NoteSearchRepository(Protocol):
    """Small seam for searching persisted notes."""

    def search_notes(
        self,
        query: str,
        archived: bool = False,
    ) -> list[Note]:
        ...


class TaskSearchRepository(Protocol):
    """Small seam for searching persisted tasks."""

    def search_tasks(self, query: str) -> list[Task]:
        ...


class DashboardRepository(Protocol):
    """Small seam for reading the tasks shown in the dashboard."""

    def list_dashboard_tasks(self) -> list[Task]:
        ...


class TaskTrashRepository(Protocol):
    """Focused seam for the recoverable task lifecycle."""

    def get(self, task_id: int) -> Task | None:
        ...

    def get_trashed(self, task_id: int) -> Task | None:
        ...

    def list_trashed(self) -> list[Task]:
        ...

    def save(self, task: Task) -> None:
        ...


class NoteTrashRepository(Protocol):
    """Focused seam for the recoverable note lifecycle."""

    def get(self, note_id: int) -> Note | None:
        ...

    def get_trashed(self, note_id: int) -> Note | None:
        ...

    def list_trashed(self) -> list[Note]:
        ...

    def update(self, note: Note) -> Note | None:
        ...


class CategoryRepository(Protocol):
    """Small seam used by category use cases to access persisted categories."""

    def create_category(
        self,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> Category:
        ...

    def get_category(self, category_id: int) -> Category | None:
        ...

    def list_categories(self, include_archived: bool = False) -> list[Category]:
        ...

    def update_category(
        self,
        category_id: int,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> Category | None:
        ...

    def archive_category(self, category_id: int) -> Category | None:
        ...


class NoteRepository(Protocol):
    """Small seam used by note use cases to access persisted notes."""

    def create(self, note: Note) -> Note:
        ...

    def get(self, note_id: int) -> Note | None:
        ...

    def list_notes(self, archived: bool = False) -> list[Note]:
        ...

    def search_notes(
        self,
        query: str,
        archived: bool = False,
    ) -> list[Note]:
        ...

    def update(self, note: Note) -> Note | None:
        ...


class TaskRepository(Protocol):
    """Small seam used by task use cases to access persisted tasks."""

    def create(self, title: str) -> Task:
        ...

    def get(self, task_id: int) -> Task | None:
        ...

    def list_for_week(self, week_start: date) -> list[Task]:
        ...

    def save(self, task: Task) -> None:
        ...

    def plan_task(self, task_id: int, planned_date: date | None) -> Task | None:
        ...

    def add_subtask(self, task_id: int, title: str) -> Task | None:
        ...

    def toggle_subtask(self, task_id: int, subtask_id: int) -> Task | None:
        ...

    def set_due_date(self, task_id: int, due_date: date | None) -> Task | None:
        ...

    def assign_category(
        self,
        task_id: int,
        category_id: int | None,
    ) -> Task | None:
        ...

    def get_active_work_session(self) -> WorkSession | None:
        ...

    def get_active_work_session_for_task(
        self,
        task_id: int,
    ) -> WorkSession | None:
        ...

    def start_work_session(
        self,
        session: WorkSession,
        task: Task,
    ) -> WorkSession:
        ...

    def stop_work_session(
        self,
        session: WorkSession,
    ) -> WorkSession:
        ...
