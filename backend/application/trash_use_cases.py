from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from backend.application.ports import NoteTrashRepository, TaskTrashRepository
from backend.domain.note import Note
from backend.domain.task import Task


class TrashItemNotFound(Exception):
    """Raised when an item cannot be found in the expected lifecycle state."""


@dataclass(frozen=True, slots=True)
class TrashItemView:
    kind: str
    item_id: int
    title: str
    trashed_at: datetime

    @classmethod
    def from_task(cls, task: Task) -> TrashItemView:
        if task.trashed_at is None:
            raise ValueError("A trash item must have a removal timestamp.")
        return cls("task", task.id, task.title, task.trashed_at)

    @classmethod
    def from_note(cls, note: Note) -> TrashItemView:
        if note.trashed_at is None:
            raise ValueError("A trash item must have a removal timestamp.")
        return cls("note", note.id, note.title, note.trashed_at)

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "id": self.item_id,
            "title": self.title,
            "trashedAt": self.trashed_at.isoformat(),
        }


class ListTrash:
    def __init__(
        self,
        task_repository: TaskTrashRepository,
        note_repository: NoteTrashRepository,
    ) -> None:
        self._task_repository = task_repository
        self._note_repository = note_repository

    def execute(self) -> list[TrashItemView]:
        items = [
            TrashItemView.from_task(task)
            for task in self._task_repository.list_trashed()
        ]
        items.extend(
            TrashItemView.from_note(note)
            for note in self._note_repository.list_trashed()
        )
        return sorted(items, key=lambda item: item.trashed_at, reverse=True)


class MoveTaskToTrash:
    def __init__(self, repository: TaskTrashRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int) -> TrashItemView:
        task = self._repository.get(task_id)
        if task is None:
            raise TrashItemNotFound()
        trashed_task = task.move_to_trash()
        self._repository.save(trashed_task)
        return TrashItemView.from_task(trashed_task)


class MoveNoteToTrash:
    def __init__(self, repository: NoteTrashRepository) -> None:
        self._repository = repository

    def execute(self, note_id: int) -> TrashItemView:
        note = self._repository.get(note_id)
        if note is None:
            raise TrashItemNotFound()
        trashed_note = note.move_to_trash()
        if self._repository.update(trashed_note) is None:
            raise TrashItemNotFound()
        return TrashItemView.from_note(trashed_note)


class RestoreTaskFromTrash:
    def __init__(self, repository: TaskTrashRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int) -> TrashItemView:
        task = self._repository.get_trashed(task_id)
        if task is None:
            raise TrashItemNotFound()
        item = TrashItemView.from_task(task)
        self._repository.save(task.restore_from_trash())
        return item


class RestoreNoteFromTrash:
    def __init__(self, repository: NoteTrashRepository) -> None:
        self._repository = repository

    def execute(self, note_id: int) -> TrashItemView:
        note = self._repository.get_trashed(note_id)
        if note is None:
            raise TrashItemNotFound()
        item = TrashItemView.from_note(note)
        if self._repository.update(note.restore_from_trash()) is None:
            raise TrashItemNotFound()
        return item


__all__ = [
    "ListTrash",
    "MoveNoteToTrash",
    "MoveTaskToTrash",
    "RestoreNoteFromTrash",
    "RestoreTaskFromTrash",
    "TrashItemNotFound",
    "TrashItemView",
]
