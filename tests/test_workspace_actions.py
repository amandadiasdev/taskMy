import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.application.workspace_use_cases import WorkspaceActions


class WorkspaceActionsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database = SQLiteDatabase(Path(self.directory.name) / "test.sqlite3")
        self.repository = SQLiteTaskRepository(self.database)
        self.actions = WorkspaceActions(self.repository)

    def test_subtasks_can_be_edited_reordered_and_removed_after_reopening(self):
        task = self.repository.create("Prepare presentation")
        self.repository.add_subtask(task.id, "Draft")
        task = self.repository.add_subtask(task.id, "Review")
        first, second = task.subtasks
        self.actions.edit_subtask(task.id, first.id, "Write draft")
        self.actions.move_subtask(task.id, second.id, -1)
        reopened = SQLiteTaskRepository(self.database).get(task.id)
        self.assertEqual([s.title for s in reopened.subtasks], ["Review", "Write draft"])
        self.actions.remove_subtask(task.id, first.id)
        self.assertEqual([s.title for s in self.repository.get(task.id).subtasks], ["Review"])

    def test_task_order_and_archive_survive_reopening(self):
        first = self.repository.create("First")
        second = self.repository.create("Second")
        self.actions.move_task(second.id, "2026-09-07", 0)
        self.actions.move_task(first.id, "2026-09-07", 0)
        reopened = SQLiteTaskRepository(self.database)
        self.assertEqual([t.id for t in reopened.list_for_week(date(2026, 9, 7))], [first.id, second.id])
        self.actions.archive_task(first.id, True)
        self.assertEqual([t.id for t in reopened.list_for_week(date(2026, 9, 7))], [second.id])
        self.assertEqual(self.actions.list_tasks(True)[0]["id"], first.id)
        self.actions.archive_task(first.id, False)
        self.assertEqual(len(reopened.list_for_week(date(2026, 9, 7))), 2)

    def test_manual_time_rejects_overlap_and_preserves_historical_category(self):
        task = self.repository.create("Research")
        category = self.repository.create_category("University", "#AED9E0")
        self.repository.assign_category(task.id, category.id)
        self.actions.save_interval(task.id, 0, "2026-01-01T10:00:00Z", "2026-01-01T11:00:00Z")
        self.repository.assign_category(task.id, None)
        session = self.actions.list_sessions(task.id)[0]
        self.actions.save_interval(task.id, session["id"], "2026-01-01T10:00:00Z", "2026-01-01T10:30:00Z")
        self.assertEqual(self.actions.list_sessions(task.id)[0]["historicalCategory"], "University")
        self.assertEqual(self.repository.get(task.id).actual_time_seconds, 1800)
        other = self.repository.create("Other")
        with self.assertRaises(ValueError):
            self.actions.save_interval(other.id, 0, "2026-01-01T10:20:00Z", "2026-01-01T11:00:00Z")
        with self.assertRaises(ValueError):
            self.actions.save_interval(other.id, 0, "2999-01-01T10:00:00Z", "2999-01-01T11:00:00Z")
        self.assertEqual(self.repository.get(other.id).actual_time_seconds, 0)

    def test_pause_resume_keeps_session_identity_and_excludes_pause(self):
        from backend.domain.work_session import WorkSession
        task = self.repository.create("Write")
        start = datetime.now(timezone.utc) - timedelta(minutes=10)
        self.repository.start_work_session(WorkSession.start(task.id, start), task.start())
        self.actions.pause_session(task.id)
        before = self.actions.list_sessions(task.id)[0]
        self.assertTrue(before["paused"])
        self.assertIsNone(self.repository.get_active_work_session())
        self.actions.resume_session(task.id)
        after = self.actions.list_sessions(task.id)
        self.assertEqual(after[-1]["groupId"], before["groupId"])
        self.assertEqual(self.repository.get(task.id).actual_time_seconds, 600)
        self.actions.pause_session(task.id)
        self.actions.finish_paused_session(task.id)
        with self.assertRaises(ValueError):
            self.actions.resume_session(task.id)

    def test_deletion_requires_confirmation_and_preserves_linked_note(self):
        from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
        notes = SQLiteNoteRepository(self.database)
        task = self.repository.create("Delete")
        from backend.domain.note import Note
        note = notes.create(Note.create("Keep", "Content", None, task.id))
        self.repository.save(task.move_to_trash())
        with self.assertRaises(ValueError):
            self.actions.delete_item("task", task.id, False)
        self.actions.delete_item("task", task.id, True)
        self.assertIsNone(self.repository.get_trashed(task.id))
        self.assertEqual(notes.get(note.id).content_markdown, "Content")
        self.assertIsNone(notes.get(note.id).task_id)

    def test_tasks_with_time_cannot_be_permanently_deleted(self):
        task = self.repository.create("History")
        self.actions.save_interval(task.id, 0, "2026-01-01T10:00:00Z", "2026-01-01T11:00:00Z")
        self.repository.save(self.repository.get(task.id).move_to_trash())
        with self.assertRaises(ValueError):
            self.actions.delete_item("task", task.id, True)
        self.assertIsNotNone(self.repository.get_trashed(task.id))

    def test_archived_category_can_be_restored_and_status_changed_without_timer(self):
        category = self.repository.create_category("Study", "#AED9E0")
        self.repository.archive_category(category.id)
        self.actions.restore_category(category.id)
        self.assertFalse(self.repository.get_category(category.id).archived)
        task = self.repository.create("Read")
        self.actions.mark_in_progress(task.id)
        self.assertEqual(self.repository.get(task.id).status.value, "in_progress")
        self.assertIsNone(self.repository.get_active_work_session())

    def test_new_subtask_is_appended_after_reordering(self):
        task = self.repository.create("Order")
        self.repository.add_subtask(task.id, "First")
        task = self.repository.add_subtask(task.id, "Second")
        self.actions.move_subtask(task.id, task.subtasks[1].id, -1)
        task = self.repository.add_subtask(task.id, "Third")
        self.assertEqual([s.title for s in task.subtasks], ["Second", "First", "Third"])

    def test_active_and_manual_intervals_cannot_overlap(self):
        from backend.domain.work_session import WorkSession
        task = self.repository.create("Active")
        now = datetime.now(timezone.utc)
        self.repository.start_work_session(WorkSession.start(task.id, now - timedelta(minutes=5)), task.start())
        other = self.repository.create("Manual")
        with self.assertRaises(ValueError):
            self.actions.save_interval(other.id, 0, (now - timedelta(minutes=4)).isoformat(), (now - timedelta(minutes=1)).isoformat())

    def test_completed_checklist_requires_reopening(self):
        from backend.application.task_use_cases import AddSubtask, ToggleSubtask, ToggleTaskCompletion
        task = self.repository.create("Checklist")
        task = AddSubtask(self.repository).execute(task.id, "Step")
        child_id = task.subtasks[0].id
        ToggleSubtask(self.repository).execute(task.id, child_id)
        ToggleTaskCompletion(self.repository).execute(task.id)
        with self.assertRaises(ValueError):
            ToggleSubtask(self.repository).execute(task.id, child_id)
        with self.assertRaises(ValueError):
            AddSubtask(self.repository).execute(task.id, "Another")
        self.assertEqual(self.repository.get(task.id).open_subtask_count, 0)

    def test_archived_task_cannot_start_timer(self):
        from backend.application.task_use_cases import StartWorkSession
        task = self.repository.create("Archive")
        self.actions.archive_task(task.id, True)
        with self.assertRaises(ValueError):
            StartWorkSession(self.repository).execute(task.id)
        self.assertIsNone(self.repository.get_active_work_session())


if __name__ == "__main__":
    unittest.main()
