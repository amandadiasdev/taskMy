import unittest
from datetime import date

from taskmy.domain.task import (
    Subtask,
    SubtaskNotFound,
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

    def test_planning_does_not_change_task_status(self) -> None:
        task = Task(id=1, title="Prepare report", status=TaskStatus.IN_PROGRESS)

        planned_task = task.plan_for(date(2026, 9, 8))

        self.assertEqual(planned_task.planned_date, date(2026, 9, 8))
        self.assertEqual(planned_task.status, TaskStatus.IN_PROGRESS)

    def test_subtask_completion_can_be_toggled(self) -> None:
        task = Task(
            id=1,
            title="Prepare report",
            subtasks=(Subtask(id=1, title="Review sources"),),
        )

        updated_task = task.toggle_subtask(1)

        self.assertEqual(updated_task.completed_subtask_count, 1)
        self.assertEqual(updated_task.open_subtask_count, 0)

    def test_toggling_an_unknown_subtask_fails(self) -> None:
        task = Task(id=1, title="Prepare report")

        with self.assertRaises(SubtaskNotFound):
            task.toggle_subtask(99)

    def test_planning_missed_and_overdue_are_independent(self) -> None:
        task = Task(
            id=1,
            title="Prepare report",
            planned_date=date(2026, 9, 1),
            due_date=date(2026, 9, 10),
        )

        self.assertTrue(task.is_planning_missed(date(2026, 9, 3)))
        self.assertFalse(task.is_overdue(date(2026, 9, 3)))

    def test_completed_task_is_not_overdue(self) -> None:
        task = Task(
            id=1,
            title="Prepare report",
            due_date=date(2026, 9, 1),
        ).complete()

        self.assertFalse(task.is_overdue(date(2026, 9, 3)))


if __name__ == "__main__":
    unittest.main()
