import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.domain.note import Note
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository


class NotePersistenceTests(unittest.TestCase):
    def test_markdown_note_survives_a_new_repository_instance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            first_repository = SQLiteNoteRepository(
                SQLiteDatabase(database_path)
            )
            note = Note.create(
                title="Architecture notes",
                content_markdown="# Layers\n\n- Domain\n- Application",
            )

            persisted_note = first_repository.create(note)
            second_repository = SQLiteNoteRepository(
                SQLiteDatabase(database_path)
            )
            restored_note = second_repository.get(persisted_note.id)

            self.assertIsNotNone(restored_note)
            self.assertEqual(restored_note.title, "Architecture notes")
            self.assertEqual(
                restored_note.content_markdown,
                "# Layers\n\n- Domain\n- Application",
            )
            self.assertIsNone(restored_note.category_id)
            self.assertIsNone(restored_note.task_id)

    def test_note_organization_survives_a_new_repository_instance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            first_repository = SQLiteNoteRepository(
                SQLiteDatabase(database_path)
            )
            pinned_note = first_repository.create(
                Note.create("Pinned", "Important content")
            )
            archived_note = first_repository.create(
                Note.create("Archived", "Reference content")
            )

            first_repository.update(pinned_note.toggle_pinned())
            first_repository.update(archived_note.archive())

            second_repository = SQLiteNoteRepository(
                SQLiteDatabase(database_path)
            )
            active_notes = second_repository.list_notes()
            archived_notes = second_repository.list_notes(archived=True)

            self.assertEqual([note.title for note in active_notes], ["Pinned"])
            self.assertTrue(active_notes[0].pinned)
            self.assertFalse(active_notes[0].archived)
            self.assertEqual(
                [note.title for note in archived_notes],
                ["Archived"],
            )
            self.assertTrue(archived_notes[0].archived)

    def test_pinned_notes_are_listed_before_newer_regular_notes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteNoteRepository(
                SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            )
            older_time = datetime(2026, 9, 1, tzinfo=timezone.utc)
            newer_time = older_time + timedelta(days=1)
            repository.create(
                Note(
                    id=0,
                    title="Pinned",
                    content_markdown="Important",
                    pinned=True,
                    created_at=older_time,
                    updated_at=older_time,
                )
            )
            repository.create(
                Note(
                    id=0,
                    title="Newer regular note",
                    content_markdown="Recent",
                    created_at=newer_time,
                    updated_at=newer_time,
                )
            )

            notes = repository.list_notes()

            self.assertEqual(
                [note.title for note in notes],
                ["Pinned", "Newer regular note"],
            )


if __name__ == "__main__":
    unittest.main()
