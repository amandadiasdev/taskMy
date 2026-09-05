import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from backend.application.trash_use_cases import (
    ListTrash,
    MoveNoteToTrash,
    MoveTaskToTrash,
    RestoreNoteFromTrash,
    RestoreTaskFromTrash,
)
from backend.domain.note import Note
from backend.domain.work_session import WorkSession
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.trash_bridge import TrashBridge


class TrashBridgeIntegrationTests(unittest.TestCase):
    def test_bridge_moves_lists_and_restores_real_items(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            task_repository = SQLiteTaskRepository(database)
            note_repository = SQLiteNoteRepository(database)
            task = task_repository.create("Task in trash")
            note = note_repository.create(Note.create("Note in trash", "# Note"))
            bridge = TrashBridge(
                list_trash=ListTrash(task_repository, note_repository),
                move_task_to_trash=MoveTaskToTrash(task_repository),
                move_note_to_trash=MoveNoteToTrash(note_repository),
                restore_task_from_trash=RestoreTaskFromTrash(task_repository),
                restore_note_from_trash=RestoreNoteFromTrash(note_repository),
            )

            moved_task = json.loads(bridge.move_task_to_trash(task.id))
            moved_note = json.loads(bridge.move_note_to_trash(note.id))
            listed = json.loads(bridge.list_trash())

            self.assertTrue(moved_task["ok"])
            self.assertEqual(moved_task["item"]["kind"], "task")
            self.assertTrue(moved_note["ok"])
            self.assertEqual(
                {(item["kind"], item["title"]) for item in listed["items"]},
                {("task", "Task in trash"), ("note", "Note in trash")},
            )

            restored = json.loads(bridge.restore_task_from_trash(task.id))
            remaining = json.loads(bridge.list_trash())

            self.assertTrue(restored["ok"])
            self.assertEqual(restored["item"]["id"], task.id)
            self.assertEqual(
                [(item["kind"], item["id"]) for item in remaining["items"]],
                [("note", note.id)],
            )

    def test_bridge_explains_active_session_removal_block(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            task_repository = SQLiteTaskRepository(database)
            note_repository = SQLiteNoteRepository(database)
            task = task_repository.create("Active task")
            started_at = datetime(2026, 9, 4, 11, 0, tzinfo=timezone.utc)
            task_repository.start_work_session(
                WorkSession.start(
                    task_id=task.id,
                    started_at=started_at,
                    reference_time=started_at,
                ),
                task.start(),
            )
            bridge = TrashBridge(
                list_trash=ListTrash(task_repository, note_repository),
                move_task_to_trash=MoveTaskToTrash(task_repository),
                move_note_to_trash=MoveNoteToTrash(note_repository),
                restore_task_from_trash=RestoreTaskFromTrash(task_repository),
                restore_note_from_trash=RestoreNoteFromTrash(note_repository),
            )

            response = json.loads(bridge.move_task_to_trash(task.id))

            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "active_work_session")
            self.assertIn("Encerre", response["error"]["message"])


if __name__ == "__main__":
    unittest.main()
