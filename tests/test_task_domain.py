import unittest

from taskmy.domain.task import (
    Subtask,
    Task,
    TaskCompletionBlocked,
    TaskStatus,
)


class TaskCompletionTests(unittest.TestCase):
    def test_task_with_open_subtask_cannot_be_completed(self) -> None:
        task = Task(
            id=1,
            title="Prepare report",
            subtasks=(Subtask(id=1, title="Review sources"),),
        )

        with self.assertRaises(TaskCompletionBlocked):
            task.complete()

    def test_task_can_be_completed_when_all_subtasks_are_done(self) -> None:
        task = Task(
            id=1,
            title="Prepare report",
            subtasks=(
                Subtask(id=1, title="Review sources", completed=True),
            ),
        )

        completed_task = task.complete()

        self.assertEqual(completed_task.status, TaskStatus.COMPLETED)
        self.assertIsNotNone(completed_task.completed_at)

    def test_completed_task_can_be_reopened(self) -> None:
        task = Task(id=1, title="Prepare report").complete()

        reopened_task = task.reopen()

        self.assertEqual(reopened_task.status, TaskStatus.NOT_STARTED)
        self.assertIsNone(reopened_task.completed_at)


if __name__ == "__main__":
    unittest.main()

