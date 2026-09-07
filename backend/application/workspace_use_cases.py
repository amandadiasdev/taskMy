"""Operations used by task details and workspace navigation."""

from dataclasses import replace
from datetime import date, datetime, timezone
from typing import Protocol

from backend.application.task_use_cases import TaskNotFound, TaskView, CategoryView
from backend.domain.task import SubtaskNotFound, Task
from backend.domain.work_session import WorkSession


class WorkspaceRepository(Protocol):
    def get(self, task_id: int) -> Task | None: ...
    def save_subtasks(self, task: Task) -> None: ...
    def list_all_tasks(self, archived: bool = False) -> list[Task]: ...
    def move_task(self, task_id: int, planned_date: str | None, position: int) -> None: ...
    def archive_task(self, task_id: int, archived: bool) -> None: ...
    def list_session_records(self, task_id: int) -> list[dict]: ...
    def save_interval(self, session: WorkSession) -> None: ...
    def pause_session(self, task_id: int, now: datetime) -> None: ...
    def resume_session(self, task_id: int, now: datetime) -> None: ...
    def finish_paused_session(self, task_id: int) -> None: ...
    def delete_item(self, kind: str, item_id: int) -> None: ...
    def restore_category(self, category_id: int) -> None: ...
    def list_categories(self, include_archived: bool = False): ...
    def save(self, task: Task) -> None: ...
    def welcome_dismissed(self) -> bool: ...
    def dismiss_welcome(self) -> None: ...


class WorkspaceActions:
    def __init__(self, repository: WorkspaceRepository):
        self.repository = repository

    def get_task(self, task_id: int) -> Task:
        task = self.repository.get(task_id)
        if task is None:
            raise TaskNotFound()
        return task

    def task_view(self, task_id: int) -> dict:
        task = self.get_task(task_id)
        result = TaskView.from_task(task).to_dict()
        result.update(
            archived=task.archived_at is not None,
            sortOrder=task.sort_order,
            createdAt=task.created_at.isoformat() if task.created_at else None,
            completedAt=task.completed_at.isoformat() if task.completed_at else None,
        )
        return result

    def list_tasks(self, archived: bool = False) -> list[dict]:
        return [self.task_view(task.id) for task in self.repository.list_all_tasks(archived)]

    def move_task(self, task_id: int, planned_date: str, position: int):
        task = self.get_task(task_id)
        if task.archived_at is not None:
            raise ValueError("Restaure a tarefa antes de planejar.")
        value = date.fromisoformat(planned_date).isoformat() if planned_date else None
        if position < 0:
            raise ValueError("A posição deve ser zero ou maior.")
        self.repository.move_task(task_id, value, position)

    def archive_task(self, task_id: int, archived: bool):
        task = self.get_task(task_id)
        if task.active_work_session is not None:
            raise ValueError("Encerre a sessão antes de arquivar a tarefa.")
        self.repository.archive_task(task_id, archived)

    def list_sessions(self, task_id: int):
        self.get_task(task_id)
        return self.repository.list_session_records(task_id)

    def save_interval(self, task_id: int, session_id: int, start: str, end: str):
        task = self.get_task(task_id)
        started = datetime.fromisoformat(start)
        ended = datetime.fromisoformat(end)
        if started.tzinfo is None or ended.tzinfo is None:
            raise ValueError("Informe datas com fuso horário.")
        started = started.astimezone(timezone.utc)
        ended = ended.astimezone(timezone.utc)
        session = WorkSession.start(task_id, started, task.category).stop(ended)
        self.repository.save_interval(replace(session, id=session_id))

    def pause_session(self, task_id: int):
        self.get_task(task_id)
        self.repository.pause_session(task_id, datetime.now(timezone.utc))

    def resume_session(self, task_id: int):
        task = self.get_task(task_id)
        task.start()
        if task.archived_at is not None:
            raise ValueError("Restaure a tarefa antes de retomar uma sessão.")
        self.repository.resume_session(task_id, datetime.now(timezone.utc))

    def finish_paused_session(self, task_id: int):
        self.get_task(task_id)
        self.repository.finish_paused_session(task_id)

    def delete_item(self, kind: str, item_id: int, confirmed: bool):
        if confirmed is not True:
            raise ValueError("Confirme a exclusão permanente. Esta ação não pode ser desfeita.")
        if kind not in ("task", "note"):
            raise ValueError("Tipo de item inválido.")
        self.repository.delete_item(kind, item_id)

    def restore_category(self, category_id: int):
        self.repository.restore_category(category_id)

    def list_categories(self):
        return [CategoryView.from_category(c).to_dict() for c in self.repository.list_categories(True)]

    def mark_in_progress(self, task_id: int):
        task = self.get_task(task_id)
        self.repository.save(task.start())

    def welcome_dismissed(self):
        return self.repository.welcome_dismissed()

    def dismiss_welcome(self):
        self.repository.dismiss_welcome()

    def _subtask_index(self, task: Task, subtask_id: int) -> int:
        for index, subtask in enumerate(task.subtasks):
            if subtask.id == subtask_id:
                return index
        raise SubtaskNotFound()

    def edit_subtask(self, task_id: int, subtask_id: int, title: str):
        task = self.get_task(task_id)
        index = self._subtask_index(task, subtask_id)
        subtasks = list(task.subtasks)
        subtasks[index] = replace(subtasks[index], title=title.strip())
        self.repository.save_subtasks(replace(task, subtasks=tuple(subtasks)))

    def remove_subtask(self, task_id: int, subtask_id: int):
        task = self.get_task(task_id)
        self._subtask_index(task, subtask_id)
        self.repository.save_subtasks(replace(
            task, subtasks=tuple(s for s in task.subtasks if s.id != subtask_id)
        ))

    def move_subtask(self, task_id: int, subtask_id: int, direction: int):
        task = self.get_task(task_id)
        index = self._subtask_index(task, subtask_id)
        if direction not in (-1, 1):
            raise ValueError("Escolha subir ou descer uma posição.")
        target = index + direction
        if 0 <= target < len(task.subtasks):
            subtasks = list(task.subtasks)
            subtasks[index], subtasks[target] = subtasks[target], subtasks[index]
            self.repository.save_subtasks(replace(task, subtasks=tuple(subtasks)))
