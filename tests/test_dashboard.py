import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from backend.application.dashboard_use_cases import GetDashboard
from backend.domain.work_session import WorkSession
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class DashboardIntegrationTests(unittest.TestCase):
    def test_dashboard_summarizes_persisted_tasks_and_work(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteTaskRepository(
                SQLiteDatabase(Path(directory) / "taskmy.sqlite3")
            )
            tracked_task = repository.create("Finish dashboard draft")
            started_at = datetime(2026, 9, 4, 9, 0, tzinfo=timezone.utc)
            tracked_session = repository.start_work_session(
                WorkSession.start(
                    task_id=tracked_task.id,
                    started_at=started_at,
                    reference_time=started_at,
                ),
                tracked_task.start(),
            )
            repository.stop_work_session(
                tracked_session.stop(
                    started_at + timedelta(minutes=30),
                    reference_time=started_at + timedelta(minutes=30),
                )
            )
            restored_tracked_task = repository.get(tracked_task.id)
            self.assertIsNotNone(restored_tracked_task)
            repository.save(restored_tracked_task.complete())

            missed_task = repository.create("Reschedule research reading")
            repository.plan_task(missed_task.id, date(2026, 9, 3))

            overdue_task = repository.create("Submit overdue form")
            repository.set_due_date(overdue_task.id, date(2026, 9, 3))

            active_task = repository.create("Write active notes")
            active_started_at = datetime(
                2026,
                9,
                4,
                11,
                0,
                tzinfo=timezone.utc,
            )
            repository.start_work_session(
                WorkSession.start(
                    task_id=active_task.id,
                    started_at=active_started_at,
                    reference_time=active_started_at,
                ),
                active_task.start(),
            )

            dashboard = GetDashboard(repository).execute(date(2026, 9, 4))

            self.assertEqual(dashboard.pending_tasks, 3)
            self.assertEqual(dashboard.completed_tasks, 1)
            self.assertEqual(dashboard.total_actual_time_seconds, 30 * 60)
            self.assertEqual(
                [task.title for task in dashboard.planning_missed_tasks],
                ["Reschedule research reading"],
            )
            self.assertEqual(
                [task.title for task in dashboard.overdue_tasks],
                ["Submit overdue form"],
            )
            self.assertIsNotNone(dashboard.active_task)
            self.assertEqual(dashboard.active_task.id, active_task.id)
            self.assertEqual(dashboard.active_task.title, "Write active notes")


if __name__ == "__main__":
    unittest.main()
