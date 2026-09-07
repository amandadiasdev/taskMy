from __future__ import annotations

import json
from datetime import date

from backend.application.task_use_cases import (
    AddSubtask,
    ArchivedCategoryCannotBeAssigned,
    ArchiveCategory,
    AssignTaskCategory,
    CategoryNotFound,
    CreateCategory,
    CreateTask,
    ListCategories,
    ListWeekTasks,
    PlanTask,
    SetDueDate,
    StartWorkSession,
    StopWorkSession,
    TaskCompletionBlockedByActiveWorkSession,
    TaskNotFound,
    ToggleSubtask,
    ToggleTaskCompletion,
    UpdateCategory,
    UpdateTaskDetails,
)
from backend.domain.task import (
    CompletedChecklistLocked,
    EmptySubtaskTitle,
    EmptyTaskTitle,
    InvalidPlannedTime,
    SubtaskNotFound,
    TaskCompletionBlocked,
    TaskPriority,
    TaskStartBlocked,
)
from backend.domain.category import (
    DuplicateCategoryName,
    EmptyCategoryName,
    InvalidCategoryColor,
    InvalidCategoryEmoji,
)
from backend.domain.work_session import (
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
        create_category: CreateCategory,
        list_categories: ListCategories,
        assign_task_category: AssignTaskCategory,
        update_category: UpdateCategory,
        archive_category: ArchiveCategory,
        list_week_tasks: ListWeekTasks,
        plan_task: PlanTask,
        set_due_date: SetDueDate,
        start_work_session: StartWorkSession,
        stop_work_session: StopWorkSession,
        add_subtask: AddSubtask,
        toggle_subtask: ToggleSubtask,
        toggle_task_completion: ToggleTaskCompletion,
        update_task_details: UpdateTaskDetails,
    ) -> None:
        super().__init__()
        self._create_task = create_task
        self._create_category = create_category
        self._list_categories = list_categories
        self._assign_task_category = assign_task_category
        self._update_category = update_category
        self._archive_category = archive_category
        self._list_week_tasks = list_week_tasks
        self._plan_task = plan_task
        self._set_due_date = set_due_date
        self._start_work_session = start_work_session
        self._stop_work_session = stop_work_session
        self._add_subtask = add_subtask
        self._toggle_subtask = toggle_subtask
        self._toggle_task_completion = toggle_task_completion
        self._update_task_details = update_task_details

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

    @Slot(int, str, str, str, str, result=str)
    def update_task_details(
        self,
        task_id: int,
        title: str,
        description: str,
        priority: str,
        planned_time_minutes: str,
    ) -> str:
        try:
            parsed_priority = TaskPriority(priority) if priority else None
            parsed_planned_time = (
                int(planned_time_minutes) if planned_time_minutes else None
            )
            task = self._update_task_details.execute(
                task_id,
                title,
                description,
                parsed_priority,
                parsed_planned_time,
            )
            return _success(task=task.to_dict())
        except EmptyTaskTitle:
            return _failure(
                "task_title_required",
                "Informe um título para manter a tarefa.",
            )
        except InvalidPlannedTime:
            return _failure(
                "invalid_planned_time",
                "O tempo planejado deve ser maior que zero.",
            )
        except ValueError:
            return _failure(
                "invalid_task_details",
                "A prioridade ou o tempo planejado é inválido.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
            )

    @Slot(result=str)
    def list_categories(self) -> str:
        categories = self._list_categories.execute()
        return _success(
            categories=[category.to_dict() for category in categories]
        )

    @Slot(str, str, str, result=str)
    def create_category(
        self,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> str:
        try:
            category = self._create_category.execute(name, color, emoji)
            return _success(category=category.to_dict())
        except EmptyCategoryName:
            return _failure(
                "category_name_required",
                "Informe um nome para criar a categoria.",
            )
        except InvalidCategoryColor:
            return _failure(
                "invalid_category_color",
                "Use uma cor hexadecimal no formato #RRGGBB.",
            )
        except InvalidCategoryEmoji:
            return _failure(
                "invalid_category_emoji",
                "Informe um emoji curto para a categoria.",
            )
        except DuplicateCategoryName:
            return _failure(
                "duplicate_category_name",
                "Já existe uma categoria com este nome.",
            )

    @Slot(int, str, str, str, result=str)
    def update_category(
        self,
        category_id: int,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> str:
        try:
            category = self._update_category.execute(
                category_id,
                name,
                color,
                emoji,
            )
            return _success(category=category.to_dict())
        except EmptyCategoryName:
            return _failure(
                "category_name_required",
                "Informe um nome para manter a categoria.",
            )
        except InvalidCategoryColor:
            return _failure(
                "invalid_category_color",
                "Use uma cor hexadecimal no formato #RRGGBB.",
            )
        except InvalidCategoryEmoji:
            return _failure(
                "invalid_category_emoji",
                "Informe um emoji curto para a categoria.",
            )
        except DuplicateCategoryName:
            return _failure(
                "duplicate_category_name",
                "Já existe uma categoria com este nome.",
            )
        except CategoryNotFound:
            return _failure(
                "category_not_found",
                "A categoria não foi encontrada.",
            )

    @Slot(int, result=str)
    def archive_category(self, category_id: int) -> str:
        try:
            category = self._archive_category.execute(category_id)
            return _success(category=category.to_dict())
        except CategoryNotFound:
            return _failure(
                "category_not_found",
                "A categoria não foi encontrada.",
            )

    @Slot(int, str, result=str)
    def assign_task_category(self, task_id: int, category_id: str) -> str:
        try:
            parsed_category_id = (
                int(category_id) if category_id else None
            )
            task = self._assign_task_category.execute(
                task_id,
                parsed_category_id,
            )
            return _success(task=task.to_dict())
        except ValueError:
            return _failure(
                "invalid_category_id",
                "A categoria selecionada é inválida.",
            )
        except CategoryNotFound:
            return _failure(
                "category_not_found",
                "A categoria não foi encontrada.",
            )
        except ArchivedCategoryCannotBeAssigned:
            return _failure(
                "archived_category",
                "Uma categoria arquivada não pode ser usada em novos itens.",
            )
        except TaskNotFound:
            return _failure(
                "task_not_found",
                "A tarefa não foi encontrada.",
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
                "Reabra ou restaure a tarefa antes de iniciar uma sessão de trabalho.",
            )
        except ActiveWorkSessionExists:
            return _failure(
                "active_work_session",
                "Pare a sessão de trabalho atual antes de iniciar outra.",
            )
        except ValueError:
            return _failure("invalid_session", "O horário se sobrepõe a um registro existente. Confira o relógio do computador e os registros de tempo.")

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
        except CompletedChecklistLocked:
            return _failure("completed_checklist", "Reabra a tarefa antes de alterar a conclusão das subtarefas.")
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
        except CompletedChecklistLocked:
            return _failure("completed_checklist", "Reabra a tarefa antes de alterar a conclusão das subtarefas.")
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
