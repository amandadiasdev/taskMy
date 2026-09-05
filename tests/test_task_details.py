import tempfile
import unittest
from pathlib import Path

from backend.application.task_use_cases import UpdateTaskDetails
from backend.domain.task import InvalidPlannedTime, TaskPriority, TaskStatus
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class TaskDetailsIntegrationTests(unittest.TestCase):
    def test_updates_and_persists_task_details(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            repository = SQLiteTaskRepository(SQLiteDatabase(database_path))
            task = repository.create("Draft task")
            use_case = UpdateTaskDetails(repository)

            updated = use_case.execute(
                task.id,
                "Write final report",
                "  Review the results with **care**.  ",
                TaskPriority.HIGH,
                90,
            )

            reopened_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            restored = reopened_repository.get(task.id)

            self.assertEqual(updated.title, "Write final report")
            self.assertEqual(
                updated.description,
                "Review the results with **care**.",
            )
            self.assertEqual(updated.priority, "high")
            self.assertEqual(updated.planned_time_minutes, 90)
            self.assertIsNotNone(restored)
            self.assertEqual(restored.title, updated.title)
            self.assertEqual(restored.description, updated.description)
            self.assertEqual(restored.priority, TaskPriority.HIGH)
            self.assertEqual(restored.planned_time_minutes, 90)
            self.assertEqual(restored.status, TaskStatus.NOT_STARTED)
            self.assertIsNone(restored.planned_date)

    def test_rejects_non_positive_planned_time_before_persisting(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            repository = SQLiteTaskRepository(SQLiteDatabase(database_path))
            task = repository.create("Keep current details")
            use_case = UpdateTaskDetails(repository)

            with self.assertRaises(InvalidPlannedTime):
                use_case.execute(
                    task.id,
                    "Changed title",
                    "Changed description",
                    TaskPriority.LOW,
                    0,
                )

            restored = repository.get(task.id)

            self.assertIsNotNone(restored)
            self.assertEqual(restored.title, "Keep current details")
            self.assertIsNone(restored.description)
            self.assertIsNone(restored.priority)
            self.assertIsNone(restored.planned_time_minutes)


if __name__ == "__main__":
    unittest.main()
