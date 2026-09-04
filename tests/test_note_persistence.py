import tempfile
import unittest
from pathlib import Path

from taskmy.domain.note import Note
from taskmy.infrastructure.sqlite_database import SQLiteDatabase
from taskmy.infrastructure.sqlite_note_repository import SQLiteNoteRepository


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


if __name__ == "__main__":
    unittest.main()
