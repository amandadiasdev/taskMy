import json
import tempfile
import unittest
from pathlib import Path

from taskmy.application.note_use_cases import CreateNote, ListNotes, UpdateNote
from taskmy.infrastructure.sqlite_database import SQLiteDatabase
from taskmy.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from taskmy.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from taskmy.presentation.note_bridge import NoteBridge


class NoteBridgeIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = SQLiteDatabase(
            Path(self.temporary_directory.name) / "taskmy.sqlite3"
        )
        self.note_repository = SQLiteNoteRepository(database)
        self.task_repository = SQLiteTaskRepository(database)
        self.bridge = NoteBridge(
            create_note=CreateNote(
                self.note_repository,
                self.task_repository,
                self.task_repository,
            ),
            list_notes=ListNotes(self.note_repository),
            update_note=UpdateNote(
                self.note_repository,
                self.task_repository,
                self.task_repository,
            ),
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_bridge_creates_and_lists_an_independent_markdown_note(self) -> None:
        created = json.loads(
            self.bridge.create_note(
                "Architecture notes",
                "# Layers\n\n- Domain\n- Application",
                "",
                "",
            )
        )

        listed = json.loads(self.bridge.list_notes())

        self.assertTrue(created["ok"])
        self.assertEqual(created["note"]["title"], "Architecture notes")
        self.assertEqual(
            created["note"]["contentMarkdown"],
            "# Layers\n\n- Domain\n- Application",
        )
        self.assertIsNone(created["note"]["categoryId"])
        self.assertIsNone(created["note"]["taskId"])
        self.assertTrue(listed["ok"])
        self.assertEqual(listed["notes"], [created["note"]])

    def test_bridge_updates_a_note_and_persists_markdown(self) -> None:
        created = json.loads(
            self.bridge.create_note(
                "Draft",
                "Initial text",
                "",
                "",
            )
        )

        updated = json.loads(
            self.bridge.update_note(
                str(created["note"]["id"]),
                "Study notes",
                "## Result\n\n**Approved**",
                "",
                "",
            )
        )
        persisted = self.note_repository.get(created["note"]["id"])

        self.assertTrue(updated["ok"])
        self.assertEqual(updated["note"]["title"], "Study notes")
        self.assertEqual(
            updated["note"]["contentMarkdown"],
            "## Result\n\n**Approved**",
        )
        self.assertIsNotNone(persisted)
        assert persisted is not None
        self.assertEqual(persisted.title, "Study notes")
        self.assertEqual(
            persisted.content_markdown,
            "## Result\n\n**Approved**",
        )


if __name__ == "__main__":
    unittest.main()
