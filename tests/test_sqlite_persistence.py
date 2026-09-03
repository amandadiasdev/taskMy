import tempfile
import unittest
from datetime import date
from pathlib import Path

from taskmy.domain.task import TaskStatus
from taskmy.infrastructure.sqlite_database import SQLiteDatabase
from taskmy.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class SQLitePersistenceTests(unittest.TestCase):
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

    def test_schema_v2_migrates_a_v1_database(self) -> None:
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
                version = connection.execute(
                    "SELECT MAX(version) FROM schema_migrations"
                ).fetchone()[0]

            self.assertIn("due_date", columns)
            self.assertEqual(version, 2)


if __name__ == "__main__":
    unittest.main()
