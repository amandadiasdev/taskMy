from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from taskmy.application.ports import TaskRepository
from taskmy.domain.task import (
    Subtask,
    Task,
    TaskCompletionBlocked,
    TaskStatus,
)


class TaskNotFound(Exception):
    """Raised when a requested task does not exist."""


@dataclass(frozen=True, slots=True)
class SubtaskView:
    id: int
    title: str
    completed: bool

    @classmethod
    def from_subtask(cls, subtask: Subtask) -> SubtaskView:
        return cls(
            id=subtask.id,
            title=subtask.title,
            completed=subtask.completed,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
        }


@dataclass(frozen=True, slots=True)
class TaskView:
    id: int
    title: str
    status: str
    planned_date: str | None
    category: str | None
    category_color: str | None
    total_subtasks: int
    completed_subtasks: int
    open_subtasks: int
    subtasks: tuple[SubtaskView, ...]

    @classmethod
    def from_task(cls, task: Task) -> TaskView:
        return cls(
            id=task.id,
            title=task.title,
            status=task.status.value,
            planned_date=(
                task.planned_date.isoformat()
                if task.planned_date
                else None
            ),
            category=task.category,
            category_color=task.category_color,
            total_subtasks=len(task.subtasks),
            completed_subtasks=task.completed_subtask_count,
            open_subtasks=task.open_subtask_count,
            subtasks=tuple(
                SubtaskView.from_subtask(subtask)
                for subtask in task.subtasks
            ),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "plannedDate": self.planned_date,
            "category": self.category,
            "categoryColor": self.category_color,
            "totalSubtasks": self.total_subtasks,
            "completedSubtasks": self.completed_subtasks,
            "openSubtasks": self.open_subtasks,
            "subtasks": [subtask.to_dict() for subtask in self.subtasks],
        }


class CreateTask:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, title: str) -> TaskView:
        return TaskView.from_task(self._repository.create(title))


class ListWeekTasks:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, week_start: date) -> list[TaskView]:
        return [
            TaskView.from_task(task)
            for task in self._repository.list_for_week(week_start)
        ]


class PlanTask:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int, planned_date: date | None) -> TaskView:
        task = self._repository.plan_task(task_id, planned_date)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


class AddSubtask:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int, title: str) -> TaskView:
        subtask = Subtask.create(title)
        task = self._repository.add_subtask(task_id, subtask.title)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


class ToggleSubtask:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int, subtask_id: int) -> TaskView:
        task = self._repository.toggle_subtask(task_id, subtask_id)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


class ToggleTaskCompletion:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int) -> TaskView:
        task = self._repository.get(task_id)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")

        updated_task = (
            task.reopen()
            if task.status is TaskStatus.COMPLETED
            else task.complete()
        )
        self._repository.save(updated_task)
        return TaskView.from_task(updated_task)


__all__ = [
    "AddSubtask",
    "CreateTask",
    "ListWeekTasks",
    "PlanTask",
    "SubtaskView",
    "TaskCompletionBlocked",
    "TaskNotFound",
    "TaskView",
    "ToggleSubtask",
    "ToggleTaskCompletion",
]
