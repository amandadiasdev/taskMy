import json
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
from taskmy.presentation.search_bridge import SearchBridge


class SearchBridgeIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = SQLiteDatabase(
            Path(self.temporary_directory.name) / "taskmy.sqlite3"
        )
        self.task_repository = SQLiteTaskRepository(database)
        self.note_repository = SQLiteNoteRepository(database)
        self.bridge = SearchBridge(
            GlobalSearch(
                (
                    TaskSearchSource(self.task_repository),
                    NoteSearchSource(self.note_repository),
                )
            )
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_bridge_returns_real_task_and_note_results_as_json(self) -> None:
        task = self.task_repository.create("Prepare research summary")
        note = self.note_repository.create(
            Note.create(
                title="Reading notes",
                content_markdown="Research summary references",
            )
        )

        response = json.loads(self.bridge.search("research"))

        self.assertTrue(response["ok"])
        self.assertEqual(
            response["results"],
            [
                {"kind": "task", "id": task.id, "title": task.title},
                {"kind": "note", "id": note.id, "title": note.title},
            ],
        )


if __name__ == "__main__":
    unittest.main()
