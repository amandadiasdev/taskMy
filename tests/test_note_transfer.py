import tempfile
import unittest
from pathlib import Path

from backend.application.note_use_cases import (
    CreateNote,
    ExportNoteFile,
    ImportNoteFile,
)
from backend.application.ports import UnsupportedNoteDocumentVersion
from backend.infrastructure.markdown_note_file_gateway import (
    MarkdownNoteFileGateway,
)
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class NoteTransferIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary_directory.name)
        database = SQLiteDatabase(self.directory / "taskmy.sqlite3")
        self.note_repository = SQLiteNoteRepository(database)
        self.task_repository = SQLiteTaskRepository(database)
        self.file_gateway = MarkdownNoteFileGateway()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_exports_a_persisted_note_to_a_real_markdown_file(self) -> None:
        note = CreateNote(
            self.note_repository,
            self.task_repository,
            self.task_repository,
        ).execute(
            "Architecture: layers",
            "# Decision\n\nKeep the layers independent.",
        )
        destination = self.directory / "architecture.md"

        exported_path = ExportNoteFile(
            self.note_repository,
            self.file_gateway,
        ).execute(note.id, str(destination))

        self.assertEqual(exported_path, str(destination))
        self.assertEqual(
            destination.read_text(encoding="utf-8"),
            "---\n"
            "taskmy: note\n"
            "version: 1\n"
            'title: "Architecture: layers"\n'
            "---\n\n"
            "# Decision\n\nKeep the layers independent.",
        )

    def test_imports_a_real_markdown_file_as_a_persisted_note(self) -> None:
        source = self.directory / "study.md"
        source.write_text(
            "---\n"
            "taskmy: note\n"
            "version: 1\n"
            'title: "Study notes"\n'
            "---\n\n"
            "## Result\n\n**Approved**",
            encoding="utf-8",
        )

        imported = ImportNoteFile(
            self.note_repository,
            self.file_gateway,
        ).execute(str(source))
        persisted = self.note_repository.get(imported.id)

        self.assertEqual(imported.title, "Study notes")
        self.assertEqual(imported.content_markdown, "## Result\n\n**Approved**")
        self.assertIsNone(imported.category_id)
        self.assertIsNone(imported.task_id)
        self.assertFalse(imported.pinned)
        self.assertFalse(imported.archived)
        self.assertIsNotNone(persisted)
        assert persisted is not None
        self.assertEqual(persisted.title, "Study notes")
        self.assertEqual(persisted.content_markdown, "## Result\n\n**Approved**")

    def test_imports_plain_markdown_using_the_file_name_as_title(self) -> None:
        source = self.directory / "Study checklist.md"
        source.write_text(
            "# Topics\n\n- Architecture\n- Tests",
            encoding="utf-8",
        )

        imported = ImportNoteFile(
            self.note_repository,
            self.file_gateway,
        ).execute(str(source))

        self.assertEqual(imported.title, "Study checklist")
        self.assertEqual(
            imported.content_markdown,
            "# Topics\n\n- Architecture\n- Tests",
        )

    def test_rejects_an_unknown_taskmy_note_version_without_persisting(self) -> None:
        source = self.directory / "future.md"
        source.write_text(
            "---\n"
            "taskmy: note\n"
            "version: 2\n"
            'title: "Future note"\n'
            "---\n\n"
            "Unsupported content",
            encoding="utf-8",
        )

        with self.assertRaises(UnsupportedNoteDocumentVersion):
            ImportNoteFile(
                self.note_repository,
                self.file_gateway,
            ).execute(str(source))

        self.assertEqual(self.note_repository.list_notes(), [])


if __name__ == "__main__":
    unittest.main()
