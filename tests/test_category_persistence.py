import tempfile
import unittest
from pathlib import Path

from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class CategoryPersistenceTests(unittest.TestCase):
    def test_category_assignment_survives_a_new_repository_instance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            first_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            category = first_repository.create_category(
                "University",
                "#6C63FF",
            )
            task = first_repository.create("Review course material")

            assigned_task = first_repository.assign_category(
                task.id,
                category.id,
            )
            second_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            restored_task = second_repository.get(task.id)

            self.assertIsNotNone(assigned_task)
            self.assertIsNotNone(restored_task)
            self.assertEqual(restored_task.category_id, category.id)
            self.assertEqual(restored_task.category, "University")
            self.assertEqual(restored_task.category_color, "#6C63FF")


if __name__ == "__main__":
    unittest.main()
