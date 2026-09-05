import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from backend.application.trash_use_cases import (
    ListTrash,
    MoveNoteToTrash,
    MoveTaskToTrash,
    RestoreNoteFromTrash,
    RestoreTaskFromTrash,
)
from backend.domain.note import Note
from backend.domain.task import TaskTrashBlockedByActiveWorkSession
from backend.domain.work_session import WorkSession
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class TrashIntegrationTests(unittest.TestCase):
    def test_items_are_restored_without_losing_persisted_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            database = SQLiteDatabase(database_path)
            task_repository = SQLiteTaskRepository(database)
            note_repository = SQLiteNoteRepository(database)

            task = task_repository.create("Preserve research history")
            started_at = datetime(2026, 9, 4, 9, 0, tzinfo=timezone.utc)
            session = task_repository.start_work_session(
                WorkSession.start(
                    task_id=task.id,
                    started_at=started_at,
                    reference_time=started_at,
                ),
                task.start(),
            )
            task_repository.stop_work_session(
                session.stop(
                    started_at + timedelta(minutes=25),
                    reference_time=started_at + timedelta(minutes=25),
                )
            )
            note = note_repository.create(
                Note.create(
                    title="Preserve Markdown note",
                    content_markdown="# Research\n\nImportant evidence.",
                    task_id=task.id,
                )
            )

            MoveTaskToTrash(task_repository).execute(task.id)
            MoveNoteToTrash(note_repository).execute(note.id)

            reopened_task_repository = SQLiteTaskRepository(
                SQLiteDatabase(database_path)
            )
            reopened_note_repository = SQLiteNoteRepository(
                SQLiteDatabase(database_path)
            )
            trash = ListTrash(
                reopened_task_repository,
                reopened_note_repository,
            ).execute()

            self.assertEqual(
                {(item.kind, item.title) for item in trash},
                {
                    ("task", "Preserve research history"),
                    ("note", "Preserve Markdown note"),
                },
            )
            self.assertEqual(
                reopened_task_repository.list_for_week(date(2026, 9, 1)),
                [],
            )
            self.assertEqual(
                reopened_task_repository.search_tasks("research"),
                [],
            )
            self.assertEqual(
                reopened_task_repository.list_dashboard_tasks(),
                [],
            )
            self.assertEqual(reopened_note_repository.list_notes(), [])
            self.assertEqual(
                reopened_note_repository.search_notes("evidence"),
                [],
            )

            RestoreTaskFromTrash(reopened_task_repository).execute(task.id)
            RestoreNoteFromTrash(reopened_note_repository).execute(note.id)

            restored_task = reopened_task_repository.get(task.id)
            restored_note = reopened_note_repository.get(note.id)
            self.assertIsNotNone(restored_task)
            self.assertIsNotNone(restored_note)
            self.assertEqual(restored_task.actual_time_seconds, 25 * 60)
            self.assertEqual(restored_note.task_id, task.id)
            self.assertEqual(
                restored_note.content_markdown,
                "# Research\n\nImportant evidence.",
            )
            self.assertEqual(
                ListTrash(
                    reopened_task_repository,
                    reopened_note_repository,
                ).execute(),
                [],
            )

    def test_task_with_active_session_cannot_be_moved_to_trash(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            task_repository = SQLiteTaskRepository(database)
            note_repository = SQLiteNoteRepository(database)
            task = task_repository.create("Keep active work visible")
            started_at = datetime(2026, 9, 4, 10, 0, tzinfo=timezone.utc)
            task_repository.start_work_session(
                WorkSession.start(
                    task_id=task.id,
                    started_at=started_at,
                    reference_time=started_at,
                ),
                task.start(),
            )

            with self.assertRaises(TaskTrashBlockedByActiveWorkSession):
                MoveTaskToTrash(task_repository).execute(task.id)

            self.assertIsNotNone(task_repository.get(task.id))
            self.assertEqual(
                ListTrash(task_repository, note_repository).execute(),
                [],
            )

    def test_linked_note_remains_active_when_its_task_is_trashed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            task_repository = SQLiteTaskRepository(database)
            note_repository = SQLiteNoteRepository(database)
            task = task_repository.create("Task with a linked note")
            note = note_repository.create(
                Note.create(
                    title="Independent linked note",
                    content_markdown="Still available",
                    task_id=task.id,
                )
            )

            MoveTaskToTrash(task_repository).execute(task.id)

            active_notes = note_repository.list_notes()
            self.assertEqual([item.id for item in active_notes], [note.id])
            self.assertEqual(active_notes[0].task_id, task.id)


if __name__ == "__main__":
    unittest.main()
