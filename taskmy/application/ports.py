from __future__ import annotations

from datetime import date
from typing import Protocol

from taskmy.domain.task import Task
from taskmy.domain.work_session import WorkSession


class TaskRepository(Protocol):
    """Small seam used by task use cases to access persisted tasks."""

    def create(self, title: str) -> Task:
        ...

    def get(self, task_id: int) -> Task | None:
        ...

    def list_for_week(self, week_start: date) -> list[Task]:
        ...

    def save(self, task: Task) -> None:
        ...

    def plan_task(self, task_id: int, planned_date: date | None) -> Task | None:
        ...

    def add_subtask(self, task_id: int, title: str) -> Task | None:
        ...

    def toggle_subtask(self, task_id: int, subtask_id: int) -> Task | None:
        ...

    def set_due_date(self, task_id: int, due_date: date | None) -> Task | None:
        ...

    def get_active_work_session(self) -> WorkSession | None:
        ...

    def get_active_work_session_for_task(
        self,
        task_id: int,
    ) -> WorkSession | None:
        ...

    def start_work_session(
        self,
        session: WorkSession,
        task: Task,
    ) -> WorkSession:
        ...

    def stop_work_session(
        self,
        session: WorkSession,
    ) -> WorkSession:
        ...
