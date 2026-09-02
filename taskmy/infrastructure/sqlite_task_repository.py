from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone

from taskmy.domain.task import Subtask, Task, TaskStatus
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
        return Task(
            id=row["id"],
            title=row["title"],
            status=TaskStatus(row["status"]),
            planned_date=row["planned_date"],
            category=row["category"],
            category_color=row["category_color"],
            created_at=_parse_datetime(row["created_at"]),
            completed_at=(
                _parse_datetime(row["completed_at"])
                if row["completed_at"]
                else None
            ),
            subtasks=subtasks,
            sort_order=row["sort_order"],
        )

