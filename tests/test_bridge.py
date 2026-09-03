import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from taskmy.application.task_use_cases import (
    AddSubtask,
    CreateTask,
    ListWeekTasks,
    PlanTask,
    SetDueDate,
    StartWorkSession,
    StopWorkSession,
    ToggleSubtask,
    ToggleTaskCompletion,
)
from taskmy.infrastructure.sqlite_database import SQLiteDatabase
from taskmy.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from taskmy.presentation.bridge import TaskBridge


def build_bridge(repository: SQLiteTaskRepository) -> TaskBridge:
    return TaskBridge(
        create_task=CreateTask(repository),
        list_week_tasks=ListWeekTasks(repository),
        plan_task=PlanTask(repository),
        set_due_date=SetDueDate(repository),
        start_work_session=StartWorkSession(repository),
        stop_work_session=StopWorkSession(repository),
        add_subtask=AddSubtask(repository),
        toggle_subtask=ToggleSubtask(repository),
        toggle_task_completion=ToggleTaskCompletion(repository),
    )


class TaskBridgeIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "taskmy.sqlite3"
        self.repository = SQLiteTaskRepository(SQLiteDatabase(self.database_path))
        self.bridge = build_bridge(self.repository)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_bridge_returns_completed_task_as_json(self) -> None:
        task = self.repository.create("Finish task")

        response = json.loads(self.bridge.toggle_task_completion(task.id))

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["status"], "completed")

    def test_bridge_explains_completion_blocked_by_open_subtask(self) -> None:
        task = self.repository.create("Finish task")
        self.repository.add_subtask(task.id, "Open step")

        response = json.loads(self.bridge.toggle_task_completion(task.id))

        self.assertFalse(response["ok"])
        self.assertEqual(
            response["error"]["code"],
            "task_completion_blocked",
        )
        self.assertIn("subtarefas", response["error"]["message"])

    def test_bridge_plans_task_without_starting_it(self) -> None:
        task = self.repository.create("Plan task")

        response = json.loads(
            self.bridge.plan_task(task.id, "2026-09-08")
        )

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["plannedDate"], "2026-09-08")
        self.assertEqual(response["task"]["status"], "not_started")
        self.assertIsNone(response["task"]["activeWorkSessionId"])

    def test_bridge_lists_a_task_planned_in_the_requested_week(self) -> None:
        task = self.repository.create("Tuesday task")
        self.repository.plan_task(task.id, date(2026, 9, 8))

        response = json.loads(
            self.bridge.list_week_tasks("2026-09-07")
        )

        self.assertTrue(response["ok"])
        self.assertEqual(response["tasks"][0]["plannedDate"], "2026-09-08")

    def test_bridge_adds_and_toggles_subtask(self) -> None:
        task = self.repository.create("Plan task")

        added = json.loads(self.bridge.add_subtask(task.id, "Review sources"))
        subtask_id = added["task"]["subtasks"][0]["id"]
        toggled = json.loads(
            self.bridge.toggle_subtask(task.id, subtask_id)
        )

        self.assertTrue(added["ok"])
        self.assertEqual(added["task"]["openSubtasks"], 1)
        self.assertTrue(toggled["ok"])
        self.assertEqual(toggled["task"]["completedSubtasks"], 1)
        self.assertTrue(toggled["task"]["subtasks"][0]["completed"])

    def test_bridge_sets_due_date_without_changing_planning_or_status(self) -> None:
        task = self.repository.create("Deadline task")
        self.repository.plan_task(task.id, date(2026, 9, 8))

        response = json.loads(
            self.bridge.set_due_date(task.id, "2026-09-30")
        )

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["dueDate"], "2026-09-30")
        self.assertEqual(response["task"]["plannedDate"], "2026-09-08")
        self.assertEqual(response["task"]["status"], "not_started")

    def test_bridge_starts_work_session_and_marks_task_in_progress(self) -> None:
        task = self.repository.create("Work on task")

        response = json.loads(self.bridge.start_work_session(task.id))

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["status"], "in_progress")
        self.assertIsNotNone(response["task"]["activeWorkSessionId"])

    def test_bridge_stops_work_session_and_persists_it(self) -> None:
        task = self.repository.create("Persist work session")
        started = json.loads(self.bridge.start_work_session(task.id))

        response = json.loads(self.bridge.stop_work_session(task.id))
        restored_repository = SQLiteTaskRepository(
            SQLiteDatabase(self.database_path)
        )
        restored_task = restored_repository.get(task.id)

        self.assertTrue(started["ok"])
        self.assertTrue(response["ok"])
        self.assertIsNone(response["task"]["activeWorkSessionId"])
        self.assertIsNotNone(restored_task)
        self.assertEqual(restored_task.status.value, "in_progress")
        self.assertEqual(len(restored_task.work_sessions), 1)
        self.assertIsNotNone(restored_task.work_sessions[0].ended_at)

    def test_bridge_allows_only_one_active_work_session(self) -> None:
        first_task = self.repository.create("First task")
        second_task = self.repository.create("Second task")
        started = json.loads(
            self.bridge.start_work_session(first_task.id)
        )

        response = json.loads(
            self.bridge.start_work_session(second_task.id)
        )

        self.assertTrue(started["ok"])
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "active_work_session")

    def test_bridge_blocks_completion_while_session_is_active(self) -> None:
        task = self.repository.create("Finish after work")
        started = json.loads(self.bridge.start_work_session(task.id))

        response = json.loads(self.bridge.toggle_task_completion(task.id))

        self.assertTrue(started["ok"])
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "active_work_session")
        self.assertIn("Pare a sessão", response["error"]["message"])


if __name__ == "__main__":
    unittest.main()
