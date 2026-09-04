import json
import tempfile
import unittest
from pathlib import Path

from taskmy.application.note_use_cases import (
    ArchiveNote,
    CreateNote,
    ListNotes,
    RestoreNote,
    ToggleNotePinned,
    UpdateNote,
)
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
            toggle_note_pinned=ToggleNotePinned(self.note_repository),
            archive_note=ArchiveNote(self.note_repository),
            restore_note=RestoreNote(self.note_repository),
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

    def test_bridge_creates_a_note_linked_to_real_category_and_task(self) -> None:
        category = self.task_repository.create_category("University", "#6C63FF")
        task = self.task_repository.create("Review architecture")

        created = json.loads(
            self.bridge.create_note(
                "Review notes",
                "- Check domain rules",
                str(category.id),
                str(task.id),
            )
        )
        persisted = self.note_repository.get(created["note"]["id"])

        self.assertTrue(created["ok"])
        self.assertEqual(created["note"]["categoryId"], category.id)
        self.assertEqual(created["note"]["taskId"], task.id)
        self.assertIsNotNone(persisted)
        assert persisted is not None
        self.assertEqual(persisted.category_id, category.id)
        self.assertEqual(persisted.task_id, task.id)

    def test_bridge_toggles_a_persisted_note_pinned_state(self) -> None:
        created = json.loads(
            self.bridge.create_note("Important", "Review this", "", "")
        )

        pinned = json.loads(
            self.bridge.toggle_note_pinned(created["note"]["id"])
        )
        persisted = self.note_repository.get(created["note"]["id"])

        self.assertTrue(pinned["ok"])
        self.assertTrue(pinned["note"]["pinned"])
        self.assertFalse(pinned["note"]["archived"])
        self.assertIsNotNone(persisted)
        assert persisted is not None
        self.assertTrue(persisted.pinned)

    def test_bridge_archives_and_restores_a_persisted_note(self) -> None:
        created = json.loads(
            self.bridge.create_note("Reference", "Keep this", "", "")
        )
        note_id = created["note"]["id"]

        archived = json.loads(self.bridge.archive_note(note_id))
        active_notes = json.loads(self.bridge.list_notes())
        archived_notes = json.loads(self.bridge.list_archived_notes())
        restored = json.loads(self.bridge.restore_note(note_id))
        restored_active_notes = json.loads(self.bridge.list_notes())

        self.assertTrue(archived["ok"])
        self.assertTrue(archived["note"]["archived"])
        self.assertEqual(active_notes["notes"], [])
        self.assertEqual(archived_notes["notes"], [archived["note"]])
        self.assertTrue(restored["ok"])
        self.assertFalse(restored["note"]["archived"])
        self.assertEqual(restored_active_notes["notes"], [restored["note"]])


if __name__ == "__main__":
    unittest.main()
