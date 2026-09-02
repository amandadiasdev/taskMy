from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from taskmy.application.ports import TaskRepository
from taskmy.domain.task import Task, TaskCompletionBlocked, TaskStatus


class TaskNotFound(Exception):
    """Raised when a requested task does not exist."""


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

    @classmethod
    def from_task(cls, task: Task) -> TaskView:
        return cls(
            id=task.id,
            title=task.title,
            status=task.status.value,
            planned_date=task.planned_date,
            category=task.category,
            category_color=task.category_color,
            total_subtasks=len(task.subtasks),
            completed_subtasks=task.completed_subtask_count,
            open_subtasks=task.open_subtask_count,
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
    "CreateTask",
    "ListWeekTasks",
    "TaskCompletionBlocked",
    "TaskNotFound",
    "TaskView",
    "ToggleTaskCompletion",
]

