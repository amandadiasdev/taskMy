from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone

from backend.application.ports import CategoryRepository, TaskRepository
from backend.domain.category import Category
from backend.domain.task import (
    Subtask,
    Task,
    TaskCompletionBlocked,
    TaskPriority,
    TaskStatus,
    TaskStartBlocked,
    CompletedChecklistLocked,
)
from backend.domain.work_session import (
    ActiveWorkSessionExists,
    WorkSession,
    WorkSessionNotFound,
)


class TaskNotFound(Exception):
    """Raised when a requested task does not exist."""


class CategoryNotFound(Exception):
    """Raised when a requested category does not exist."""


class ArchivedCategoryCannotBeAssigned(Exception):
    """Raised when an archived category is assigned to a task."""


@dataclass(frozen=True, slots=True)
class CategoryView:
    id: int
    name: str
    color: str
    emoji: str
    archived: bool

    @classmethod
    def from_category(cls, category: Category) -> CategoryView:
        return cls(
            id=category.id,
            name=category.name,
            color=category.color,
            emoji=category.emoji,
            archived=category.archived,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "color": self.color,
            "emoji": self.emoji,
            "archived": self.archived,
        }


class CreateCategory:
    def __init__(self, category_repository: CategoryRepository) -> None:
        self._category_repository = category_repository

    def execute(
        self,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> CategoryView:
        return CategoryView.from_category(
            self._category_repository.create_category(name, color, emoji)
        )


class ListCategories:
    def __init__(self, category_repository: CategoryRepository) -> None:
        self._category_repository = category_repository

    def execute(self) -> list[CategoryView]:
        return [
            CategoryView.from_category(category)
            for category in self._category_repository.list_categories()
        ]


class UpdateCategory:
    def __init__(self, category_repository: CategoryRepository) -> None:
        self._category_repository = category_repository

    def execute(
        self,
        category_id: int,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> CategoryView:
        category = self._category_repository.update_category(
            category_id,
            name,
            color,
            emoji,
        )
        if category is None:
            raise CategoryNotFound(
                f"Category {category_id} was not found."
            )
        return CategoryView.from_category(category)


class ArchiveCategory:
    def __init__(self, category_repository: CategoryRepository) -> None:
        self._category_repository = category_repository

    def execute(self, category_id: int) -> CategoryView:
        category = self._category_repository.archive_category(category_id)
        if category is None:
            raise CategoryNotFound(
                f"Category {category_id} was not found."
            )
        return CategoryView.from_category(category)


class AssignTaskCategory:
    def __init__(
        self,
        task_repository: TaskRepository,
        category_repository: CategoryRepository,
    ) -> None:
        self._task_repository = task_repository
        self._category_repository = category_repository

    def execute(self, task_id: int, category_id: int | None) -> TaskView:
        if self._task_repository.get(task_id) is None:
            raise TaskNotFound(f"Task {task_id} was not found.")

        if category_id is not None:
            category = self._category_repository.get_category(category_id)
            if category is None:
                raise CategoryNotFound(
                    f"Category {category_id} was not found."
                )
            if category.archived:
                raise ArchivedCategoryCannotBeAssigned()

        task = self._task_repository.assign_category(task_id, category_id)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


class TaskCompletionBlockedByActiveWorkSession(Exception):
    """Raised when an active session prevents task completion."""


class StartWorkSession:
    def __init__(
        self,
        task_repository: TaskRepository,
    ) -> None:
        self._task_repository = task_repository

    def execute(self, task_id: int) -> TaskView:
        task = self._task_repository.get(task_id)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")

        if task.archived_at is not None:
            raise TaskStartBlocked()

        if self._task_repository.get_active_work_session() is not None:
            raise ActiveWorkSessionExists()

        started_at = datetime.now(timezone.utc)
        started_task = task.start()
        session = WorkSession.start(
            task_id=task.id,
            started_at=started_at,
            historical_category=task.category,
            reference_time=started_at,
        )
        self._task_repository.start_work_session(session, started_task)
        updated_task = self._task_repository.get(task_id)
        if updated_task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(updated_task)


class StopWorkSession:
    def __init__(
        self,
        task_repository: TaskRepository,
    ) -> None:
        self._task_repository = task_repository

    def execute(self, task_id: int) -> TaskView:
        session = self._task_repository.get_active_work_session_for_task(
            task_id
        )
        if session is None:
            raise WorkSessionNotFound()

        ended_at = datetime.now(timezone.utc)
        stopped_session = session.stop(
            ended_at,
            reference_time=ended_at,
        )
        self._task_repository.stop_work_session(stopped_session)
        task = self._task_repository.get(task_id)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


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
    description: str | None
    priority: str | None
    planned_time_minutes: int | None
    status: str
    planned_date: str | None
    due_date: str | None
    category_id: int | None
    category: str | None
    category_color: str | None
    total_subtasks: int
    completed_subtasks: int
    open_subtasks: int
    subtasks: tuple[SubtaskView, ...]
    actual_time_seconds: int
    elapsed_time_seconds: int | None
    created_at: str | None
    completed_at: str | None
    active_work_session_id: int | None
    planning_missed: bool
    overdue: bool

    @classmethod
    def from_task(
        cls,
        task: Task,
        reference_date: date | None = None,
    ) -> TaskView:
        current_date = reference_date or date.today()
        return cls(
            id=task.id,
            title=task.title,
            description=task.description,
            priority=task.priority.value if task.priority else None,
            planned_time_minutes=task.planned_time_minutes,
            status=task.status.value,
            planned_date=(
                task.planned_date.isoformat()
                if task.planned_date
                else None
            ),
            due_date=(
                task.due_date.isoformat() if task.due_date else None
            ),
            category_id=task.category_id,
            category=task.category,
            category_color=task.category_color,
            total_subtasks=len(task.subtasks),
            completed_subtasks=task.completed_subtask_count,
            open_subtasks=task.open_subtask_count,
            subtasks=tuple(
                SubtaskView.from_subtask(subtask)
                for subtask in task.subtasks
            ),
            actual_time_seconds=task.actual_time_seconds,
            elapsed_time_seconds=task.elapsed_time_seconds,
            created_at=task.created_at.isoformat() if task.created_at else None,
            completed_at=task.completed_at.isoformat() if task.completed_at else None,
            active_work_session_id=(
                task.active_work_session.id
                if task.active_work_session
                else None
            ),
            planning_missed=task.is_planning_missed(current_date),
            overdue=task.is_overdue(current_date),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "plannedTimeMinutes": self.planned_time_minutes,
            "status": self.status,
            "plannedDate": self.planned_date,
            "dueDate": self.due_date,
            "categoryId": self.category_id,
            "category": self.category,
            "categoryColor": self.category_color,
            "totalSubtasks": self.total_subtasks,
            "completedSubtasks": self.completed_subtasks,
            "openSubtasks": self.open_subtasks,
            "subtasks": [subtask.to_dict() for subtask in self.subtasks],
            "actualTimeSeconds": self.actual_time_seconds,
            "elapsedTimeSeconds": self.elapsed_time_seconds,
            "createdAt": self.created_at,
            "completedAt": self.completed_at,
            "activeWorkSessionId": self.active_work_session_id,
            "planningMissed": self.planning_missed,
            "overdue": self.overdue,
        }


class CreateTask:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, title: str) -> TaskView:
        return TaskView.from_task(self._repository.create(title))


class UpdateTaskDetails:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(
        self,
        task_id: int,
        title: str,
        description: str,
        priority: TaskPriority | None,
        planned_time_minutes: int | None,
    ) -> TaskView:
        task = self._repository.get(task_id)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")

        updated_task = task.update_details(
            title,
            description,
            priority,
            planned_time_minutes,
        )
        self._repository.save(updated_task)
        return TaskView.from_task(updated_task)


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


class SetDueDate:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int, due_date: date | None) -> TaskView:
        task = self._repository.set_due_date(task_id, due_date)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


