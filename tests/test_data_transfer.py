import json
import tempfile
import unittest
from pathlib import Path

from backend.application.data_transfer import DataTransfer, parse_task_markdown
from backend.infrastructure.sqlite_data_transfer import SQLiteDataTransferRepository
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class DataTransferTests(unittest.TestCase):
    def test_import_preview_and_full_export_preserve_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "data.sqlite3")
            repository = SQLiteTaskRepository(database)
            transfer = DataTransfer(SQLiteDataTransferRepository(database))
            text = "# Backlog\n- [ ] Study\n  Context **with formatting**\n  - [x] Read\n## 2026-09-08\n- [x] Deliver\n"
            preview = parse_task_markdown(text)
            self.assertEqual(len(preview), 2)
            self.assertEqual(preview[0]["subtasks"][0]["title"], "Read")
            transfer.import_tasks(preview)
            tasks = repository.list_all_tasks()
            self.assertEqual(tasks[0].description, "Context **with formatting**")
            self.assertTrue(tasks[0].subtasks[0].completed)
            self.assertEqual(tasks[1].planned_date.isoformat(), "2026-09-08")
            path = root / "complete.json"
            transfer.export(path, "json")
            exported = json.loads(path.read_text())
            self.assertEqual(len(exported["tables"]["tasks"]), 2)
            self.assertIn("appearance_settings", exported["tables"])
            transfer.export(root / "complete.md", "markdown")
            self.assertIn("Study", (root / "complete.md").read_text())
            self.assertEqual(len(repository.list_all_tasks()), 2)

    def test_export_cannot_replace_the_live_database(self):
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "data.sqlite3")
            repository = SQLiteTaskRepository(database)
            repository.create("Keep this task")
            transfer = DataTransfer(SQLiteDataTransferRepository(database))
            with self.assertRaises(ValueError):
                transfer.export(database.path, "json")
            self.assertEqual(repository.list_all_tasks()[0].title, "Keep this task")

    def test_invalid_markdown_and_inconsistent_completion_are_rejected(self):
        for text in ("unrecognized content", "- [x] Parent\n  - [ ] Open", "## 2026-99-99\n- [ ] Invalid date"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_task_markdown(text)
