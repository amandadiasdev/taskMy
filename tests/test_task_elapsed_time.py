import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from backend.application.dashboard_use_cases import GetDashboard
from backend.application.task_use_cases import TaskView, ToggleTaskCompletion
from backend.application.trash_use_cases import MoveTaskToTrash
from backend.application.workspace_use_cases import WorkspaceActions
from backend.domain.task import Task, TaskStatus
from backend.domain.work_session import WorkSession
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.dashboard_bridge import DashboardBridge


class TaskElapsedTimeTests(unittest.TestCase):
    def test_old_session_does_not_block_completion_archive_or_trash(self):
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteTaskRepository(SQLiteDatabase(Path(directory) / "taskmy.sqlite3"))
            task = repository.create("Task with an old timer")
            start = datetime.now(timezone.utc) - timedelta(minutes=10)
            repository.start_work_session(WorkSession.start(task.id, start), task.start())
            old_sessions = repository.get(task.id).work_sessions

            ToggleTaskCompletion(repository).execute(task.id)
            WorkspaceActions(repository).archive_task(task.id, True)
            WorkspaceActions(repository).archive_task(task.id, False)
            MoveTaskToTrash(repository).execute(task.id)

            restored = repository.get_trashed(task.id)
            self.assertEqual(restored.status, TaskStatus.COMPLETED)
            self.assertEqual(restored.work_sessions, old_sessions)

    def test_reopening_keeps_original_creation_and_resumes_elapsed_time(self):
        start = datetime(2026, 9, 1, 9, tzinfo=timezone.utc)
        task = Task(id=1, title="Read", created_at=start, completed_at=start + timedelta(days=1), status=TaskStatus.COMPLETED)
        with patch("backend.domain.task.datetime") as clock:
            clock.now.return_value = start + timedelta(days=3)
            reopened = task.reopen()
            self.assertEqual(reopened.elapsed_time_seconds, 259200)
            self.assertEqual(reopened.created_at, start)
            self.assertEqual(reopened.complete().elapsed_time_seconds, 259200)

    def test_missing_historical_dates_do_not_invent_elapsed_time(self):
        self.assertIsNone(Task(id=1, title="Missing creation").elapsed_time_seconds)
        task = Task(id=2, title="Missing completion", created_at=datetime.now(timezone.utc), status=TaskStatus.COMPLETED)
        self.assertIsNone(task.elapsed_time_seconds)

    def test_elapsed_time_runs_from_creation_and_freezes_on_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            database = SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            repository = SQLiteTaskRepository(database)
            created_at = datetime(2026, 9, 1, 9, tzinfo=timezone.utc)
            with patch("backend.domain.task.datetime") as clock:
                clock.now.return_value = created_at
                task = repository.create("Read the article")
                clock.now.return_value = created_at + timedelta(days=2, hours=3)
                current = TaskView.from_task(repository.get(task.id)).to_dict()
                self.assertEqual(current["elapsedTimeSeconds"], 183600)
                self.assertEqual(current["createdAt"], created_at.isoformat())
                self.assertIsNone(current["completedAt"])

                completed = ToggleTaskCompletion(repository).execute(task.id)
                clock.now.return_value = created_at + timedelta(days=7)
                reopened_repository = SQLiteTaskRepository(database)
                restored = reopened_repository.get(task.id)
                self.assertEqual(TaskView.from_task(restored).elapsed_time_seconds, 183600)
                self.assertEqual(restored.work_sessions, ())
                self.assertEqual(restored.completed_at.isoformat(), completed.to_dict()["completedAt"])
                response = json.loads(DashboardBridge(GetDashboard(reopened_repository)).get_dashboard("2026-09-08"))
                self.assertEqual(response["dashboard"]["totalElapsedTimeSeconds"], 183600)


if __name__ == "__main__":
    unittest.main()
