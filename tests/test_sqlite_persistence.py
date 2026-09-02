import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()

