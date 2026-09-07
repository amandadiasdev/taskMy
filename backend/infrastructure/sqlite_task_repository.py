from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone

from backend.domain.category import Category, DuplicateCategoryName
from backend.domain.task import Subtask, Task, TaskPriority, TaskStatus
from backend.domain.work_session import (
    ActiveWorkSessionExists,
    WorkSession,
    WorkSessionNotFound,
)
from backend.infrastructure.sqlite_database import SQLiteDatabase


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
                INSERT INTO tasks (title, status, created_at, sort_order)
                VALUES (?, ?, ?, (SELECT COALESCE(MAX(sort_order), -1) + 1 FROM tasks WHERE planned_date IS NULL AND trashed_at IS NULL AND archived_at IS NULL))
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

    def create_category(
        self,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> Category:
        category = Category.create(name, color, emoji)
        created_at = category.created_at or datetime.now(timezone.utc)
        updated_at = category.updated_at or created_at
        try:
            with self._database.connect() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO categories (
                        name, color, emoji, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        category.name,
                        category.color,
                        category.emoji,
                        created_at.isoformat(),
                        updated_at.isoformat(),
                    ),
                )
        except sqlite3.IntegrityError as error:
            if "categories.name" not in str(error):
                raise
            raise DuplicateCategoryName() from error
        return Category(
            id=int(cursor.lastrowid),
            name=category.name,
            color=category.color,
            emoji=category.emoji,
            created_at=created_at,
            updated_at=updated_at,
        )

    def get_category(self, category_id: int) -> Category | None:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM categories WHERE id = ?",
                (category_id,),
            ).fetchone()
            return self._row_to_category(row) if row else None

    def list_categories(
        self,
        include_archived: bool = False,
    ) -> list[Category]:
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM categories
                WHERE ? = 1 OR archived = 0
                ORDER BY name COLLATE NOCASE, id
                """,
                (int(include_archived),),
            ).fetchall()
            return [self._row_to_category(row) for row in rows]

    def update_category(
        self,
        category_id: int,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> Category | None:
        category = self.get_category(category_id)
        if category is None:
            return None

        updated_category = (
            category.rename(name).recolor(color).change_emoji(emoji)
        )
        try:
            with self._database.connect() as connection:
                connection.execute(
                    """
                    UPDATE categories
                    SET name = ?, color = ?, emoji = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        updated_category.name,
                        updated_category.color,
                        updated_category.emoji,
                        updated_category.updated_at.isoformat(),
                        category_id,
                    ),
                )
                connection.execute(
                    """
                    UPDATE tasks
                    SET category = ?, category_color = ?
                    WHERE category_id = ?
                    """,
                    (
                        updated_category.name,
                        updated_category.color,
                        category_id,
                    ),
                )
        except sqlite3.IntegrityError as error:
            if "categories.name" not in str(error):
                raise
            raise DuplicateCategoryName() from error
        return updated_category

    def archive_category(self, category_id: int) -> Category | None:
        category = self.get_category(category_id)
        if category is None:
            return None

        archived_category = category.archive()
        with self._database.connect() as connection:
            connection.execute(
                """
                UPDATE categories
                SET archived = 1, updated_at = ?
                WHERE id = ?
                """,
                (archived_category.updated_at.isoformat(), category_id),
            )
        return archived_category

    def get(self, task_id: int) -> Task | None:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NULL",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, row) if row else None

    def get_trashed(self, task_id: int) -> Task | None:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NOT NULL",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, row) if row else None

    def list_for_week(self, week_start: date) -> list[Task]:
        week_end = date.fromordinal(week_start.toordinal() + 5)
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM tasks
                WHERE trashed_at IS NULL AND archived_at IS NULL
                  AND (
                    planned_date IS NULL
                    OR planned_date BETWEEN ? AND ?
                  )
                ORDER BY
                    CASE WHEN planned_date IS NULL THEN 0 ELSE 1 END,
                    planned_date,
                    sort_order,
                    id
                """,
                (week_start.isoformat(), week_end.isoformat()),
            ).fetchall()
            return [self._row_to_task(connection, row) for row in rows]

    def list_dashboard_tasks(self) -> list[Task]:
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM tasks WHERE trashed_at IS NULL AND archived_at IS NULL ORDER BY id"
            ).fetchall()
            return [self._row_to_task(connection, row) for row in rows]

    def list_all_tasks(self, archived: bool = False) -> list[Task]:
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM tasks WHERE trashed_at IS NULL "
                "AND (archived_at IS NOT NULL) = ? ORDER BY sort_order, id",
                (int(archived),),
            ).fetchall()
            return [self._row_to_task(connection, row) for row in rows]

    def welcome_dismissed(self) -> bool:
        with self._database.connect() as connection:
            return bool(connection.execute("SELECT welcome_dismissed FROM interface_settings WHERE id = 1").fetchone()[0])

    def dismiss_welcome(self) -> None:
        with self._database.connect() as connection:
            connection.execute("UPDATE interface_settings SET welcome_dismissed = 1 WHERE id = 1")

    def archive_task(self, task_id: int, archived: bool) -> None:
        with self._database.connect() as connection:
            connection.execute(
                "UPDATE tasks SET archived_at = ? WHERE id = ? AND trashed_at IS NULL",
                (datetime.now(timezone.utc).isoformat() if archived else None, task_id),
            )

    def restore_category(self, category_id: int) -> None:
        with self._database.connect() as connection:
            cursor = connection.execute(
                "UPDATE categories SET archived = 0, updated_at = ? WHERE id = ?",
                (datetime.now(timezone.utc).isoformat(), category_id),
            )
            if cursor.rowcount != 1:
                raise ValueError("A categoria não foi encontrada.")

    def delete_item(self, kind: str, item_id: int) -> None:
        table = {"task": "tasks", "note": "notes"}[kind]
        with self._database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if kind == "task":
                if connection.execute("SELECT 1 FROM work_sessions WHERE task_id = ?", (item_id,)).fetchone():
                    raise ValueError("Tarefas com registros de tempo devem ser preservadas. Você pode restaurar ou arquivar esta tarefa.")
            cursor = connection.execute(f"DELETE FROM {table} WHERE id = ? AND trashed_at IS NOT NULL", (item_id,))
            if cursor.rowcount != 1:
                raise ValueError("Somente itens da lixeira podem ser excluídos permanentemente.")

    def move_task(self, task_id: int, planned_date: str | None, position: int) -> None:
        with self._database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            ids = [row["id"] for row in connection.execute(
                "SELECT id FROM tasks WHERE planned_date IS ? AND id != ? "
                "AND trashed_at IS NULL AND archived_at IS NULL ORDER BY sort_order, id",
                (planned_date, task_id),
            )]
            ids.insert(min(position, len(ids)), task_id)
            for index, item_id in enumerate(ids):
                connection.execute(
                    "UPDATE tasks SET planned_date = ?, sort_order = ? WHERE id = ?",
                    (planned_date, index, item_id),
                )

    def list_trashed(self) -> list[Task]:
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM tasks
                WHERE trashed_at IS NOT NULL
                ORDER BY trashed_at DESC, id DESC
                """
            ).fetchall()
            return [self._row_to_task(connection, row) for row in rows]

    def search_tasks(self, query: str) -> list[Task]:
        escaped_query = (
            query.strip()
            .replace("!", "!!")
            .replace("%", "!%")
            .replace("_", "!_")
        )
        pattern = f"%{escaped_query}%"
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM tasks
                WHERE trashed_at IS NULL AND archived_at IS NULL
                  AND title LIKE ? ESCAPE '!' COLLATE NOCASE
                ORDER BY created_at DESC, id DESC
                """,
                (pattern,),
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
                SET
                    title = ?,
                    description = ?,
                    priority = ?,
                    planned_time_minutes = ?,
                    status = ?,
                    completed_at = ?,
                    trashed_at = ?
                WHERE id = ?
                """,
                (
                    task.title,
                    task.description,
                    task.priority.value if task.priority else None,
                    task.planned_time_minutes,
                    task.status.value,
                    completed_at,
                    task.trashed_at.isoformat() if task.trashed_at else None,
                    task.id,
                ),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Task {task.id} was not found.")

    def plan_task(self, task_id: int, planned_date: date | None) -> Task | None:
        planned_date_value = (
            planned_date.isoformat() if planned_date else None
        )
        with self._database.connect() as connection:
            connection.execute(
                "UPDATE tasks SET planned_date = ? WHERE id = ? AND trashed_at IS NULL",
                (planned_date_value, task_id),
            )
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NULL",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, row) if row else None

    def set_due_date(self, task_id: int, due_date: date | None) -> Task | None:
        due_date_value = due_date.isoformat() if due_date else None
        with self._database.connect() as connection:
            connection.execute(
                "UPDATE tasks SET due_date = ? WHERE id = ? AND trashed_at IS NULL",
                (due_date_value, task_id),
            )
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NULL",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, row) if row else None

    def assign_category(
        self,
        task_id: int,
        category_id: int | None,
    ) -> Task | None:
        with self._database.connect() as connection:
            task_row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NULL",
                (task_id,),
            ).fetchone()
            if task_row is None:
                return None

            if category_id is None:
                category_values = (None, None, None)
            else:
                category_row = connection.execute(
                    "SELECT name, color FROM categories WHERE id = ?",
                    (category_id,),
                ).fetchone()
                if category_row is None:
                    raise LookupError(
                        f"Category {category_id} was not found."
                    )
                category_values = (
                    category_id,
                    category_row["name"],
                    category_row["color"],
                )
            connection.execute(
                """
                UPDATE tasks
                SET category_id = ?, category = ?, category_color = ?
                WHERE id = ?
                """,
                (*category_values, task_id),
            )
            updated_row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NULL",
                (task_id,),
            ).fetchone()
            return self._row_to_task(connection, updated_row)

    def add_subtask(self, task_id: int, title: str) -> Task | None:
        subtask = Subtask.create(title)
        with self._database.connect() as connection:
            task_row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NULL",
                (task_id,),
            ).fetchone()
            if task_row is None:
                return None

            connection.execute(
                """
                INSERT INTO subtasks (task_id, title, sort_order)
                VALUES (?, ?, (SELECT COALESCE(MAX(sort_order), -1) + 1 FROM subtasks WHERE task_id = ?))
                """,
                (task_id, subtask.title, task_id),
            )
            return self._row_to_task(connection, task_row)

    def toggle_subtask(self, task_id: int, subtask_id: int) -> Task | None:
        with self._database.connect() as connection:
            task_row = connection.execute(
                "SELECT * FROM tasks WHERE id = ? AND trashed_at IS NULL",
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

    def save_subtasks(self, task: Task) -> None:
        with self._database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            ids = [subtask.id for subtask in task.subtasks]
            existing = connection.execute(
                "SELECT id FROM subtasks WHERE task_id = ?", (task.id,)
            ).fetchall()
            for row in existing:
                if row["id"] not in ids:
                    connection.execute("DELETE FROM subtasks WHERE id = ?", (row["id"],))
            for position, subtask in enumerate(task.subtasks):
                connection.execute(
                    "UPDATE subtasks SET title = ?, completed = ?, sort_order = ? "
                    "WHERE id = ? AND task_id = ?",
                    (subtask.title, int(subtask.completed), position, subtask.id, task.id),
                )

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

    def list_session_records(self, task_id: int) -> list[dict]:
        with self._database.connect() as connection:
            return [{
                "id": row["id"], "startedAt": row["started_at"],
                "endedAt": row["ended_at"], "paused": bool(row["paused"]),
                "groupId": row["session_group_id"] or row["id"],
                "historicalCategory": row["historical_category"],
            } for row in connection.execute(
                "SELECT * FROM work_sessions WHERE task_id = ? ORDER BY started_at, id", (task_id,)
            )]

    @staticmethod
    def _check_overlap(connection, started_at, ended_at, excluded_id=0):
        for row in connection.execute(
            "SELECT id, started_at, ended_at FROM work_sessions WHERE id != ?", (excluded_id,)
        ):
            other_start = _parse_datetime(row["started_at"])
            other_end = _parse_datetime(row["ended_at"]) if row["ended_at"] else None
            if (ended_at is None or other_start < ended_at) and (other_end is None or started_at < other_end):
                raise ValueError("Este intervalo se sobrepõe a outra sessão de trabalho.")

    def save_interval(self, session: WorkSession) -> None:
        with self._database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            self._check_overlap(connection, session.started_at, session.ended_at, session.id)
            if session.id:
                cursor = connection.execute(
                    "UPDATE work_sessions SET started_at = ?, ended_at = ? "
                    "WHERE id = ? AND task_id = ? AND ended_at IS NOT NULL",
                    (session.started_at.isoformat(), session.ended_at.isoformat(), session.id, session.task_id),
                )
                if cursor.rowcount != 1:
                    raise ValueError("Encerre a sessão antes de corrigir seu intervalo.")
            else:
                connection.execute(
                    "INSERT INTO work_sessions (task_id, started_at, ended_at, historical_category) "
                    "VALUES (?, ?, ?, ?)",
                    (session.task_id, session.started_at.isoformat(), session.ended_at.isoformat(), session.historical_category),
                )

    def pause_session(self, task_id: int, now: datetime) -> None:
        with self._database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM work_sessions WHERE task_id = ? AND ended_at IS NULL", (task_id,)
            ).fetchone()
            if row is None:
                raise ValueError("Esta tarefa não possui sessão ativa.")
            self._row_to_work_session(row).stop(now)
            connection.execute(
                "UPDATE work_sessions SET ended_at = ?, paused = 1, "
                "session_group_id = COALESCE(session_group_id, id) WHERE id = ?",
                (now.isoformat(), row["id"]),
            )

    def resume_session(self, task_id: int, now: datetime) -> None:
        with self._database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM work_sessions WHERE task_id = ? AND paused = 1 ORDER BY id DESC LIMIT 1", (task_id,)
            ).fetchone()
            if row is None:
                raise ValueError("Não há uma sessão pausada para retomar.")
            self._check_overlap(connection, now, None)
            connection.execute("UPDATE work_sessions SET paused = 0 WHERE id = ?", (row["id"],))
            connection.execute(
                "INSERT INTO work_sessions (task_id, started_at, historical_category, session_group_id) "
                "VALUES (?, ?, ?, ?)",
                (task_id, now.isoformat(), row["historical_category"], row["session_group_id"] or row["id"]),
            )
            connection.execute("UPDATE tasks SET status = 'in_progress' WHERE id = ?", (task_id,))

    def finish_paused_session(self, task_id: int) -> None:
        with self._database.connect() as connection:
            cursor = connection.execute("UPDATE work_sessions SET paused = 0 WHERE task_id = ? AND paused = 1", (task_id,))
            if cursor.rowcount == 0:
                raise ValueError("Não há uma sessão pausada para encerrar.")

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

            if connection.execute("SELECT 1 FROM work_sessions WHERE task_id = ? AND paused = 1", (task.id,)).fetchone():
                raise ActiveWorkSessionExists()
            self._check_overlap(connection, session.started_at, None)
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
            description=row["description"],
            priority=(
                TaskPriority(row["priority"])
                if row["priority"]
                else None
            ),
            planned_time_minutes=row["planned_time_minutes"],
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
            category_id=row["category_id"],
            category=row["category"],
            category_color=row["category_color"],
            created_at=_parse_datetime(row["created_at"]),
            completed_at=(
                _parse_datetime(row["completed_at"])
                if row["completed_at"]
                else None
            ),
            trashed_at=(
                _parse_datetime(row["trashed_at"])
                if row["trashed_at"]
                else None
            ),
            subtasks=subtasks,
            work_sessions=work_sessions,
            sort_order=row["sort_order"],
            archived_at=_parse_datetime(row["archived_at"]) if row["archived_at"] else None,
        )

    @staticmethod
    def _row_to_category(row: sqlite3.Row) -> Category:
        return Category(
            id=row["id"],
            name=row["name"],
            color=row["color"],
            emoji=row["emoji"],
            archived=bool(row["archived"]),
            created_at=_parse_datetime(row["created_at"]),
            updated_at=_parse_datetime(row["updated_at"]),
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
