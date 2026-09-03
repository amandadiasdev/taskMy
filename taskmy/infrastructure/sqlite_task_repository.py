from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone

from taskmy.domain.task import Subtask, Task, TaskStatus
from taskmy.domain.work_session import (
    ActiveWorkSessionExists,
    WorkSession,
    WorkSessionNotFound,
)
from taskmy.infrastructure.sqlite_database import SQLiteDatabase


def _parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class SQLiteTaskRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self._database = database
        self._database.initialize()

    def create(self, title: str) -> Task:
        task = Task.create(title)
        created_at = task.created_at or datetime.now(timezone.utc)
        with self._database.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks (title, status, created_at)
                VALUES (?, ?, ?)
                """,
                (task.title, task.status.value, created_at.isoformat()),
            )
            task_id = cursor.lastrowid

        return Task(
            id=int(task_id),
            title=task.title,
            status=task.status,
            created_at=created_at,
        )

    def get(self, task_id: int) -> Task | None:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, row) if row else None

    def list_for_week(self, week_start: date) -> list[Task]:
        week_end = date.fromordinal(week_start.toordinal() + 6)
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM tasks
                WHERE planned_date IS NULL
                   OR planned_date BETWEEN ? AND ?
                ORDER BY
                    CASE WHEN planned_date IS NULL THEN 0 ELSE 1 END,
                    planned_date,
                    sort_order,
                    id
                """,
                (week_start.isoformat(), week_end.isoformat()),
            ).fetchall()
            return [self._row_to_task(connection, row) for row in rows]

    def save(self, task: Task) -> None:
        completed_at = (
            task.completed_at.isoformat() if task.completed_at else None
        )
        with self._database.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks
                SET status = ?, completed_at = ?
                WHERE id = ?
                """,
                (task.status.value, completed_at, task.id),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Task {task.id} was not found.")

    def plan_task(self, task_id: int, planned_date: date | None) -> Task | None:
        planned_date_value = (
            planned_date.isoformat() if planned_date else None
        )
        with self._database.connect() as connection:
            connection.execute(
                "UPDATE tasks SET planned_date = ? WHERE id = ?",
                (planned_date_value, task_id),
            )
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, row) if row else None

    def set_due_date(self, task_id: int, due_date: date | None) -> Task | None:
        due_date_value = due_date.isoformat() if due_date else None
        with self._database.connect() as connection:
            connection.execute(
                "UPDATE tasks SET due_date = ? WHERE id = ?",
                (due_date_value, task_id),
            )
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, row) if row else None

    def add_subtask(self, task_id: int, title: str) -> Task | None:
        subtask = Subtask.create(title)
        with self._database.connect() as connection:
            task_row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            if task_row is None:
                return None

            connection.execute(
                """
                INSERT INTO subtasks (task_id, title)
                VALUES (?, ?)
                """,
                (task_id, subtask.title),
            )
            return self._row_to_task(connection, task_row)

    def toggle_subtask(self, task_id: int, subtask_id: int) -> Task | None:
        with self._database.connect() as connection:
            task_row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            if task_row is None:
                return None

            task = self._row_to_task(connection, task_row)
            updated_task = task.toggle_subtask(subtask_id)
            updated_subtask = next(
                subtask
                for subtask in updated_task.subtasks
                if subtask.id == subtask_id
            )
            connection.execute(
                """
                UPDATE subtasks
                SET completed = ?
                WHERE id = ? AND task_id = ?
                """,
                (int(updated_subtask.completed), subtask_id, task_id),
            )
            return updated_task

    def get_active_work_session(self) -> WorkSession | None:
        with self._database.connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM work_sessions
                WHERE ended_at IS NULL
                ORDER BY id
                LIMIT 1
                """
            ).fetchone()
            return self._row_to_work_session(row) if row else None

    def get_active_work_session_for_task(
        self,
        task_id: int,
    ) -> WorkSession | None:
        with self._database.connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM work_sessions
                WHERE task_id = ? AND ended_at IS NULL
                ORDER BY id
                LIMIT 1
                """,
                (task_id,),
            ).fetchone()
            return self._row_to_work_session(row) if row else None

    def start_work_session(
        self,
        session: WorkSession,
        task: Task,
    ) -> WorkSession:
        with self._database.connect() as connection:
            active_row = connection.execute(
                "SELECT id FROM work_sessions WHERE ended_at IS NULL LIMIT 1"
            ).fetchone()
            if active_row is not None:
                raise ActiveWorkSessionExists()

            cursor = connection.execute(
                """
                UPDATE tasks
                SET status = ?, completed_at = ?
                WHERE id = ?
                """,
                (task.status.value, None, task.id),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Task {task.id} was not found.")

            try:
                cursor = connection.execute(
                    """
                    INSERT INTO work_sessions (
                        task_id,
                        started_at,
                        historical_category
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        session.task_id,
                        session.started_at.isoformat(),
                        session.historical_category,
                    ),
                )
            except sqlite3.IntegrityError as error:
                if "one_active_work_session" not in str(error):
                    raise
                raise ActiveWorkSessionExists() from error

            return WorkSession(
                id=int(cursor.lastrowid),
                task_id=session.task_id,
                started_at=session.started_at,
                historical_category=session.historical_category,
            )

    def stop_work_session(self, session: WorkSession) -> WorkSession:
        if session.ended_at is None:
            raise WorkSessionNotFound()

        with self._database.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE work_sessions
                SET ended_at = ?
                WHERE id = ? AND ended_at IS NULL
                """,
                (session.ended_at.isoformat(), session.id),
            )
            if cursor.rowcount != 1:
                raise WorkSessionNotFound()
        return session

    @staticmethod
    def _row_to_task(
        connection: sqlite3.Connection,
        row: sqlite3.Row,
    ) -> Task:
        subtask_rows = connection.execute(
            """
            SELECT id, title, completed
            FROM subtasks
            WHERE task_id = ?
            ORDER BY sort_order, id
            """,
            (row["id"],),
        ).fetchall()
        subtasks = tuple(
            Subtask(
                id=subtask_row["id"],
                title=subtask_row["title"],
                completed=bool(subtask_row["completed"]),
            )
            for subtask_row in subtask_rows
        )
        session_rows = connection.execute(
            """
            SELECT id, task_id, started_at, ended_at, historical_category
            FROM work_sessions
            WHERE task_id = ?
            ORDER BY started_at, id
            """,
            (row["id"],),
        ).fetchall()
        work_sessions = tuple(
            SQLiteTaskRepository._row_to_work_session(session_row)
            for session_row in session_rows
        )
        return Task(
            id=row["id"],
            title=row["title"],
            status=TaskStatus(row["status"]),
            planned_date=(
                date.fromisoformat(row["planned_date"])
                if row["planned_date"]
                else None
            ),
            due_date=(
                date.fromisoformat(row["due_date"])
                if row["due_date"]
                else None
            ),
            category=row["category"],
            category_color=row["category_color"],
            created_at=_parse_datetime(row["created_at"]),
            completed_at=(
                _parse_datetime(row["completed_at"])
                if row["completed_at"]
                else None
            ),
            subtasks=subtasks,
            work_sessions=work_sessions,
            sort_order=row["sort_order"],
        )

    @staticmethod
    def _row_to_work_session(
        row: sqlite3.Row,
    ) -> WorkSession:
        return WorkSession(
            id=row["id"],
            task_id=row["task_id"],
            started_at=_parse_datetime(row["started_at"]),
            ended_at=(
                _parse_datetime(row["ended_at"])
                if row["ended_at"]
                else None
            ),
            historical_category=row["historical_category"],
        )
