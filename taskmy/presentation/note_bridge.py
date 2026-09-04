from __future__ import annotations

import json

from taskmy.application.note_use_cases import (
    ArchiveNote,
    ArchivedCategoryCannotBeUsed,
    CreateNote,
    LinkedTaskNotFound,
    ListNotes,
    NoteCategoryNotFound,
    NoteNotFound,
    RestoreNote,
    SearchNotes,
    ToggleNotePinned,
    UpdateNote,
)
from taskmy.domain.note import EmptyNoteTitle

try:
    from PySide6.QtCore import QObject, Slot
except ImportError:  # pragma: no cover - allows core bridge tests without Qt
    class QObject:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

    def Slot(*_args: object, **_kwargs: object):
        def decorator(function):
            return function

        return decorator


def _success(**payload: object) -> str:
    return json.dumps({"ok": True, **payload}, ensure_ascii=False)


def _failure(code: str, message: str) -> str:
    return json.dumps(
        {"ok": False, "error": {"code": code, "message": message}},
        ensure_ascii=False,
    )


def _optional_identifier(value: str) -> int | None:
    return int(value) if value else None


class NoteBridge(QObject):
    """Small JSON seam between the React notes view and note use cases."""

    def __init__(
        self,
        create_note: CreateNote,
        list_notes: ListNotes,
        update_note: UpdateNote,
        toggle_note_pinned: ToggleNotePinned,
        archive_note: ArchiveNote,
        restore_note: RestoreNote,
        search_notes: SearchNotes,
    ) -> None:
        super().__init__()
        self._create_note = create_note
        self._list_notes = list_notes
        self._update_note = update_note
        self._toggle_note_pinned = toggle_note_pinned
        self._archive_note = archive_note
        self._restore_note = restore_note
        self._search_notes = search_notes

    @Slot(result=str)
    def list_notes(self) -> str:
        notes = self._list_notes.execute()
        return _success(notes=[note.to_dict() for note in notes])

    @Slot(result=str)
    def list_archived_notes(self) -> str:
        notes = self._list_notes.execute(archived=True)
        return _success(notes=[note.to_dict() for note in notes])

    @Slot(str, str, result=str)
    def search_notes(self, query: str, archived: str) -> str:
        notes = self._search_notes.execute(
            query=query,
            archived=archived == "true",
        )
        return _success(notes=[note.to_dict() for note in notes])

    @Slot(str, str, str, str, result=str)
    def create_note(
        self,
        title: str,
        content_markdown: str,
        category_id: str,
        task_id: str,
    ) -> str:
        try:
            note = self._create_note.execute(
                title=title,
                content_markdown=content_markdown,
                category_id=_optional_identifier(category_id),
                task_id=_optional_identifier(task_id),
            )
            return _success(note=note.to_dict())
        except EmptyNoteTitle:
            return _failure(
                "note_title_required",
                "Informe um título para criar a nota.",
            )
        except ValueError:
            return _failure(
                "invalid_reference",
                "A categoria ou tarefa selecionada é inválida.",
            )
        except NoteCategoryNotFound:
            return _failure(
                "category_not_found",
                "A categoria não foi encontrada.",
            )
        except ArchivedCategoryCannotBeUsed:
            return _failure(
                "archived_category",
                "Uma categoria arquivada não pode ser usada em novas notas.",
            )
        except LinkedTaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa vinculada não foi encontrada.",
            )

    @Slot(str, str, str, str, str, result=str)
    def update_note(
        self,
        note_id: str,
        title: str,
        content_markdown: str,
        category_id: str,
        task_id: str,
    ) -> str:
        try:
            note = self._update_note.execute(
                note_id=int(note_id),
                title=title,
                content_markdown=content_markdown,
                category_id=_optional_identifier(category_id),
                task_id=_optional_identifier(task_id),
            )
            return _success(note=note.to_dict())
        except EmptyNoteTitle:
            return _failure(
                "note_title_required",
                "Informe um título para salvar a nota.",
            )
        except ValueError:
            return _failure(
                "invalid_reference",
                "A nota, categoria ou tarefa selecionada é inválida.",
            )
        except NoteNotFound:
            return _failure(
                "note_not_found",
                "A nota não foi encontrada.",
            )
        except NoteCategoryNotFound:
            return _failure(
                "category_not_found",
                "A categoria não foi encontrada.",
            )
        except ArchivedCategoryCannotBeUsed:
            return _failure(
                "archived_category",
                "Uma categoria arquivada não pode ser usada em notas.",
            )
        except LinkedTaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa vinculada não foi encontrada.",
            )

    @Slot(int, result=str)
    def toggle_note_pinned(self, note_id: int) -> str:
        try:
            note = self._toggle_note_pinned.execute(note_id)
            return _success(note=note.to_dict())
        except NoteNotFound:
            return _failure(
                "note_not_found",
                "A nota não foi encontrada.",
            )

    @Slot(int, result=str)
    def archive_note(self, note_id: int) -> str:
        try:
            note = self._archive_note.execute(note_id)
            return _success(note=note.to_dict())
        except NoteNotFound:
            return _failure(
                "note_not_found",
                "A nota não foi encontrada.",
            )

    @Slot(int, result=str)
    def restore_note(self, note_id: int) -> str:
        try:
            note = self._restore_note.execute(note_id)
            return _success(note=note.to_dict())
        except NoteNotFound:
            return _failure(
                "note_not_found",
                "A nota não foi encontrada.",
            )