class AddSubtask:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int, title: str) -> TaskView:
        current = self._repository.get(task_id)
        if current is not None and current.status is TaskStatus.COMPLETED:
            raise CompletedChecklistLocked()
        subtask = Subtask.create(title)
        task = self._repository.add_subtask(task_id, subtask.title)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


class ToggleSubtask:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def execute(self, task_id: int, subtask_id: int) -> TaskView:
        current = self._repository.get(task_id)
        if current is not None and current.status is TaskStatus.COMPLETED:
            raise CompletedChecklistLocked()
        task = self._repository.toggle_subtask(task_id, subtask_id)
        if task is None:
            raise TaskNotFound(f"Task {task_id} was not found.")
        return TaskView.from_task(task)


class ToggleTaskCompletion:
    def __init__(
        self,
        repository: TaskRepository,
    ) -> None:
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
    "ArchiveCategory",
    "ArchivedCategoryCannotBeAssigned",
    "ActiveWorkSessionExists",
    "AssignTaskCategory",
    "CategoryNotFound",
    "CategoryView",
    "CreateCategory",
    "CreateTask",
    "ListWeekTasks",
    "PlanTask",
    "SetDueDate",
    "SubtaskView",
    "TaskCompletionBlocked",
    "TaskCompletionBlockedByActiveWorkSession",
    "TaskNotFound",
    "StartWorkSession",
    "StopWorkSession",
    "WorkSessionNotFound",
    "TaskView",
    "ToggleSubtask",
    "ToggleTaskCompletion",
    "UpdateCategory",
    "UpdateTaskDetails",
]
