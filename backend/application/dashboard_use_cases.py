from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from backend.application.ports import DashboardRepository
from backend.domain.task import Task, TaskStatus


@dataclass(frozen=True, slots=True)
class DashboardTaskView:
    id: int
    title: str

    @classmethod
    def from_task(cls, task: Task) -> DashboardTaskView:
        return cls(id=task.id, title=task.title)

    def to_dict(self) -> dict[str, object]:
        return {"id": self.id, "title": self.title}


@dataclass(frozen=True, slots=True)
class DashboardView:
    pending_tasks: int
    completed_tasks: int
    planning_missed_tasks: tuple[DashboardTaskView, ...]
    overdue_tasks: tuple[DashboardTaskView, ...]
    total_actual_time_seconds: int
    active_task: DashboardTaskView | None

    def to_dict(self) -> dict[str, object]:
        return {
            "pendingTasks": self.pending_tasks,
            "completedTasks": self.completed_tasks,
            "planningMissedTasks": [
                task.to_dict() for task in self.planning_missed_tasks
            ],
            "overdueTasks": [task.to_dict() for task in self.overdue_tasks],
            "totalActualTimeSeconds": self.total_actual_time_seconds,
            "activeTask": (
                self.active_task.to_dict() if self.active_task else None
            ),
        }


class GetDashboard:
    def __init__(self, repository: DashboardRepository) -> None:
        self._repository = repository

    def execute(self, reference_date: date | None = None) -> DashboardView:
        current_date = reference_date or date.today()
        tasks = self._repository.list_dashboard_tasks()
        pending_tasks = sum(
            task.status is not TaskStatus.COMPLETED for task in tasks
        )
        planning_missed_tasks = tuple(
            DashboardTaskView.from_task(task)
            for task in tasks
            if task.is_planning_missed(current_date)
        )
        overdue_tasks = tuple(
            DashboardTaskView.from_task(task)
            for task in tasks
            if task.is_overdue(current_date)
        )
        active_task = next(
            (
                DashboardTaskView.from_task(task)
                for task in tasks
                if task.active_work_session is not None
            ),
            None,
        )
        return DashboardView(
            pending_tasks=pending_tasks,
            completed_tasks=len(tasks) - pending_tasks,
            planning_missed_tasks=planning_missed_tasks,
            overdue_tasks=overdue_tasks,
            total_actual_time_seconds=sum(
                task.actual_time_seconds for task in tasks
            ),
            active_task=active_task,
        )


__all__ = ["DashboardTaskView", "DashboardView", "GetDashboard"]
