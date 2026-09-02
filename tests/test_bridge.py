import json
import unittest
from datetime import date

from taskmy.application.task_use_cases import (
    CreateTask,
    ListWeekTasks,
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
        week_end = date.fromordinal(week_start.toordinal() + 6).isoformat()
        return [
            task
            for task in self.tasks.values()
            if task.planned_date is None
            or week_start.isoformat() <= task.planned_date <= week_end
        ]

    def save(self, task: Task) -> None:
        self.tasks[task.id] = task


def build_bridge(repository: InMemoryTaskRepository) -> TaskBridge:
    return TaskBridge(
        create_task=CreateTask(repository),
        list_week_tasks=ListWeekTasks(repository),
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


if __name__ == "__main__":
    unittest.main()

