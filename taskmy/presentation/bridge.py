from __future__ import annotations

import json
from datetime import date

from taskmy.application.task_use_cases import (
    CreateTask,
    ListWeekTasks,
    TaskNotFound,
    ToggleTaskCompletion,
)
from taskmy.domain.task import EmptyTaskTitle, TaskCompletionBlocked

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
    return json.dumps(
        {"ok": True, **payload},
        ensure_ascii=False,
    )


def _failure(code: str, message: str) -> str:
    return json.dumps(
        {"ok": False, "error": {"code": code, "message": message}},
        ensure_ascii=False,
    )


class TaskBridge(QObject):
    """Small JSON seam between the local React page and Python use cases."""

    def __init__(
        self,
        create_task: CreateTask,
        list_week_tasks: ListWeekTasks,
        toggle_task_completion: ToggleTaskCompletion,
    ) -> None:
        super().__init__()
        self._create_task = create_task
        self._list_week_tasks = list_week_tasks
        self._toggle_task_completion = toggle_task_completion

    @Slot(str, result=str)
    def list_week_tasks(self, week_start: str) -> str:
        try:
            parsed_week_start = date.fromisoformat(week_start)
            tasks = self._list_week_tasks.execute(parsed_week_start)
            return _success(tasks=[task.to_dict() for task in tasks])
        except ValueError:
            return _failure(
                "invalid_week_start",
                "A data inicial da semana é inválida.",
            )

    @Slot(str, result=str)
    def create_task(self, title: str) -> str:
        try:
            task = self._create_task.execute(title)
            return _success(task=task.to_dict())
        except EmptyTaskTitle:
            return _failure(
                "task_title_required",
                "Informe um título para criar a tarefa.",
            )

    @Slot(int, result=str)
    def toggle_task_completion(self, task_id: int) -> str:
        try:
            task = self._toggle_task_completion.execute(task_id)
            return _success(task=task.to_dict())
        except TaskCompletionBlocked as error:
            return _failure(
                "task_completion_blocked",
                "Conclua as subtarefas abertas antes de concluir esta tarefa.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )

