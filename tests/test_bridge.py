import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.application.task_use_cases import (
    AddSubtask,
    AssignTaskCategory,
    ArchiveCategory,
    CreateTask,
    CreateCategory,
    ListCategories,
    ListWeekTasks,
    PlanTask,
    SetDueDate,
    StartWorkSession,
    StopWorkSession,
    ToggleSubtask,
    ToggleTaskCompletion,
    UpdateCategory,
    UpdateTaskDetails,
)
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.bridge import TaskBridge


def build_bridge(repository: SQLiteTaskRepository) -> TaskBridge:
    return TaskBridge(
        create_task=CreateTask(repository),
        create_category=CreateCategory(repository),
        list_categories=ListCategories(repository),
        assign_task_category=AssignTaskCategory(repository, repository),
        update_category=UpdateCategory(repository),
        archive_category=ArchiveCategory(repository),
        list_week_tasks=ListWeekTasks(repository),
        plan_task=PlanTask(repository),
        set_due_date=SetDueDate(repository),
        start_work_session=StartWorkSession(repository),
        stop_work_session=StopWorkSession(repository),
        add_subtask=AddSubtask(repository),
        toggle_subtask=ToggleSubtask(repository),
        toggle_task_completion=ToggleTaskCompletion(repository),
        update_task_details=UpdateTaskDetails(repository),
    )


class TaskBridgeIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "taskmy.sqlite3"
        self.repository = SQLiteTaskRepository(SQLiteDatabase(self.database_path))
        self.bridge = build_bridge(self.repository)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_normal_actions_cannot_modify_a_trashed_task(self) -> None:
        from backend.application.trash_use_cases import MoveTaskToTrash

        task = self.repository.create("Recoverable task")
        task = self.repository.add_subtask(task.id, "Preserve this step")
        MoveTaskToTrash(self.repository).execute(task.id)
        original = self.repository.get_trashed(task.id)
        responses = [
            self.bridge.plan_task(task.id, "2026-09-08"),
            self.bridge.set_due_date(task.id, "2026-09-09"),
            self.bridge.add_subtask(task.id, "Unexpected step"),
            self.bridge.toggle_subtask(task.id, task.subtasks[0].id),
        ]
        for payload in responses:
            response = json.loads(payload)
            self.assertFalse(response["ok"], response)
            self.assertEqual(response["error"]["code"], "task_not_found")
        self.assertEqual(self.repository.get_trashed(task.id), original)

    def test_bridge_returns_completed_task_as_json(self) -> None:
        task = self.repository.create("Finish task")

        response = json.loads(self.bridge.toggle_task_completion(task.id))

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["status"], "completed")

    def test_bridge_updates_task_details_and_returns_json(self) -> None:
        task = self.repository.create("Draft task")

        response = json.loads(
            self.bridge.update_task_details(
                task.id,
                "Final task",
                "Description with **Markdown**.",
                "medium",
                "45",
            )
        )
        restored = self.repository.get(task.id)

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["title"], "Final task")
        self.assertEqual(
            response["task"]["description"],
            "Description with **Markdown**.",
        )
        self.assertEqual(response["task"]["priority"], "medium")
        self.assertEqual(response["task"]["plannedTimeMinutes"], 45)
        self.assertIsNotNone(restored)
        self.assertEqual(restored.title, "Final task")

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

    def test_bridge_lists_monday_through_saturday_without_sunday(self) -> None:
        saturday_task = self.repository.create("Saturday task")
        sunday_task = self.repository.create("Sunday task")
        self.repository.plan_task(saturday_task.id, date(2026, 9, 12))
        self.repository.plan_task(sunday_task.id, date(2026, 9, 13))

        response = json.loads(
            self.bridge.list_week_tasks("2026-09-07")
        )
        listed_titles = [task["title"] for task in response["tasks"]]

        self.assertTrue(response["ok"])
        self.assertIn("Saturday task", listed_titles)
        self.assertNotIn("Sunday task", listed_titles)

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

    def test_bridge_creates_lists_and_assigns_a_category(self) -> None:
        task = self.repository.create("Review course material")

        created = json.loads(
            self.bridge.create_category("University", "#6C63FF")
        )
        category_id = created["category"]["id"]
        assigned = json.loads(
            self.bridge.assign_task_category(task.id, str(category_id))
        )
        listed = json.loads(self.bridge.list_categories())

        self.assertTrue(created["ok"])
        self.assertTrue(assigned["ok"])
        self.assertEqual(assigned["task"]["categoryId"], category_id)
        self.assertEqual(assigned["task"]["category"], "University")
        self.assertTrue(listed["ok"])
        self.assertEqual(listed["categories"][0]["name"], "University")

    def test_bridge_updates_a_category_name_and_color(self) -> None:
        task = self.repository.create("Keep current category")
        category = self.repository.create_category("University", "#6C63FF")
        self.repository.assign_category(task.id, category.id)

        response = json.loads(
            self.bridge.update_category(
                category.id,
                "Research",
                "#2EC4B6",
            )
        )
        restored_task = self.repository.get(task.id)

        self.assertTrue(response["ok"])
        self.assertEqual(response["category"]["name"], "Research")
        self.assertEqual(response["category"]["color"], "#2EC4B6")
        self.assertIsNotNone(restored_task)
        self.assertEqual(restored_task.category, "Research")
        self.assertEqual(restored_task.category_color, "#2EC4B6")

    def test_bridge_persists_category_emoji_when_renamed(self) -> None:
        created = json.loads(
            self.bridge.create_category("University", "#6C63FF", "🎓")
        )

        updated = json.loads(
            self.bridge.update_category(
                created["category"]["id"],
                "Research",
                "#2EC4B6",
                "🔬",
            )
        )
        reopened_repository = SQLiteTaskRepository(
            SQLiteDatabase(self.database_path)
        )
        restored = reopened_repository.get_category(
            created["category"]["id"]
        )

        self.assertTrue(created["ok"])
        self.assertEqual(created["category"]["emoji"], "🎓")
        self.assertTrue(updated["ok"])
        self.assertEqual(updated["category"]["name"], "Research")
        self.assertEqual(updated["category"]["emoji"], "🔬")
        self.assertIsNotNone(restored)
        self.assertEqual(restored.name, "Research")
        self.assertEqual(restored.emoji, "🔬")

    def test_bridge_rejects_a_duplicate_category_name(self) -> None:
        first = json.loads(
            self.bridge.create_category("University", "#6C63FF")
        )

        duplicate = json.loads(
            self.bridge.create_category("university", "#2EC4B6")
        )

        self.assertTrue(first["ok"])
        self.assertFalse(duplicate["ok"])
        self.assertEqual(
            duplicate["error"]["code"],
            "duplicate_category_name",
        )

    def test_bridge_archives_category_and_keeps_existing_task_association(self) -> None:
        task = self.repository.create("Keep historical category")
        category = self.repository.create_category("University", "#6C63FF")
        self.repository.assign_category(task.id, category.id)

        archived = json.loads(self.bridge.archive_category(category.id))
        active_categories = json.loads(self.bridge.list_categories())
        assignment = json.loads(
            self.bridge.assign_task_category(task.id, str(category.id))
        )
        restored_task = self.repository.get(task.id)

        self.assertTrue(archived["ok"])
        self.assertTrue(archived["category"]["archived"])
        self.assertEqual(active_categories["categories"], [])
        self.assertFalse(assignment["ok"])
        self.assertEqual(assignment["error"]["code"], "archived_category")
        self.assertIsNotNone(restored_task)
        self.assertEqual(restored_task.category, "University")

    def test_category_edit_does_not_change_historical_work_category(self) -> None:
        task = self.repository.create("Preserve work history")
        category = self.repository.create_category("University", "#6C63FF")
        self.repository.assign_category(task.id, category.id)

        self.assertTrue(
            json.loads(self.bridge.start_work_session(task.id))["ok"]
        )
        self.assertTrue(
            json.loads(self.bridge.stop_work_session(task.id))["ok"]
        )
        updated = json.loads(
            self.bridge.update_category(
                category.id,
                "Research",
                "#2EC4B6",
            )
        )
        restored_task = self.repository.get(task.id)

        self.assertTrue(updated["ok"])
        self.assertIsNotNone(restored_task)
        self.assertEqual(restored_task.category, "Research")
        self.assertEqual(
            restored_task.work_sessions[0].historical_category,
            "University",
        )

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
