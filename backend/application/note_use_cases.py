from __future__ import annotations

from dataclasses import dataclass

from backend.application.ports import (
    CategoryRepository,
    NoteDocument,
    NoteFileGateway,
    NoteRepository,
    TaskRepository,
)
from backend.domain.note import Note


class NoteCategoryNotFound(Exception):
    """Raised when a note references an unknown category."""


class ArchivedCategoryCannotBeUsed(Exception):
    """Raised when a note references an archived category."""


class LinkedTaskNotFound(Exception):
    """Raised when a note references an unknown task."""


class NoteNotFound(Exception):
    """Raised when an unknown note is requested."""


def _validate_note_references(
    category_repository: CategoryRepository,
    task_repository: TaskRepository,
    category_id: int | None,
    task_id: int | None,
) -> None:
    if category_id is not None:
        category = category_repository.get_category(category_id)
        if category is None:
            raise NoteCategoryNotFound()
        if category.archived:
            raise ArchivedCategoryCannotBeUsed()

    if task_id is not None and task_repository.get(task_id) is None:
        raise LinkedTaskNotFound()


@dataclass(frozen=True, slots=True)
class NoteView:
    id: int
    title: str
    content_markdown: str
    category_id: int | None
    task_id: int | None
    pinned: bool
    archived: bool
    created_at: str
    updated_at: str

    @classmethod
    def from_note(cls, note: Note) -> NoteView:
        if note.created_at is None or note.updated_at is None:
            raise ValueError("A persisted note must have timestamps.")
        return cls(
            id=note.id,
            title=note.title,
            content_markdown=note.content_markdown,
            category_id=note.category_id,
            task_id=note.task_id,
            pinned=note.pinned,
            archived=note.archived,
            created_at=note.created_at.isoformat(),
            updated_at=note.updated_at.isoformat(),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "contentMarkdown": self.content_markdown,
            "categoryId": self.category_id,
            "taskId": self.task_id,
            "pinned": self.pinned,
            "archived": self.archived,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
        }


class CreateNote:
    def __init__(
        self,
        note_repository: NoteRepository,
        task_repository: TaskRepository,
        category_repository: CategoryRepository,
    ) -> None:
        self._note_repository = note_repository
        self._task_repository = task_repository
        self._category_repository = category_repository

    def execute(
        self,
        title: str,
        content_markdown: str,
        category_id: int | None = None,
        task_id: int | None = None,
    ) -> NoteView:
        _validate_note_references(
            self._category_repository,
            self._task_repository,
            category_id,
            task_id,
        )

        note = Note.create(
            title=title,
            content_markdown=content_markdown,
            category_id=category_id,
            task_id=task_id,
        )
        return NoteView.from_note(self._note_repository.create(note))


class ListNotes:
    def __init__(self, note_repository: NoteRepository) -> None:
        self._note_repository = note_repository

    def get(self, note_id: int) -> NoteView:
        note = self._note_repository.get(note_id)
        if note is None:
            raise NoteNotFound()
        return NoteView.from_note(note)

    def execute(self, archived: bool = False) -> list[NoteView]:
        return [
            NoteView.from_note(note)
            for note in self._note_repository.list_notes(archived=archived)
        ]


class SearchNotes:
    def __init__(self, note_repository: NoteRepository) -> None:
        self._note_repository = note_repository

    def execute(self, query: str, archived: bool = False) -> list[NoteView]:
        if not query.strip():
            notes = self._note_repository.list_notes(archived=archived)
        else:
            notes = self._note_repository.search_notes(
                query=query,
                archived=archived,
            )
        return [NoteView.from_note(note) for note in notes]


class ExportNoteFile:
    def __init__(
        self,
        note_repository: NoteRepository,
        file_gateway: NoteFileGateway,
    ) -> None:
        self._note_repository = note_repository
        self._file_gateway = file_gateway

    def execute(self, note_id: int, path: str) -> str:
        note = self._note_repository.get(note_id)
        if note is None:
            raise NoteNotFound()
        return self._file_gateway.write(
            path,
            NoteDocument(
                title=note.title,
                content_markdown=note.content_markdown,
            ),
        )


class ImportNoteFile:
    def __init__(
        self,
        note_repository: NoteRepository,
        file_gateway: NoteFileGateway,
    ) -> None:
        self._note_repository = note_repository
        self._file_gateway = file_gateway

    def execute(self, path: str) -> NoteView:
        document = self._file_gateway.read(path)
        note = Note.create(
            title=document.title,
            content_markdown=document.content_markdown,
        )
        return NoteView.from_note(self._note_repository.create(note))


class UpdateNote:
    def __init__(
        self,
        note_repository: NoteRepository,
        task_repository: TaskRepository,
        category_repository: CategoryRepository,
    ) -> None:
        self._note_repository = note_repository
        self._task_repository = task_repository
        self._category_repository = category_repository

    def execute(
        self,
        note_id: int,
        title: str,
        content_markdown: str,
        category_id: int | None = None,
        task_id: int | None = None,
    ) -> NoteView:
        note = self._note_repository.get(note_id)
        if note is None:
            raise NoteNotFound()

        # Existing links remain editable after category archival or task removal.
        _validate_note_references(
            self._category_repository,
            self._task_repository,
            category_id if category_id != note.category_id else None,
            task_id if task_id != note.task_id else None,
        )
        updated_note = note.update(
            title=title,
            content_markdown=content_markdown,
            category_id=category_id,
            task_id=task_id,
        )
        persisted_note = self._note_repository.update(updated_note)
        if persisted_note is None:
            raise NoteNotFound()
        return NoteView.from_note(persisted_note)


class ToggleNotePinned:
    def __init__(self, note_repository: NoteRepository) -> None:
        self._note_repository = note_repository

    def execute(self, note_id: int) -> NoteView:
        note = self._note_repository.get(note_id)
        if note is None:
            raise NoteNotFound()
        persisted_note = self._note_repository.update(note.toggle_pinned())
        if persisted_note is None:
            raise NoteNotFound()
        return NoteView.from_note(persisted_note)


class ArchiveNote:
    def __init__(self, note_repository: NoteRepository) -> None:
        self._note_repository = note_repository

    def execute(self, note_id: int) -> NoteView:
        note = self._note_repository.get(note_id)
        if note is None:
            raise NoteNotFound()
        persisted_note = self._note_repository.update(note.archive())
        if persisted_note is None:
            raise NoteNotFound()
        return NoteView.from_note(persisted_note)


class RestoreNote:
    def __init__(self, note_repository: NoteRepository) -> None:
        self._note_repository = note_repository

    def execute(self, note_id: int) -> NoteView:
        note = self._note_repository.get(note_id)
        if note is None:
            raise NoteNotFound()
        persisted_note = self._note_repository.update(note.restore())
        if persisted_note is None:
            raise NoteNotFound()
        return NoteView.from_note(persisted_note)
