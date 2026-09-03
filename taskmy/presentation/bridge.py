from __future__ import annotations

import json
from datetime import date

from taskmy.application.task_use_cases import (
    AddSubtask,
    CreateTask,
    ListWeekTasks,
    PlanTask,
    SetDueDate,
    StartWorkSession,
    StopWorkSession,
    TaskCompletionBlockedByActiveWorkSession,
    TaskNotFound,
    ToggleSubtask,
    ToggleTaskCompletion,
)
from taskmy.domain.task import (
    EmptySubtaskTitle,
    EmptyTaskTitle,
    SubtaskNotFound,
    TaskCompletionBlocked,
    TaskStartBlocked,
)
from taskmy.domain.work_session import (
    ActiveWorkSessionExists,
    WorkSessionNotFound,
)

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
        plan_task: PlanTask,
        set_due_date: SetDueDate,
        start_work_session: StartWorkSession,
        stop_work_session: StopWorkSession,
        add_subtask: AddSubtask,
        toggle_subtask: ToggleSubtask,
        toggle_task_completion: ToggleTaskCompletion,
    ) -> None:
        super().__init__()
        self._create_task = create_task
        self._list_week_tasks = list_week_tasks
        self._plan_task = plan_task
        self._set_due_date = set_due_date
        self._start_work_session = start_work_session
        self._stop_work_session = stop_work_session
        self._add_subtask = add_subtask
        self._toggle_subtask = toggle_subtask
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

    @Slot(int, str, result=str)
    def plan_task(self, task_id: int, planned_date: str) -> str:
        try:
            parsed_date = (
                date.fromisoformat(planned_date) if planned_date else None
            )
            task = self._plan_task.execute(task_id, parsed_date)
            return _success(task=task.to_dict())
        except ValueError:
            return _failure(
                "invalid_planned_date",
                "A data planejada é inválida.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )

    @Slot(int, str, result=str)
    def set_due_date(self, task_id: int, due_date: str) -> str:
        try:
            parsed_date = date.fromisoformat(due_date) if due_date else None
            task = self._set_due_date.execute(task_id, parsed_date)
            return _success(task=task.to_dict())
        except ValueError:
            return _failure(
                "invalid_due_date",
                "O prazo final é inválido.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )

    @Slot(int, result=str)
    def start_work_session(self, task_id: int) -> str:
        try:
            task = self._start_work_session.execute(task_id)
            return _success(task=task.to_dict())
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )
        except TaskStartBlocked:
            return _failure(
                "task_start_blocked",
                "Uma tarefa concluída não pode iniciar uma sessão de trabalho.",
            )
        except ActiveWorkSessionExists:
            return _failure(
                "active_work_session",
                "Pare a sessão de trabalho atual antes de iniciar outra.",
            )

    @Slot(int, result=str)
    def stop_work_session(self, task_id: int) -> str:
        try:
            task = self._stop_work_session.execute(task_id)
            return _success(task=task.to_dict())
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )
        except WorkSessionNotFound:
            return _failure(
                "no_active_work_session",
                "Esta tarefa não possui uma sessão de trabalho ativa.",
            )

    @Slot(int, str, result=str)
    def add_subtask(self, task_id: int, title: str) -> str:
        try:
            task = self._add_subtask.execute(task_id, title)
            return _success(task=task.to_dict())
        except EmptySubtaskTitle:
            return _failure(
                "subtask_title_required",
                "Informe um título para criar a subtarefa.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )

    @Slot(int, int, result=str)
    def toggle_subtask(self, task_id: int, subtask_id: int) -> str:
        try:
            task = self._toggle_subtask.execute(task_id, subtask_id)
            return _success(task=task.to_dict())
        except SubtaskNotFound:
            return _failure(
                "subtask_not_found",
                "A subtarefa não foi encontrada.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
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
        except TaskCompletionBlockedByActiveWorkSession:
            return _failure(
                "active_work_session",
                "Pare a sessão de trabalho antes de concluir esta tarefa.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )
