import json
import os
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from tests import test_task_detail_interface as ui
from backend.application.workspace_use_cases import WorkspaceActions
from backend.application.data_transfer import DataTransfer
from backend.infrastructure.sqlite_data_transfer import SQLiteDataTransferRepository
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.presentation.workspace_bridge import WorkspaceBridge


@unittest.skipUnless(os.environ.get("TASKMY_RUN_UI_TESTS") == "1" and ui.QApplication is not None, "Desktop tests are opt-in.")
class WorkspaceInterfaceTests(unittest.TestCase):
    _load = ui.TaskDetailInterfaceTests._load
    _evaluate = ui.TaskDetailInterfaceTests._evaluate
    _wait_for = ui.TaskDetailInterfaceTests._wait_for
    tearDown = ui.TaskDetailInterfaceTests.tearDown

    def setUp(self):
        ui.TaskDetailInterfaceTests.setUp(self)
        database = SQLiteDatabase(ui.Path(self.temporary_directory.name) / "taskmy.sqlite3")
        actions = WorkspaceActions(self.repository)
        actions.dismiss_welcome()
        self.workspace = WorkspaceBridge(actions, DataTransfer(SQLiteDataTransferRepository(database)))
        self.channel.registerObject("taskMyWorkspaceBridge", self.workspace)
        from backend.application import note_use_cases as notes
        from backend.application.search_use_cases import GlobalSearch, TaskSearchSource, NoteSearchSource
        from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
        from backend.presentation.note_bridge import NoteBridge
        from backend.presentation.search_bridge import SearchBridge
        from backend.domain.note import Note
        self.note_repository = SQLiteNoteRepository(database)
        self.note = self.note_repository.create(Note.create("Searchable note", "# Saved content"))
        self.note_bridge = NoteBridge(
            create_note=notes.CreateNote(self.note_repository, self.repository, self.repository),
            list_notes=notes.ListNotes(self.note_repository),
            update_note=notes.UpdateNote(self.note_repository, self.repository, self.repository),
            toggle_note_pinned=notes.ToggleNotePinned(self.note_repository),
            archive_note=notes.ArchiveNote(self.note_repository),
            restore_note=notes.RestoreNote(self.note_repository),
            search_notes=notes.SearchNotes(self.note_repository),
            import_note_file=None,
            export_note_file=None,
        )
        self.search_bridge = SearchBridge(GlobalSearch((TaskSearchSource(self.repository), NoteSearchSource(self.note_repository))))
        self.channel.registerObject("taskMyNoteBridge", self.note_bridge)
        self.channel.registerObject("taskMySearchBridge", self.search_bridge)
        self._load(self.page.url())
        self._wait_for("document.querySelector('.nav-item') !== null")

    def click_text(self, text):
        self._evaluate(f"[...document.querySelectorAll('button')].find(b => b.textContent.trim() === {json.dumps(text)}).click()")

    def field(self, selector, value):
        self._evaluate(
            f"(() => {{ const field = document.querySelector({json.dumps(selector)});"
            "const prototype = field.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : field.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype;"
            f"Object.getOwnPropertyDescriptor(prototype, 'value').set.call(field, {json.dumps(value)});"
            "field.dispatchEvent(new Event(field.tagName === 'SELECT' ? 'change' : 'input', {bubbles: true})); })()"
        )

    def open_task(self):
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Backlog')).click()")
        self._wait_for("document.querySelector('.task-card') !== null")
        self._evaluate(f"[...document.querySelectorAll('.task-card')].find(card => card.textContent.includes({json.dumps(self.task.title)})).click()")
        self._wait_for("document.querySelector('.time-tracking-panel') !== null")

    def test_navigation_backlog_and_other_weeks(self):
        self.repository.plan_task(self.task.id, date(2026, 1, 5))
        self._load(self.page.url())
        self._wait_for("document.querySelector('.nav-item') !== null")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Backlog')).click()")
        self._wait_for("document.querySelector('.single-column') !== null")
        self.assertEqual(self._evaluate("document.querySelectorAll('.day-column').length"), 1)
        self.assertEqual(self._evaluate("document.querySelectorAll('.task-card').length"), 0)
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Semana')).click()")
        self._wait_for("document.querySelector('[aria-label=\"Semana anterior\"]') !== null")
        before = self._evaluate("document.querySelector('.week-range-label').textContent")
        self._evaluate("document.querySelector('[aria-label=\"Semana anterior\"]').click()")
        self._wait_for(f"document.querySelector('.week-range-label').textContent !== {json.dumps(before)}")
        self.assertEqual(self._evaluate("document.querySelectorAll('.day-column').length"), 7)

    def test_subtask_edit_through_real_bridge(self):
        self.open_task()
        self.field('#new-subtask-title', 'Draft')
        self._evaluate("document.querySelector('.subtask-form').requestSubmit()")
        self._wait_for("document.querySelector('[aria-label=\"Editar subtarefa Draft\"]') !== null")
        self._evaluate("document.querySelector('[aria-label=\"Editar subtarefa Draft\"]').click()")
        self.field('[aria-label="Editar título da subtarefa"]', 'Final draft')
        self.click_text('Salvar subtarefa')
        self._wait_for("document.querySelector('[aria-label=\"Editar subtarefa Final draft\"]') !== null")
        self.assertEqual(self.repository.get(self.task.id).subtasks[0].title, 'Final draft')
        ui.QTest.qWait(200)
        self.page.grab().save('/tmp/taskmy-workspace-review.png')

    def test_task_elapsed_time_needs_no_start_or_manual_hours(self):
        created_at = datetime.now(timezone.utc) - timedelta(days=2, hours=3, minutes=5)
        with patch('backend.domain.task.datetime') as clock:
            clock.now.return_value = created_at
            self.task = self.repository.create('Automatic duration')
        self._load(self.page.url())
        self._wait_for("document.querySelector('.nav-item') !== null")
        self.open_task()
        self.assertEqual(self._evaluate("document.querySelector('.time-summary strong').textContent"), '2 dias 3h 5min')
        self.assertEqual(self._evaluate("document.querySelectorAll('.session-history, .time-button, #task-planned-time, input[type=datetime-local]').length"), 0)
        self._evaluate("window.dispatchEvent(new KeyboardEvent('keydown', {key: 's', ctrlKey: true, shiftKey: true, bubbles: true}))")
        self.assertIsNone(self.repository.get_active_work_session())
        self.click_text('Concluir tarefa')
        self._wait_for("document.querySelector('.time-tracking-panel').textContent.includes('Da criação até a conclusão.')")
        finished = self.repository.get(self.task.id)
        self.assertEqual(finished.work_sessions, ())
        self.assertEqual(finished.created_at, created_at)
        self.assertIsNotNone(finished.completed_at)
        self._load(self.page.url())
        self._wait_for("document.querySelector('.nav-item') !== null")
        self.open_task()
        self.assertEqual(self._evaluate("document.querySelector('.time-summary strong').textContent"), '2 dias 3h 5min')

    def test_archive_restore_and_keyboard_completion(self):
        self.open_task()
        self.click_text('Arquivar tarefa')
        self._wait_for("document.querySelector('[role=dialog]') === null")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Arquivadas')).click()")
        self._wait_for("document.querySelector('.task-card') !== null")
        self._evaluate("document.querySelector('.task-card').click()")
        self._wait_for("document.querySelector('.task-details') !== null")
        self.click_text('Restaurar do arquivo')
        self._wait_for("document.querySelector('.task-details') === null")
        self.open_task()
        self._evaluate("window.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', ctrlKey: true, shiftKey: true, bubbles: true}))")
        self._wait_for("[...document.querySelectorAll('button')].some(b => b.textContent === 'Reabrir tarefa')")
        self.assertEqual(self.repository.get(self.task.id).status.value, 'completed')

    def test_search_opens_note_and_task_from_past_week(self):
        self.field('#global-search', 'Searchable')
        self._evaluate("document.querySelector('.global-search-form').requestSubmit()")
        self._wait_for("document.querySelector('.global-search-result') !== null")
        self._evaluate("document.querySelector('.global-search-result').click()")
        self._wait_for("document.querySelector('.note-editor') !== null")
        self.assertTrue(self._evaluate("document.body.textContent.includes('Saved content')"))
        self.repository.plan_task(self.task.id, date(2026, 1, 5))
        self.field('#global-search', 'Describe')
        self._evaluate("document.querySelector('.global-search-form').requestSubmit()")
        self._wait_for("document.querySelector('.global-search-result') !== null")
        self._evaluate("document.querySelector('.global-search-result').click()")
        self._wait_for("document.querySelector('.task-details') !== null")
        self.assertEqual(self._evaluate("document.querySelector('[aria-label=\"Data planejada\"]').value"), '2026-01-05')

    def test_notes_and_forms_fit_narrow_windows_and_zoom(self):
        self.note_repository.update(self.note.update(
            'Presentation preparation ' + 'LongTitle' * 15,
            '# Notes\n' + 'LongContent' * 40,
        ))
        self.repository.create_category('Category ' + 'LongName' * 12, '#AED9E0')
        self._load(self.page.url())
        self._wait_for("document.querySelector('.nav-item') !== null")

        def assert_content_fits():
            result = json.loads(self._evaluate("""
                JSON.stringify({
                    pageFits: document.documentElement.scrollWidth <= innerWidth + 2,
                    overflowing: [...document.querySelectorAll(
                        '.notes-library, .notes-library-overview, .note-editor, '
                        + '.note-editor-toolbar, .note-reference-fields, .settings-card, '
                        + '.category-settings-form, .task-details, .task-detail-form'
                    )].filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 2)
                      .map(el => el.className),
                    outside: [...document.querySelectorAll('button,input,select,textarea')]
                        .filter(el => {
                            const r = el.getBoundingClientRect();
                            return r.width && (r.left < -2 || r.right > innerWidth + 2);
                        }).map(el => el.className)
                })
            """))
            self.assertTrue(result['pageFits'], result)
            self.assertEqual(result['overflowing'], [], result)
            self.assertEqual(result['outside'], [], result)

        for width, zoom in ((1280, 1), (960, 1), (760, 1), (390, 1), (1280, 1.5)):
            with self.subTest(width=width, zoom=zoom):
                self.page.resize(width, 640)
                self.page.setZoomFactor(zoom)
                self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Notas')).click()")
                self._wait_for("document.querySelector('.notes-library') !== null")
                ui.QTest.qWait(100)
                assert_content_fits()
                self.assertTrue(self._evaluate("""
                    document.querySelector('.notes-toolbar .filter-control') !== null
                    && document.querySelector('.notes-toolbar .note-list-tabs') !== null
                """))
                self._evaluate("document.querySelector('.note-library-item').click()")
                self._wait_for("document.querySelector('.note-editor') !== null")
                assert_content_fits()
                self._evaluate("document.querySelector('.note-edit-action').click()")
                self._wait_for("document.querySelector('#note-content') !== null")
                assert_content_fits()
                self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Configurações')).click()")
                self._wait_for("document.querySelector('.category-settings-form') !== null")
                assert_content_fits()
                self.open_task()
                assert_content_fits()
                self._evaluate("document.querySelector('.detail-close-button').click()")
                self._wait_for("document.querySelector('.task-details') === null")

    def test_permanent_deletion_uses_app_dialog_and_requires_confirmation(self):
        from PySide6.QtCore import Qt
        from backend.application.trash_use_cases import (
            ListTrash, MoveTaskToTrash, MoveNoteToTrash,
            RestoreTaskFromTrash, RestoreNoteFromTrash,
        )
        from backend.presentation.trash_bridge import TrashBridge

        self.trash_bridge = TrashBridge(
            ListTrash(self.repository, self.note_repository),
            MoveTaskToTrash(self.repository), MoveNoteToTrash(self.note_repository),
            RestoreTaskFromTrash(self.repository), RestoreNoteFromTrash(self.note_repository),
        )
        self.channel.registerObject('taskMyTrashBridge', self.trash_bridge)
        self.trash_bridge.move_note_to_trash(self.note.id)
        self.trash_bridge.move_task_to_trash(self.task.id)
        self._load(self.page.url())
        self._wait_for("document.querySelector('.nav-item') !== null")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Lixeira')).click()")
        self._wait_for("document.querySelectorAll('.trash-item').length === 2")
        self._evaluate("window.nativeConfirmCalls = 0; window.confirm = () => { window.nativeConfirmCalls++; return false; }")

        for kind, title in (('note', self.note.title), ('task', self.task.title)):
            opener = f"document.querySelector('.trash-kind.is-{kind}').closest('.trash-item').querySelector('.danger-button')"
            self._evaluate(f"{opener}.focus(); {opener}.click()")
            self._wait_for("document.querySelector('dialog[open]') !== null")
            self.assertIn(title, self._evaluate("document.querySelector('dialog[open]').textContent"))
            self.assertEqual(self._evaluate("document.activeElement.textContent.trim()"), 'Cancelar')
            self.click_text('Cancelar')
            self._wait_for("document.querySelector('dialog[open]') === null")
            self.assertTrue(self._evaluate(f"document.activeElement === {opener}"))
            self.assertIsNotNone((self.note_repository if kind == 'note' else self.repository).get_trashed(self.note.id if kind == 'note' else self.task.id))

            self._evaluate(f"{opener}.click()")
            self._wait_for("document.querySelector('dialog[open]') !== null")
            for _ in range(5):
                ui.QTest.keyClick(self.page.focusProxy(), Qt.Key.Key_Tab)
                self.assertTrue(self._evaluate("document.querySelector('dialog[open]').contains(document.activeElement)"))
            ui.QTest.keyClick(self.page.focusProxy(), Qt.Key.Key_Escape)
            self._wait_for("document.querySelector('dialog[open]') === null")
            self.assertTrue(self._evaluate(f"document.activeElement === {opener}"))

            self._evaluate(f"{opener}.click()")
            self._wait_for("document.querySelector('dialog[open]') !== null")
            self._evaluate("document.querySelector('dialog[open] .danger-button').click()")
            self._wait_for(f"document.querySelector('.trash-kind.is-{kind}') === null")
            self._wait_for("document.querySelector('dialog[open]') === null")
            self.assertIsNone((self.note_repository if kind == 'note' else self.repository).get_trashed(self.note.id if kind == 'note' else self.task.id))
        self.assertEqual(self._evaluate('window.nativeConfirmCalls'), 0)
        self.assertTrue(self._evaluate("document.body.textContent.includes('A lixeira está vazia')"))

    def test_export_and_import_use_real_file_dialogs(self):
        from PySide6.QtWidgets import QFileDialog, QLineEdit
        from PySide6.QtCore import QTimer
        export_path = ui.Path(self.temporary_directory.name) / 'export.json'
        import_path = ui.Path(self.temporary_directory.name) / 'import.md'
        import_path.write_text('- [ ] Imported task\n  - [ ] Child\n')
        def accept_file(path):
            def select():
                for widget in self.application.topLevelWidgets():
                    if isinstance(widget, QFileDialog) and widget.isVisible():
                        widget.setDirectory(str(path.parent))
                        def fill_and_accept():
                            widget.findChild(QLineEdit, 'fileNameEdit').setText(str(path))
                            widget.accept()
                        QTimer.singleShot(250, fill_and_accept)
                        QTimer.singleShot(1500, widget.reject)
                        return
                QTimer.singleShot(50, select)
            QTimer.singleShot(50, select)
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Configurações')).click()")
        self._wait_for("document.querySelector('.data-transfer') !== null")
        accept_file(export_path)
        self.click_text('Exportar todos os dados em JSON')
        self._wait_for("document.querySelector('.data-transfer').textContent.includes('Dados exportados')")
        self.assertTrue(export_path.exists(), self._evaluate("document.querySelector('.data-transfer').textContent"))
        self.assertEqual(len(json.loads(export_path.read_text())['tables']['tasks']), 1)
        accept_file(import_path)
        self.click_text('Selecionar Markdown de tarefas')
        self._wait_for("document.querySelector('.import-preview') !== null")
        self.click_text('Confirmar importação')
        self._wait_for("document.querySelector('.data-transfer').textContent.includes('1 tarefa(s) importada(s)')")
        self.assertEqual([t.title for t in self.repository.list_all_tasks()], ['Describe this task', 'Imported task'])
