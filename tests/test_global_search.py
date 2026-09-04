import tempfile
import unittest
from pathlib import Path

from taskmy.application.search_use_cases import (
    GlobalSearch,
    NoteSearchSource,
    TaskSearchSource,
)
from taskmy.domain.note import Note
from taskmy.infrastructure.sqlite_database import SQLiteDatabase
from taskmy.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from taskmy.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class GlobalSearchIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = SQLiteDatabase(
            Path(self.temporary_directory.name) / "taskmy.sqlite3"
        )
        self.task_repository = SQLiteTaskRepository(database)
        self.note_repository = SQLiteNoteRepository(database)
        self.search = GlobalSearch(
            (
                TaskSearchSource(self.task_repository),
                NoteSearchSource(self.note_repository),
            )
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_search_finds_matching_tasks_and_note_content(self) -> None:
        self.task_repository.create("Review architecture")
        self.task_repository.create("Buy groceries")
        self.note_repository.create(
            Note.create(
                title="Meeting notes",
                content_markdown="Document the architecture decisions.",
            )
        )
        self.note_repository.create(
            Note.create(
                title="Shopping list",
                content_markdown="Milk and coffee",
            )
        )

        results = self.search.execute("ARCHITECTURE")

        self.assertEqual(
            [(result.kind, result.title) for result in results],
            [
                ("task", "Review architecture"),
                ("note", "Meeting notes"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
