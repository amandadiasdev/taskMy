from __future__ import annotations

import json

from backend.application.trash_use_cases import (
    ListTrash,
    MoveNoteToTrash,
    MoveTaskToTrash,
    RestoreNoteFromTrash,
    RestoreTaskFromTrash,
    TrashItemNotFound,
)
from backend.domain.task import TaskTrashBlockedByActiveWorkSession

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


class TrashBridge(QObject):
    """JSON seam for the recoverable task and note lifecycle."""

    def __init__(
        self,
        list_trash: ListTrash,
        move_task_to_trash: MoveTaskToTrash,
        move_note_to_trash: MoveNoteToTrash,
        restore_task_from_trash: RestoreTaskFromTrash,
        restore_note_from_trash: RestoreNoteFromTrash,
    ) -> None:
        super().__init__()
        self._list_trash = list_trash
        self._move_task_to_trash = move_task_to_trash
        self._move_note_to_trash = move_note_to_trash
        self._restore_task_from_trash = restore_task_from_trash
        self._restore_note_from_trash = restore_note_from_trash

    @Slot(result=str)
    def list_trash(self) -> str:
        items = self._list_trash.execute()
        return _success(items=[item.to_dict() for item in items])

    @Slot(int, result=str)
    def move_task_to_trash(self, task_id: int) -> str:
        return self._move(self._move_task_to_trash, task_id)

    @Slot(int, result=str)
    def move_note_to_trash(self, note_id: int) -> str:
        return self._move(self._move_note_to_trash, note_id)

    @Slot(int, result=str)
    def restore_task_from_trash(self, task_id: int) -> str:
        return self._move(self._restore_task_from_trash, task_id)

    @Slot(int, result=str)
    def restore_note_from_trash(self, note_id: int) -> str:
        return self._move(self._restore_note_from_trash, note_id)

    @staticmethod
    def _move(
        use_case: (
            MoveTaskToTrash
            | MoveNoteToTrash
            | RestoreTaskFromTrash
            | RestoreNoteFromTrash
        ),
        item_id: int,
    ) -> str:
        try:
            item = use_case.execute(item_id)
            return _success(item=item.to_dict())
        except TrashItemNotFound:
            return _failure(
                "trash_item_not_found",
                "O item não foi encontrado no estado esperado.",
            )
        except TaskTrashBlockedByActiveWorkSession:
            return _failure(
                "active_work_session",
                "Encerre a sessão de trabalho antes de mover a tarefa "
                "para a lixeira.",
            )


__all__ = ["TrashBridge"]
