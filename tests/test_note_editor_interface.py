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

from backend.application.note_use_cases import (
    ArchiveNote,
    CreateNote,
    ExportNoteFile,
    ImportNoteFile,
    ListNotes,
    RestoreNote,
    SearchNotes,
    ToggleNotePinned,
    UpdateNote,
)
from backend.application.trash_use_cases import (
    ListTrash,
    MoveNoteToTrash,
    MoveTaskToTrash,
    RestoreNoteFromTrash,
    RestoreTaskFromTrash,
)
from backend.domain.note import Note
from backend.infrastructure.markdown_note_file_gateway import (
    MarkdownNoteFileGateway,
)
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.note_bridge import NoteBridge
from backend.presentation.trash_bridge import TrashBridge


@unittest.skipUnless(
    os.environ.get("TASKMY_RUN_UI_TESTS") == "1" and QApplication is not None,
    "Set TASKMY_RUN_UI_TESTS=1 to run the Qt WebEngine interface test.",
)
class NoteEditorInterfaceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = SQLiteDatabase(
            Path(self.temporary_directory.name) / "taskmy.sqlite3"
        )
        note_repository = SQLiteNoteRepository(database)
        task_repository = SQLiteTaskRepository(database)
        note_repository.create(
            Note.create(
                title="Research note",
                content_markdown="# Evidence\n\nImportant result.",
            )
        )
        note_file_gateway = MarkdownNoteFileGateway()
        self.bridge = NoteBridge(
            create_note=CreateNote(
                note_repository,
                task_repository,
                task_repository,
            ),
            list_notes=ListNotes(note_repository),
            update_note=UpdateNote(
                note_repository,
                task_repository,
                task_repository,
            ),
            toggle_note_pinned=ToggleNotePinned(note_repository),
            archive_note=ArchiveNote(note_repository),
            restore_note=RestoreNote(note_repository),
            search_notes=SearchNotes(note_repository),
            import_note_file=ImportNoteFile(
                note_repository,
                note_file_gateway,
            ),
            export_note_file=ExportNoteFile(
                note_repository,
                note_file_gateway,
            ),
        )
        self.trash_bridge = TrashBridge(
            list_trash=ListTrash(task_repository, note_repository),
            move_task_to_trash=MoveTaskToTrash(task_repository),
            move_note_to_trash=MoveNoteToTrash(note_repository),
            restore_task_from_trash=RestoreTaskFromTrash(task_repository),
            restore_note_from_trash=RestoreNoteFromTrash(note_repository),
        )

        self.application = QApplication.instance() or QApplication([])
        self.page = QWebEngineView()
        self.page.resize(1280, 820)
        self.page.show()
        self.channel = QWebChannel(self.page.page())
        self.channel.registerObject("taskMyNoteBridge", self.bridge)
        self.channel.registerObject("taskMyTrashBridge", self.trash_bridge)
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

    def _open_research_note(self) -> None:
        self._wait_for("document.readyState === 'complete'")
        self._evaluate(
            "[...document.querySelectorAll('.nav-item')]"
            ".find((button) => button.textContent.includes('Notas')).click()"
        )
        self._wait_for("document.querySelector('.note-library-item') !== null")
        self._evaluate("document.querySelector('.note-library-item').click()")
        self._wait_for("document.querySelector('.note-document') !== null")

    def test_edit_and_preview_actions_are_clear_and_positioned(self) -> None:
        self._open_research_note()

        edit_action = json.loads(
            self._evaluate(
                "JSON.stringify((() => {"
                "const toolbar = document.querySelector('.note-editor-toolbar');"
                "const button = document.querySelector('[aria-label=\"Editar nota\"]');"
                "if (!toolbar || !button) return null;"
                "const toolbarBounds = toolbar.getBoundingClientRect();"
                "const buttonBounds = button.getBoundingClientRect();"
                "return {"
                "text: button.textContent.trim(),"
                "rightGap: toolbarBounds.right - buttonBounds.right,"
                "pencil: button.querySelector('[aria-hidden=\"true\"]')"
                "?.textContent.trim() || ''"
                "};"
                "})())"
            )
        )
        self.assertIsNotNone(edit_action)
        self.assertIn("Editar nota", edit_action["text"])
        self.assertEqual(edit_action["pencil"], "✏️")
        self.assertGreaterEqual(edit_action["rightGap"], -1)
        self.assertLessEqual(edit_action["rightGap"], 4)

        preview_screenshot = os.environ.get("TASKMY_NOTE_PREVIEW_SCREENSHOT")
        if preview_screenshot:
            self.page.repaint()
            QTest.qWait(500)
            self.assertTrue(self.page.grab().save(preview_screenshot))

        self._evaluate("document.querySelector('[aria-label=\"Editar nota\"]').click()")
        self._wait_for("document.querySelector('#note-content') !== null")

        preview_action = json.loads(
            self._evaluate(
                "JSON.stringify((() => {"
                "const field = document.querySelector('.note-markdown-control');"
                "const button = document.querySelector("
                "'[aria-label=\"Visualizar nota formatada\"]'"
                ");"
                "if (!field || !button || !field.contains(button)) return null;"
                "const fieldBounds = field.getBoundingClientRect();"
                "const buttonBounds = button.getBoundingClientRect();"
                "return {"
                "text: button.textContent.trim(),"
                "rightGap: fieldBounds.right - buttonBounds.right,"
                "topGap: buttonBounds.top - fieldBounds.top"
                "};"
                "})())"
            )
        )
        self.assertIsNotNone(preview_action)
        self.assertIn("Visualizar nota", preview_action["text"])
        self.assertGreaterEqual(preview_action["rightGap"], 20)
        self.assertLessEqual(preview_action["rightGap"], 28)
        self.assertGreaterEqual(preview_action["topGap"], 0)
        self.assertLessEqual(preview_action["topGap"], 16)

        edit_screenshot = os.environ.get("TASKMY_NOTE_EDIT_SCREENSHOT")
        if edit_screenshot:
            self.page.repaint()
            QTest.qWait(500)
            self.assertTrue(self.page.grab().save(edit_screenshot))

        self._evaluate(
            "document.querySelector("
            "'[aria-label=\"Visualizar nota formatada\"]'"
            ").click()"
        )
        self._wait_for("document.querySelector('.note-document') !== null")
        self.assertFalse(
            self._evaluate("document.querySelector('#note-content') !== null")
        )

    def test_pinning_preserves_the_unsaved_note_text(self) -> None:
        self._open_research_note()
        self._evaluate("document.querySelector('[aria-label=\"Editar nota\"]').click()")
        self._wait_for("document.querySelector('#note-content') !== null")
        self._evaluate(
            "const field = document.querySelector('#note-content');"
            "Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')"
            ".set.call(field, 'Unsaved research result');"
            "field.dispatchEvent(new Event('input', { bubbles: true }));"
        )
        self._evaluate(
            "[...document.querySelectorAll('button')]"
            ".find(button => button.textContent.trim() === 'Fixar').click()"
        )
        self._wait_for("document.body.textContent.includes('Desafixar')")
        self.assertEqual(
            self._evaluate("document.querySelector('#note-content').value"),
            "Unsaved research result",
        )

    def test_repeated_submit_creates_only_one_note(self) -> None:
        self._open_research_note()
        self._evaluate("document.querySelector('.note-back-button').click()")
        self._wait_for("document.querySelector('.notes-library-page') !== null")
        self._evaluate(
            "[...document.querySelectorAll('button')]"
            ".find(button => button.textContent.includes('Nova nota')).click()"
        )
        self._wait_for("document.querySelector('#note-title') !== null")
        self._evaluate(
            "const field = document.querySelector('#note-title');"
            "Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')"
            ".set.call(field, 'Single submission');"
            "field.dispatchEvent(new Event('input', { bubbles: true }));"
        )
        self._evaluate(
            "const form = document.querySelector('.note-editor');"
            "form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));"
            "form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));"
        )
        self._wait_for("document.querySelector('.note-document') !== null")
        self.assertEqual(len(json.loads(self.bridge.list_notes())["notes"]), 2)

    def test_leaving_notes_keeps_the_draft_when_discard_is_cancelled(self) -> None:
        self._open_research_note()
        self._evaluate("document.querySelector('[aria-label=\"Editar nota\"]').click()")
        self._wait_for("document.querySelector('#note-content') !== null")
        self._evaluate(
            "const field = document.querySelector('#note-content');"
            "Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')"
            ".set.call(field, 'Keep this draft');"
            "field.dispatchEvent(new Event('input', { bubbles: true }));"
            "window.confirm = () => false;"
        )
        self._evaluate(
            "[...document.querySelectorAll('.nav-item')]"
            ".find(button => button.textContent.includes('Semana')).click()"
        )
        self.assertEqual(
            self._evaluate("document.querySelector('#note-content')?.value"),
            "Keep this draft",
        )
        self._evaluate("document.querySelector('.note-back-button').click()")
        self.assertEqual(
            self._evaluate("document.querySelector('#note-content')?.value"),
            "Keep this draft",
        )
        self._evaluate(
            "window.confirm = () => true;"
            "document.querySelector('.note-back-button').click()"
        )
        self._wait_for("document.querySelector('.notes-library-page') !== null")

    def test_trash_action_uses_taskmy_confirmation(self) -> None:
        self._open_research_note()
        self._evaluate(
            "window.taskMyNativeConfirmCalled = false;"
            "window.confirm = () => {"
            "window.taskMyNativeConfirmCalled = true;"
            "return false;"
            "};"
            "document.querySelector("
            "'[aria-label=\"Mover nota para a lixeira\"]'"
            ").click()"
        )

        self._wait_for(
            "document.querySelector('[role=dialog][aria-modal=true]') !== null"
        )
        self.assertFalse(self._evaluate("window.taskMyNativeConfirmCalled"))

        dialog = json.loads(
            self._evaluate(
                "JSON.stringify((() => {"
                "const element = document.querySelector('[role=dialog]');"
                "return {"
                "title: element.querySelector('h2').textContent.trim(),"
                "description: element.querySelector('#note-trash-description')"
                ".textContent.trim(),"
                "actions: [...element.querySelectorAll("
                "'.note-trash-actions button'"
                ")]"
                ".map((button) => button.textContent.trim())"
                "};"
                "})())"
            )
        )
        self.assertEqual(dialog["title"], "Mover esta nota para a lixeira?")
        self.assertIn("Research note", dialog["description"])
        self.assertIn("restaurada", dialog["description"])
        self.assertEqual(
            dialog["actions"],
            ["Cancelar", "Mover para a lixeira"],
        )

        screenshot_path = os.environ.get("TASKMY_NOTE_TRASH_SCREENSHOT")
        if screenshot_path:
            self.page.repaint()
            QTest.qWait(500)
            self.assertTrue(self.page.grab().save(screenshot_path))

        self._evaluate(
            "[...document.querySelectorAll('[role=dialog] button')]"
            ".find((button) => button.textContent.trim() === 'Cancelar').click()"
        )
        self._wait_for(
            "document.querySelector('[role=dialog][aria-modal=true]') === null"
        )
        self.assertTrue(
            self._evaluate("document.querySelector('.note-document') !== null")
        )

        self._evaluate(
            "document.querySelector("
            "'[aria-label=\"Mover nota para a lixeira\"]'"
            ").click()"
        )
        self._wait_for(
            "document.querySelector('[role=dialog][aria-modal=true]') !== null"
        )
        self._evaluate(
            "document.querySelector("
            "'[aria-label=\"Confirmar envio da nota para a lixeira\"]'"
            ").click()"
        )
        self._wait_for("document.querySelector('.notes-library-page') !== null")
        self.assertFalse(
            self._evaluate("document.body.textContent.includes('Research note')")
        )


if __name__ == "__main__":
    unittest.main()
