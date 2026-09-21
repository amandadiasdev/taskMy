from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta

from backend.application.ports import DashboardRepository
from backend.domain.task import Task, TaskStatus
from backend.application.gift_use_cases import GiftRepository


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
class ScheduledTaskView:
    id: int
    title: str
    planned: bool
    due: bool
    completed: bool


@dataclass(frozen=True, slots=True)
class DashboardDayView:
    date: str
    tasks: tuple[ScheduledTaskView, ...]


@dataclass(frozen=True, slots=True)
class BirthdayView:
    id: int
    name: str
    date: str
    days_until: int

    def to_dict(self) -> dict[str, object]:
        return {"id": self.id, "name": self.name, "date": self.date, "daysUntil": self.days_until}


@dataclass(frozen=True, slots=True)
class DashboardView:
    pending_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    planning_missed_tasks: tuple[DashboardTaskView, ...]
    overdue_tasks: tuple[DashboardTaskView, ...]
    total_actual_time_seconds: int
    total_elapsed_time_seconds: int
    active_task: DashboardTaskView | None
    days: tuple[DashboardDayView, ...] = ()
    birthdays: tuple[BirthdayView, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "days": [asdict(day) for day in self.days],
            "birthdays": [person.to_dict() for person in self.birthdays],
            "pendingTasks": self.pending_tasks,
            "completedTasks": self.completed_tasks,
            "inProgressTasks": self.in_progress_tasks,
            "planningMissedTasks": [
                task.to_dict() for task in self.planning_missed_tasks
            ],
            "overdueTasks": [task.to_dict() for task in self.overdue_tasks],
            "totalActualTimeSeconds": self.total_actual_time_seconds,
            "totalElapsedTimeSeconds": self.total_elapsed_time_seconds,
            "activeTask": (
                self.active_task.to_dict() if self.active_task else None
            ),
        }


class GetDashboard:
    def __init__(self, repository: DashboardRepository, gift_repository: GiftRepository | None = None) -> None:
        self._repository = repository
        self._gift_repository = gift_repository

    def execute(self, reference_date: date | None = None) -> DashboardView:
        current_date = reference_date or date.today()
        tasks = self._repository.list_dashboard_tasks()
        days = []
        for offset in range(3):
            day = current_date + timedelta(days=offset)
            scheduled = tuple(
                ScheduledTaskView(task.id, task.title, task.planned_date == day,
                                  task.due_date == day, task.status is TaskStatus.COMPLETED)
                for task in sorted(tasks, key=lambda task: (task.status is TaskStatus.COMPLETED, task.id))
                if task.planned_date == day or task.due_date == day
            )
            days.append(DashboardDayView(day.isoformat(), scheduled))
        birthdays = []
        for person in self._gift_repository.list_people() if self._gift_repository else []:
            upcoming = person.next_birthday(current_date)
            if upcoming is not None and (upcoming - current_date).days <= 30:
                birthdays.append(BirthdayView(person.id, person.name, upcoming.isoformat(), (upcoming - current_date).days))
        birthdays.sort(key=lambda person: (person.days_until, person.name.casefold(), person.id))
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
            in_progress_tasks=sum(
                task.status is TaskStatus.IN_PROGRESS for task in tasks
            ),
            planning_missed_tasks=planning_missed_tasks,
            overdue_tasks=overdue_tasks,
            total_actual_time_seconds=sum(
                task.actual_time_seconds for task in tasks
            ),
            total_elapsed_time_seconds=sum(
                task.elapsed_time_seconds or 0 for task in tasks
            ),
            active_task=active_task,
            days=tuple(days),
            birthdays=tuple(birthdays),
        )


__all__ = ["DashboardTaskView", "DashboardView", "GetDashboard"]
