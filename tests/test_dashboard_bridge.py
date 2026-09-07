import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.application.dashboard_use_cases import GetDashboard
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.dashboard_bridge import DashboardBridge


class DashboardBridgeIntegrationTests(unittest.TestCase):
    def test_dashboard_counts_in_progress_tasks_without_an_active_timer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteTaskRepository(
                SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            )
            bridge = DashboardBridge(GetDashboard(repository))

            response = json.loads(bridge.get_dashboard("2026-09-04"))
            self.assertEqual(response["dashboard"]["inProgressTasks"], 0)

            repository.create("Not started")
            completed_task = repository.create("Completed task")
            repository.save(completed_task.complete())
            first_task = repository.create("First task in progress")
            second_task = repository.create("Second task in progress")
            repository.save(first_task.start())
            repository.save(second_task.start())
            archived_task = repository.create("Archived task in progress")
            repository.save(archived_task.start())
            repository.archive_task(archived_task.id, True)

            response = json.loads(bridge.get_dashboard("2026-09-04"))

            self.assertTrue(response["ok"])
            self.assertEqual(response["dashboard"]["inProgressTasks"], 2)
            self.assertIsNone(response["dashboard"]["activeTask"])

    def test_bridge_returns_the_dashboard_as_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteTaskRepository(
                SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            )
            pending_task = repository.create("Pending task")
            completed_task = repository.create("Completed task")
            repository.save(completed_task.complete())
            repository.plan_task(pending_task.id, date(2026, 9, 3))
            bridge = DashboardBridge(GetDashboard(repository))

            response = json.loads(bridge.get_dashboard("2026-09-04"))

            self.assertTrue(response["ok"])
            self.assertEqual(response["dashboard"]["pendingTasks"], 1)
            self.assertEqual(response["dashboard"]["completedTasks"], 1)
            self.assertEqual(
                response["dashboard"]["planningMissedTasks"],
                [{"id": pending_task.id, "title": "Pending task"}],
            )
            self.assertEqual(response["dashboard"]["overdueTasks"], [])
            self.assertEqual(
                response["dashboard"]["totalActualTimeSeconds"],
                0,
            )
            self.assertIsNone(response["dashboard"]["activeTask"])


if __name__ == "__main__":
    unittest.main()
