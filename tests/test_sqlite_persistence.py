import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from backend.domain.task import TaskStatus
from backend.domain.work_session import WorkSession
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class SQLitePersistenceTests(unittest.TestCase):
    def test_interrupted_migration_can_be_retried_without_partial_schema(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            with database.connect() as connection:
                connection.execute(
                    "CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, "
                    "applied_at TEXT NOT NULL)"
                )
                SQLiteDatabase._apply_schema_v1(connection)
                # A real SQLite failure after ALTER TABLE has already run.
                connection.execute(
                    "CREATE TRIGGER interrupt_migration BEFORE INSERT ON "
                    "schema_migrations WHEN NEW.version = 2 BEGIN "
                    "SELECT RAISE(ABORT, 'Interrupted migration'); END"
                )

            with self.assertRaisesRegex(sqlite3.IntegrityError, "Interrupted"):
                database.initialize()
            with database.connect() as connection:
                connection.execute("DROP TRIGGER interrupt_migration")

            database.initialize()
            repository = SQLiteTaskRepository(database)
            task = repository.create("Migration recovered")
            self.assertEqual(repository.get(task.id).title, "Migration recovered")

    def test_connection_is_closed_after_commit_or_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            database.initialize()
            with database.connect() as connection:
                connection.execute("INSERT INTO tasks (title, status, created_at) "
                                   "VALUES ('Saved', 'not_started', '2026-09-06T12:00:00Z')")
            try:
                with self.assertRaises(sqlite3.ProgrammingError):
                    connection.execute("SELECT 1")
            finally:
                connection.close()

            with self.assertRaisesRegex(RuntimeError, "Interrupted"):
                with database.connect() as failed_connection:
                    failed_connection.execute("DELETE FROM tasks")
                    raise RuntimeError("Interrupted")
            try:
                with self.assertRaises(sqlite3.ProgrammingError):
                    failed_connection.execute("SELECT 1")
            finally:
                failed_connection.close()
            self.assertEqual(SQLiteTaskRepository(database).get(1).title, "Saved")

    def test_completed_status_survives_a_new_repository_instance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            first_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            task = first_repository.create("Persist this task")
            first_repository.save(task.complete())

            second_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            restored_task = second_repository.get(task.id)

            self.assertIsNotNone(restored_task)
            self.assertEqual(restored_task.status, TaskStatus.COMPLETED)

    def test_planning_and_subtask_progress_survive_a_new_repository_instance(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            first_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            task = first_repository.create("Persist planning")

            planned_task = first_repository.plan_task(
                task.id,
                date(2026, 9, 8),
            )
            self.assertIsNotNone(planned_task)
            self.assertEqual(planned_task.status, TaskStatus.NOT_STARTED)
            first_repository.set_due_date(task.id, date(2026, 9, 30))
            first_repository.add_subtask(task.id, "Review sources")
            first_repository.toggle_subtask(task.id, 1)

            second_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            restored_task = second_repository.get(task.id)

            self.assertIsNotNone(restored_task)
            self.assertEqual(restored_task.planned_date, date(2026, 9, 8))
            self.assertEqual(restored_task.due_date, date(2026, 9, 30))
            self.assertEqual(restored_task.completed_subtask_count, 1)
            self.assertEqual(restored_task.open_subtask_count, 0)

    def test_latest_schema_migrates_a_v1_database(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")

            database.path.parent.mkdir(parents=True, exist_ok=True)
            with database.connect() as connection:
                connection.execute(
                    """
                    CREATE TABLE schema_migrations (
                        version INTEGER PRIMARY KEY,
                        applied_at TEXT NOT NULL
                    )
                    """
                )
                SQLiteDatabase._apply_schema_v1(connection)

            database.initialize()

            with database.connect() as connection:
                columns = {
                    row["name"]
                    for row in connection.execute("PRAGMA table_info(tasks)")
                }
                note_columns = {
                    row["name"]
                    for row in connection.execute("PRAGMA table_info(notes)")
                }
                category_columns = {
                    row["name"]
                    for row in connection.execute(
                        "PRAGMA table_info(categories)"
                    )
                }
                tables = {
                    row["name"]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }
                version = connection.execute(
                    "SELECT MAX(version) FROM schema_migrations"
                ).fetchone()[0]

            self.assertIn("due_date", columns)
            self.assertIn("description", columns)
            self.assertIn("priority", columns)
            self.assertIn("planned_time_minutes", columns)
            self.assertIn("trashed_at", columns)
            self.assertIn("work_sessions", tables)
            self.assertIn("notes", tables)
            self.assertIn("pinned", note_columns)
            self.assertIn("archived", note_columns)
            self.assertIn("trashed_at", note_columns)
            self.assertIn("backup_settings", tables)
            self.assertIn("appearance_settings", tables)
            self.assertIn("emoji", category_columns)
            self.assertEqual(version, 14)

    def test_latest_schema_migrates_an_existing_v10_database(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")

            database.path.parent.mkdir(parents=True, exist_ok=True)
            with database.connect() as connection:
                connection.execute(
                    """
                    CREATE TABLE schema_migrations (
                        version INTEGER PRIMARY KEY,
                        applied_at TEXT NOT NULL
                    )
                    """
                )
                for version in range(1, 11):
                    getattr(SQLiteDatabase, f"_apply_schema_v{version}")(connection)

            database.initialize()

            with database.connect() as connection:
                version = connection.execute(
                    "SELECT MAX(version) FROM schema_migrations"
                ).fetchone()[0]
                settings = connection.execute(
                    "SELECT theme FROM appearance_settings WHERE id = 1"
                ).fetchone()

            self.assertEqual(version, 14)
            self.assertEqual(settings["theme"], "light")

    def test_category_migration_handles_a_legacy_non_hex_color(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")

            database.path.parent.mkdir(parents=True, exist_ok=True)
            with database.connect() as connection:
                connection.execute(
                    """
                    CREATE TABLE schema_migrations (
                        version INTEGER PRIMARY KEY,
                        applied_at TEXT NOT NULL
                    )
                    """
                )
                SQLiteDatabase._apply_schema_v1(connection)
                connection.execute(
                    """
                    INSERT INTO tasks (
                        title, status, category, category_color, created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        "Legacy task",
                        "not_started",
                        "Legacy",
                        "blue",
                        "2026-09-03T12:00:00+00:00",
                    ),
                )

            database.initialize()
            repository = SQLiteTaskRepository(database)
            task = repository.get(1)

            self.assertIsNotNone(task)
            category = repository.get_category(task.category_id)
            self.assertEqual(task.category, "Legacy")
            self.assertEqual(task.category_color, "#7A8B99")
            self.assertIsNotNone(category)
            self.assertEqual(category.emoji, "📁")

    def test_work_session_duration_survives_a_new_repository_instance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            first_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            task = first_repository.create("Persist work time")
            started_at = datetime(2026, 9, 3, 12, 0, tzinfo=timezone.utc)
            ended_at = started_at + timedelta(minutes=25)
            session = WorkSession.start(
                task_id=task.id,
                started_at=started_at,
                reference_time=started_at,
            )
            persisted_session = first_repository.start_work_session(
                session,
                task.start(),
            )
            first_repository.stop_work_session(
                persisted_session.stop(ended_at, reference_time=ended_at)
            )

            second_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            restored_task = second_repository.get(task.id)

            self.assertIsNotNone(restored_task)
            self.assertEqual(restored_task.actual_time_seconds, 25 * 60)
            self.assertEqual(restored_task.work_sessions[0].task_id, task.id)


if __name__ == "__main__":
    unittest.main()
