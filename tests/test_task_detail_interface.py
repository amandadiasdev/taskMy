from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu --no-sandbox")

try:
    from PySide6.QtCore import QEventLoop, QTimer, QUrl
    from PySide6.QtTest import QTest
    from PySide6.QtWebChannel import QWebChannel
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QApplication
except ImportError:  # pragma: no cover - optional desktop dependency
    QApplication = None

from backend.application.task_use_cases import (
    AddSubtask,
    ArchiveCategory,
    AssignTaskCategory,
    CreateCategory,
    CreateTask,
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


@unittest.skipUnless(
    os.environ.get("TASKMY_RUN_UI_TESTS") == "1" and QApplication is not None,
    "Set TASKMY_RUN_UI_TESTS=1 to run the Qt WebEngine interface test.",
)
class TaskDetailInterfaceTests(unittest.TestCase):
    def test_restoration_refreshes_tasks_categories_and_theme(self) -> None:
        from backend.application.appearance_use_cases import GetAppearanceSettings, UpdateAppearanceTheme
        from backend.application.backup_use_cases import (
            CreateManualBackup, GetBackupSettings, RestoreBackup,
            UpdateBackupSettings, ValidateBackup,
        )
        from backend.infrastructure.sqlite_appearance_settings_repository import SQLiteAppearanceSettingsRepository
        from backend.infrastructure.sqlite_backup import SQLiteBackupSettingsRepository, TaskMyBackupStore
        from backend.presentation.appearance_bridge import AppearanceBridge
        from backend.presentation.backup_bridge import BackupBridge

        root = Path(self.temporary_directory.name)
        database = SQLiteDatabase(root / "taskmy.sqlite3")
        appearance = SQLiteAppearanceSettingsRepository(database)
        UpdateAppearanceTheme(appearance).execute("dark")
        category = self.repository.create_category("Backup category", "#AED9E0")
        settings = SQLiteBackupSettingsRepository(database, default_directory=root / "backups")
        store = TaskMyBackupStore(database)
        backup = CreateManualBackup(settings, store).execute()

        self.repository.save(self.task.update_details("Current task", "", None, None))
        self.repository.update_category(category.id, "Current category", "#AED9E0")
        UpdateAppearanceTheme(appearance).execute("light")
        self.backup_bridge = BackupBridge(
            GetBackupSettings(settings), UpdateBackupSettings(settings),
            CreateManualBackup(settings, store), ValidateBackup(store),
            RestoreBackup(settings, store),
        )
        self.appearance_bridge = AppearanceBridge(
            GetAppearanceSettings(appearance), UpdateAppearanceTheme(appearance),
        )
        self.channel.registerObject("taskMyBackupBridge", self.backup_bridge)
        self.channel.registerObject("taskMyAppearanceBridge", self.appearance_bridge)
        self._load(self.page.url())
        self._wait_for("document.querySelector('.nav-item') !== null")
        self._evaluate(
            "[...document.querySelectorAll('.nav-item')]"
            ".find(button => button.textContent.includes('Configurações')).click()"
        )
        self._wait_for("document.body.textContent.includes('Current category')")
        self._wait_for("document.querySelector('#restore-path') !== null")
        self._evaluate(
            "const field = document.querySelector('#restore-path');"
            "Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')"
            f".set.call(field, {json.dumps(backup.path)});"
            "field.dispatchEvent(new Event('input', { bubbles: true }));"
        )
        self._evaluate(
            "[...document.querySelectorAll('button')]"
            ".find(button => button.textContent === 'Validar backup').click()"
        )
        self._wait_for("document.querySelector('.restoration-preview') !== null")
        self._evaluate(
            "window.confirm = () => true;"
            "[...document.querySelectorAll('button')]"
            ".find(button => button.textContent === 'Restaurar backup').click()"
        )
        self._wait_for("document.body.textContent.includes('Backup restaurado.')")
        self.assertEqual(self.repository.get(self.task.id).title, "Describe this task")
        self.assertEqual(self._evaluate("document.documentElement.dataset.theme"), "dark")
        self.assertTrue(self._evaluate("document.body.textContent.includes('Backup category')"))
        self._evaluate(
            "[...document.querySelectorAll('.nav-item')]"
            ".find(button => button.textContent.includes('Semana')).click()"
        )
        self._wait_for("document.querySelector('.task-card') !== null")
        self.assertIn("Describe this task", self._evaluate("document.querySelector('.task-card').textContent"))

    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = (
            Path(self.temporary_directory.name) / "taskmy.sqlite3"
        )
        self.repository = SQLiteTaskRepository(SQLiteDatabase(database_path))
        self.task = self.repository.create("Describe this task")
        self.application = QApplication.instance() or QApplication([])
        self.page = QWebEngineView()
        self.page.resize(1280, 820)
        self.page.show()
        self.channel = QWebChannel(self.page.page())
        self.bridge = build_bridge(self.repository)
        self.channel.registerObject("taskMyBridge", self.bridge)
        self.page.page().setWebChannel(self.channel)

        index_path = (
            Path(__file__).resolve().parents[1]
            / "frontend"
            / "dist"
            / "index.html"
        )
        if not index_path.exists():
            self.fail("Build the frontend before running this test.")
        self._load(QUrl.fromLocalFile(str(index_path)))

    def tearDown(self) -> None:
        self.page.close()
        self.page.deleteLater()
        self.application.processEvents()
        self.temporary_directory.cleanup()

    def _load(self, url: QUrl) -> None:
        result: list[bool] = []
        loop = QEventLoop()
        self.page.loadFinished.connect(
            lambda succeeded: (result.append(succeeded), loop.quit())
        )
        self.page.load(url)
        QTimer.singleShot(10_000, loop.quit)
        loop.exec()
        self.assertEqual(result, [True])

    def _evaluate(self, script: str):
        result: list[object] = []
        loop = QEventLoop()
        self.page.page().runJavaScript(
            script,
            lambda value: (result.append(value), loop.quit()),
        )
        QTimer.singleShot(2_000, loop.quit)
        loop.exec()
        self.assertTrue(result, f"JavaScript timed out: {script}")
        return result[0]

    def _wait_for(self, script: str, timeout_seconds: float = 8) -> None:
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            if self._evaluate(script):
                return
            QTest.qWait(50)
        self.fail(f"Interface condition was not met: {script}")

    def test_week_shows_monday_through_saturday_without_sunday(self) -> None:
        expected_labels = [
            "Backlog",
            "Segunda",
            "Terça",
            "Quarta",
            "Quinta",
            "Sexta",
            "Sábado",
        ]
        self._wait_for("document.readyState === 'complete'")
        self._evaluate(
            "[...document.querySelectorAll('.nav-item')]"
            ".find((button) => button.textContent.includes('Semana')).click()"
        )
        self._wait_for("document.querySelector('.column-board') !== null")

        column_labels = json.loads(
            self._evaluate(
                "JSON.stringify("
                "[...document.querySelectorAll('.column-day-label strong')]"
                ".map((label) => label.textContent)"
                ")"
            )
        )
        self.assertEqual(column_labels, expected_labels)

        screenshot_path = os.environ.get("TASKMY_WEEK_UI_SCREENSHOT")
        if screenshot_path:
            self.page.repaint()
            QTest.qWait(500)
            self.assertTrue(self.page.grab().save(screenshot_path))

        self._wait_for("document.querySelector('.task-card') !== null")
        self._evaluate("document.querySelector('.task-card').click()")
        self._wait_for("document.querySelector('#task-planning') !== null")
        planning_options = json.loads(
            self._evaluate(
                "JSON.stringify("
                "[...document.querySelectorAll('#task-planning option')]"
                ".map((option) => option.textContent.trim())"
                ")"
            )
        )
        self.assertEqual(planning_options, expected_labels)

    def test_dialog_is_large_and_close_button_is_in_top_right(self) -> None:
        self._wait_for("document.readyState === 'complete'")
        self._evaluate(
            "[...document.querySelectorAll('.nav-item')]"
            ".find((button) => button.textContent.includes('Semana')).click()"
        )
        self._wait_for("document.querySelector('.task-card') !== null")
        self._evaluate("document.querySelector('.task-card').click()")
        self._wait_for(
            "document.querySelector('[role=dialog][aria-modal=true]') !== null"
        )

        layout = json.loads(
            self._evaluate(
                "JSON.stringify((() => {"
                "const dialog = document.querySelector('[role=dialog]');"
                "const closeButton = document.querySelector("
                "'[aria-label=\"Fechar detalhes da tarefa\"]'"
                ");"
                "const dialogBounds = dialog.getBoundingClientRect();"
                "const buttonBounds = closeButton.getBoundingClientRect();"
                "return ["
                "innerWidth,"
                "dialogBounds.width,"
                "buttonBounds.top - dialogBounds.top,"
                "dialogBounds.right - buttonBounds.right"
                "];"
                "})())"
            )
        )
        viewport_width, dialog_width, top_gap, right_gap = layout

        self.assertGreaterEqual(
            dialog_width,
            viewport_width * 0.75,
        )
        self.assertLessEqual(top_gap, 28)
        self.assertLessEqual(right_gap, 28)

    def test_card_opens_details_and_persists_description_and_subtask(
        self,
    ) -> None:
        self._wait_for("document.readyState === 'complete'")
        self._evaluate(
            "[...document.querySelectorAll('.nav-item')]"
            ".find((button) => button.textContent.includes('Semana')).click()"
        )
        self._wait_for("document.querySelector('.task-card') !== null")

        self._evaluate("document.querySelector('.task-card').click()")

        self._wait_for(
            "document.querySelector('[role=dialog][aria-modal=true]') !== null"
        )
        self._wait_for(
            "(() => {"
            "const dialog = document.querySelector('[role=dialog]');"
            "const bounds = dialog.getBoundingClientRect();"
            "const style = getComputedStyle(dialog);"
            "return bounds.width > 0 && bounds.height > 0 "
            "&& bounds.top < innerHeight && bounds.bottom > 0 "
            "&& style.visibility !== 'hidden' && style.display !== 'none';"
            "})()"
        )
        self.assertTrue(
            self._evaluate(
                "document.querySelector('#task-description') !== null"
            )
        )
        self.assertTrue(
            self._evaluate(
                "document.querySelector('#new-subtask-title') !== null"
            )
        )

        description = "Review the requirements with **care**."
        self._evaluate(
            "(() => {"
            "const field = document.querySelector('#task-description');"
            "const setter = Object.getOwnPropertyDescriptor("
            "HTMLTextAreaElement.prototype, 'value').set;"
            f"setter.call(field, {json.dumps(description)});"
            "field.dispatchEvent(new Event('input', { bubbles: true }));"
            "field.form.requestSubmit();"
            "})()"
        )
        self._wait_for(
            f"document.querySelector('#task-description').value === "
            f"{json.dumps(description)}"
        )

        subtask_title = "Confirm the acceptance criteria"
        self._evaluate(
            "(() => {"
            "const field = document.querySelector('#new-subtask-title');"
            "const setter = Object.getOwnPropertyDescriptor("
            "HTMLInputElement.prototype, 'value').set;"
            f"setter.call(field, {json.dumps(subtask_title)});"
            "field.dispatchEvent(new Event('input', { bubbles: true }));"
            "field.form.requestSubmit();"
            "})()"
        )
        self._wait_for(
            "[...document.querySelectorAll('.subtask-list li')]"
            ".some((item) => item.textContent.includes("
            f"{json.dumps(subtask_title)}))"
        )

        restored = self.repository.get(self.task.id)
        self.assertIsNotNone(restored)
        self.assertEqual(restored.description, description)
        self.assertEqual(restored.subtasks[0].title, subtask_title)

        self._evaluate(
            "document.querySelector("
            "'[aria-label=\"Fechar detalhes da tarefa\"]'"
            ").click()"
        )
        self._wait_for(
            "document.querySelector('[role=dialog]') === null"
        )
        self._evaluate("document.querySelector('.task-card').click()")
        self._wait_for(
            "document.querySelector('[role=dialog][aria-modal=true]') !== null"
        )
        self.assertEqual(
            self._evaluate(
                "document.querySelector('#task-description').value"
            ),
            description,
        )
        self.assertTrue(
            self._evaluate(
                "[...document.querySelectorAll('.subtask-list li')]"
                ".some((item) => item.textContent.includes("
                f"{json.dumps(subtask_title)}))"
            )
        )

        screenshot_path = os.environ.get("TASKMY_UI_SCREENSHOT")
        if screenshot_path:
            self.page.repaint()
            QTest.qWait(500)
            self.assertTrue(self.page.grab().save(screenshot_path))

        self._evaluate(
            "document.dispatchEvent("
            "new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })"
            ")"
        )
        self._wait_for("document.querySelector('[role=dialog]') === null")


if __name__ == "__main__":
    unittest.main()
