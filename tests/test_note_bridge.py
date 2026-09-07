import json
import tempfile
import unittest
from pathlib import Path

from backend.application.note_use_cases import (
    ArchiveNote,
    CreateNote,
    ExportNoteFile,
    ImportNoteFile,
    ListNotes,
    RestoreNote,
    SearchNotes,
    ToggleNotePinned,
    UpdateNote,
)
from backend.infrastructure.markdown_note_file_gateway import (
    MarkdownNoteFileGateway,
)
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.application.trash_use_cases import MoveTaskToTrash
from backend.presentation.note_bridge import NoteBridge


class NoteBridgeIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = SQLiteDatabase(
            Path(self.temporary_directory.name) / "taskmy.sqlite3"
        )
        self.note_repository = SQLiteNoteRepository(database)
        self.task_repository = SQLiteTaskRepository(database)
        note_file_gateway = MarkdownNoteFileGateway()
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
            search_notes=SearchNotes(self.note_repository),
            import_note_file=ImportNoteFile(
                self.note_repository,
                note_file_gateway,
            ),
            export_note_file=ExportNoteFile(
                self.note_repository,
                note_file_gateway,
            ),
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_edit_preserves_existing_inactive_references(self) -> None:
        category = self.task_repository.create_category("University", "#6C63FF")
        task = self.task_repository.create("Research")
        created = json.loads(self.bridge.create_note(
            "Research notes", "Original", str(category.id), str(task.id),
        ))["note"]
        self.task_repository.archive_category(category.id)
        MoveTaskToTrash(self.task_repository).execute(task.id)

        updated = json.loads(self.bridge.update_note(
            str(created["id"]), "Research notes", "Revised text",
            str(category.id), str(task.id),
        ))

        self.assertTrue(updated["ok"], updated)
        persisted = self.note_repository.get(created["id"])
        self.assertEqual(persisted.content_markdown, "Revised text")
        self.assertEqual(persisted.category_id, category.id)
        self.assertEqual(persisted.task_id, task.id)

        # Inactive references remain unavailable for new associations.
        for category_id, task_id, code in [
            (str(category.id), "", "archived_category"),
            ("", str(task.id), "task_not_found"),
        ]:
            with self.subTest(code=code):
                rejected = json.loads(self.bridge.create_note(
                    "New note", "Text", category_id, task_id,
                ))
                self.assertFalse(rejected["ok"])
                self.assertEqual(rejected["error"]["code"], code)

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

    def test_bridge_searches_note_titles_and_markdown_content(self) -> None:
        architecture_note = json.loads(
            self.bridge.create_note(
                "Architecture decisions",
                "# Layers",
                "",
                "",
            )
        )["note"]
        application_note = json.loads(
            self.bridge.create_note(
                "Meeting",
                "Review the Application layer",
                "",
                "",
            )
        )["note"]
        self.bridge.create_note("Shopping", "Buy coffee", "", "")

        title_results = json.loads(
            self.bridge.search_notes("architecture", "")
        )
        content_results = json.loads(
            self.bridge.search_notes("application", "")
        )

        self.assertTrue(title_results["ok"])
        self.assertEqual(title_results["notes"], [architecture_note])
        self.assertTrue(content_results["ok"])
        self.assertEqual(content_results["notes"], [application_note])

    def test_bridge_search_treats_sql_wildcards_as_regular_text(self) -> None:
        progress_note = json.loads(
            self.bridge.create_note(
                "Progress",
                "The work is 100% complete",
                "",
                "",
            )
        )["note"]
        self.bridge.create_note("Ordinary", "No percentage here", "", "")

        results = json.loads(self.bridge.search_notes("%", ""))

        self.assertTrue(results["ok"])
        self.assertEqual(results["notes"], [progress_note])


if __name__ == "__main__":
    unittest.main()
