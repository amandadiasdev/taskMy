import json
import unittest
from datetime import date

from taskmy.application.task_use_cases import (
    AddSubtask,
    CreateTask,
    ListWeekTasks,
    PlanTask,
    SetDueDate,
    ToggleSubtask,
    ToggleTaskCompletion,
)
from taskmy.domain.task import Subtask, Task
from taskmy.presentation.bridge import TaskBridge


class InMemoryTaskRepository:
    def __init__(self, tasks: list[Task] | None = None) -> None:
        self.tasks = {task.id: task for task in tasks or []}
        self.next_id = max(self.tasks, default=0) + 1

    def create(self, title: str) -> Task:
        task = Task(
            id=self.next_id,
            title=title,
        )
        self.tasks[task.id] = task
        self.next_id += 1
        return task

    def get(self, task_id: int) -> Task | None:
        return self.tasks.get(task_id)

    def list_for_week(self, week_start: date) -> list[Task]:
        week_end = date.fromordinal(week_start.toordinal() + 6)
        return [
            task
            for task in self.tasks.values()
            if task.planned_date is None
            or week_start <= task.planned_date <= week_end
        ]

    def save(self, task: Task) -> None:
        self.tasks[task.id] = task

    def plan_task(self, task_id: int, planned_date: date | None) -> Task | None:
        task = self.tasks.get(task_id)
        if task is None:
            return None
        planned_task = task.plan_for(planned_date)
        self.tasks[task_id] = planned_task
        return planned_task

    def add_subtask(self, task_id: int, title: str) -> Task | None:
        task = self.tasks.get(task_id)
        if task is None:
            return None
        subtask_id = max(
            (subtask.id for subtask in task.subtasks),
            default=0,
        ) + 1
        updated_task = task.add_subtask(
            Subtask(id=subtask_id, title=title.strip())
        )
        self.tasks[task_id] = updated_task
        return updated_task

    def toggle_subtask(self, task_id: int, subtask_id: int) -> Task | None:
        task = self.tasks.get(task_id)
        if task is None:
            return None
        updated_task = task.toggle_subtask(subtask_id)
        self.tasks[task_id] = updated_task
        return updated_task

    def set_due_date(self, task_id: int, due_date: date | None) -> Task | None:
        task = self.tasks.get(task_id)
        if task is None:
            return None
        updated_task = task.with_due_date(due_date)
        self.tasks[task_id] = updated_task
        return updated_task


def build_bridge(repository: InMemoryTaskRepository) -> TaskBridge:
    return TaskBridge(
        create_task=CreateTask(repository),
        list_week_tasks=ListWeekTasks(repository),
        plan_task=PlanTask(repository),
        set_due_date=SetDueDate(repository),
        add_subtask=AddSubtask(repository),
        toggle_subtask=ToggleSubtask(repository),
        toggle_task_completion=ToggleTaskCompletion(repository),
    )


class TaskBridgeTests(unittest.TestCase):
    def test_bridge_returns_completed_task_as_json(self) -> None:
        repository = InMemoryTaskRepository([Task(id=1, title="Finish task")])
        bridge = build_bridge(repository)

        response = json.loads(bridge.toggle_task_completion(1))

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["status"], "completed")

    def test_bridge_explains_completion_blocked_by_open_subtask(self) -> None:
        repository = InMemoryTaskRepository(
            [
                Task(
                    id=1,
                    title="Finish task",
                    subtasks=(Subtask(id=1, title="Open step"),),
                )
            ]
        )
        bridge = build_bridge(repository)

        response = json.loads(bridge.toggle_task_completion(1))

        self.assertFalse(response["ok"])
        self.assertEqual(
            response["error"]["code"],
            "task_completion_blocked",
        )
        self.assertIn("subtarefas", response["error"]["message"])

    def test_bridge_plans_task_without_starting_it(self) -> None:
        repository = InMemoryTaskRepository([Task(id=1, title="Plan task")])
        bridge = build_bridge(repository)

        response = json.loads(bridge.plan_task(1, "2026-09-08"))

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["plannedDate"], "2026-09-08")
        self.assertEqual(response["task"]["status"], "not_started")

    def test_bridge_lists_a_task_planned_in_the_requested_week(self) -> None:
        repository = InMemoryTaskRepository(
            [Task(id=1, title="Tuesday task", planned_date=date(2026, 9, 8))]
        )
        bridge = build_bridge(repository)

        response = json.loads(bridge.list_week_tasks("2026-09-07"))

        self.assertTrue(response["ok"])
        self.assertEqual(response["tasks"][0]["plannedDate"], "2026-09-08")

    def test_bridge_adds_and_toggles_subtask(self) -> None:
        repository = InMemoryTaskRepository([Task(id=1, title="Plan task")])
        bridge = build_bridge(repository)

        added = json.loads(bridge.add_subtask(1, "Review sources"))
        toggled = json.loads(bridge.toggle_subtask(1, 1))

        self.assertTrue(added["ok"])
        self.assertEqual(added["task"]["openSubtasks"], 1)
        self.assertTrue(toggled["ok"])
        self.assertEqual(toggled["task"]["completedSubtasks"], 1)
        self.assertTrue(toggled["task"]["subtasks"][0]["completed"])

    def test_bridge_sets_due_date_without_changing_planning_or_status(self) -> None:
        repository = InMemoryTaskRepository(
            [
                Task(
                    id=1,
                    title="Deadline task",
                    planned_date=date(2026, 9, 8),
                )
            ]
        )
        bridge = build_bridge(repository)

        response = json.loads(bridge.set_due_date(1, "2026-09-30"))

        self.assertTrue(response["ok"])
        self.assertEqual(response["task"]["dueDate"], "2026-09-30")
        self.assertEqual(response["task"]["plannedDate"], "2026-09-08")
        self.assertEqual(response["task"]["status"], "not_started")


if __name__ == "__main__":
    unittest.main()
