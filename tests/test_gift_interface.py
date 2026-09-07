import json
import os
import unittest

from tests import test_task_detail_interface as ui
from tests import test_workspace_interface as workspace_ui
from backend.application.gift_use_cases import GiftLists
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_gift_repository import SQLiteGiftRepository
from backend.presentation.gift_bridge import GiftBridge


@unittest.skipUnless(os.environ.get("TASKMY_RUN_UI_TESTS") == "1" and ui.QApplication is not None, "Desktop tests are opt-in.")
class GiftInterfaceTests(unittest.TestCase):
    _load = ui.TaskDetailInterfaceTests._load
    _evaluate = ui.TaskDetailInterfaceTests._evaluate
    _wait_for = ui.TaskDetailInterfaceTests._wait_for
    tearDown = ui.TaskDetailInterfaceTests.tearDown
    field = workspace_ui.WorkspaceInterfaceTests.field
    click_text = workspace_ui.WorkspaceInterfaceTests.click_text

    def setUp(self):
        ui.TaskDetailInterfaceTests.setUp(self)
        self.gift_bridge = GiftBridge(GiftLists(SQLiteGiftRepository(
            SQLiteDatabase(ui.Path(self.temporary_directory.name) / "taskmy.sqlite3")
        )))
        self.channel.registerObject("taskMyGiftBridge", self.gift_bridge)
        from backend.application import trash_use_cases as trash
        from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
        from backend.presentation.trash_bridge import TrashBridge
        note_repository = SQLiteNoteRepository(SQLiteDatabase(ui.Path(self.temporary_directory.name) / "taskmy.sqlite3"))
        self.trash_bridge = TrashBridge(
            trash.ListTrash(self.repository, note_repository), trash.MoveTaskToTrash(self.repository),
            trash.MoveNoteToTrash(note_repository), trash.RestoreTaskFromTrash(self.repository),
            trash.RestoreNoteFromTrash(note_repository),
        )
        self.channel.registerObject("taskMyTrashBridge", self.trash_bridge)
        self._load(self.page.url())

    def open_gifts(self):
        self._wait_for("[...document.querySelectorAll('.nav-item')].some(b => b.textContent.includes('Presentes'))")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Presentes')).click()")
        self._wait_for("document.querySelector('#gift-person-name') !== null")

    def test_birthday_round_trip_and_daily_dashboard_navigation(self):
        from datetime import date, timedelta
        from backend.application.dashboard_use_cases import GetDashboard
        from backend.presentation.dashboard_bridge import DashboardBridge
        from backend.application.workspace_use_cases import WorkspaceActions
        from backend.application.data_transfer import DataTransfer
        from backend.infrastructure.sqlite_data_transfer import SQLiteDataTransferRepository
        from backend.presentation.workspace_bridge import WorkspaceBridge
        today = date.today()
        database = SQLiteDatabase(ui.Path(self.temporary_directory.name) / 'taskmy.sqlite3')
        people = SQLiteGiftRepository(database)
        actions = WorkspaceActions(self.repository)
        actions.dismiss_welcome()
        self.workspace_bridge = WorkspaceBridge(actions, DataTransfer(SQLiteDataTransferRepository(database)))
        self.channel.registerObject('taskMyWorkspaceBridge', self.workspace_bridge)
        self.dashboard_bridge = DashboardBridge(GetDashboard(self.repository, people))
        self.channel.registerObject('taskMyDashboardBridge', self.dashboard_bridge)
        self.repository.plan_task(self.task.id, today)
        due_task = self.repository.create('Submit tomorrow')
        self.repository.set_due_date(due_task.id, today + timedelta(days=1))
        self.gift_bridge.save_person(0, 'Another person')
        self._load(self.page.url())
        self.open_gifts()
        self.field('#gift-person-name', 'Birthday person')
        self.field('#gift-birthday-day', str(today.day))
        self.field('#gift-birthday-month', str(today.month))
        self.click_text('Adicionar pessoa')
        self._wait_for("document.querySelector('.gift-birthday-label') !== null")
        self.assertIn(today.strftime('%d/%m'), self._evaluate("document.querySelector('.gift-birthday-label').textContent"))
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Visão geral')).click()")
        self._wait_for("document.querySelector('.overview-birthday-list') !== null")
        self.assertIn('Birthday person', self._evaluate("document.querySelector('.overview-birthday-list').textContent"))
        self.assertIn('Hoje!', self._evaluate("document.querySelector('.birthday-countdown').textContent"))
        self.assertIn(self.task.title, self._evaluate("document.querySelectorAll('.overview-day')[0].textContent"))
        self.assertIn('Submit tomorrow', self._evaluate("document.querySelectorAll('.overview-day')[1].textContent"))
        self.assertIn('Prazo final', self._evaluate("document.querySelectorAll('.overview-day')[1].textContent"))
        for theme, width in [('light', 1280), ('dark', 960), ('light', 760)]:
            self.page.resize(width, 820)
            self._evaluate(f"document.documentElement.dataset.theme = '{theme}'")
            ui.QTest.qWait(150)
            self.assertTrue(self._evaluate("document.documentElement.scrollWidth <= innerWidth"))
            if os.environ.get('TASKMY_OVERVIEW_SCREENSHOTS'):
                self.page.grab().save(f'/tmp/taskmy-overview-{theme}-{width}.png')
        self._evaluate("document.querySelector('.overview-day .overview-task').click()")
        self._wait_for("document.querySelector('.task-details') !== null")
        self._evaluate("document.querySelector('.detail-close-button').click()")
        self._wait_for("document.querySelector('.task-details') === null")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Visão geral')).click()")
        self._wait_for("document.querySelector('.overview-birthday-list') !== null")
        self._evaluate("document.querySelector('[aria-label=\"Ver presentes de Birthday person\"]').click()")
        self._wait_for("document.querySelector('.gift-list-header h2')?.textContent === 'Birthday person'")
        self._wait_for("document.querySelector('[aria-label=\"Editar nome e aniversário\"]:not(:disabled)') !== null")
        self._evaluate("document.querySelector('[aria-label=\"Editar nome e aniversário\"]').click()")
        self._wait_for("document.querySelector('#gift-birthday-day').value !== ''")
        self.assertEqual(self._evaluate("document.querySelector('#gift-birthday-day').value"), str(today.day))
        self.assertEqual(self._evaluate("document.querySelector('#gift-birthday-month').value"), str(today.month))
        if os.environ.get('TASKMY_OVERVIEW_SCREENSHOTS'):
            ui.QTest.qWait(150)
            self.page.grab().save('/tmp/taskmy-birthday-form.png')
        self.field('#gift-birthday-day', '31')
        self.field('#gift-birthday-month', '12')
        self.click_text('Salvar pessoa')
        self._wait_for("document.querySelector('.gift-birthday-label')?.textContent.includes('31/12')")
        self._load(self.page.url())
        self.open_gifts()
        self._wait_for("document.querySelectorAll('.gift-person').length === 2")
        self._evaluate("[...document.querySelectorAll('.gift-person')].find(b => b.textContent.includes('Birthday person')).click()")
        self._wait_for("document.querySelector('.gift-birthday-label')?.textContent.includes('31/12')")

    def test_create_gift_with_image_edit_and_reopen(self):
        self.open_gifts()
        self.field('#gift-person-name', 'Ana')
        self.click_text('Adicionar pessoa')
        self._wait_for("document.querySelector('.gift-person[aria-pressed=true]') !== null")
        ui.QTest.qWait(100)
        self._wait_for("[...document.querySelectorAll('button')].some(b => b.textContent === 'Adicionar presente' && !b.disabled)")
        self.click_text('Adicionar presente')
        self._wait_for("document.querySelector('#gift-title') !== null")
        self.field('#gift-title', 'Livro de receitas')
        self.field('#gift-link', 'https://example.com/livro')
        self.field('#gift-observation', 'Ela comentou que queria aprender a cozinhar.')
        self.attach_image()
        self._wait_for("document.querySelector('.gift-attachment img') !== null")
        self.click_text('Salvar presente')
        self._wait_for("document.querySelector('.gift-card') !== null")
        self._load(self.page.url())
        self.open_gifts()
        self._wait_for("document.querySelector('.gift-card') !== null")
        self.assertTrue(self._evaluate("document.querySelector('.gift-card').textContent.includes('Livro de receitas')"))
        self._evaluate("document.querySelector('[aria-label=\"Editar presente Livro de receitas\"]').click()")
        self.field('#gift-title', 'Livro de receitas vegetarianas')
        self.click_text('Salvar presente')
        self._wait_for("document.querySelector('.gift-card').textContent.includes('vegetarianas')")
        people = json.loads(self.gift_bridge.list_people())["people"]
        gifts = json.loads(self.gift_bridge.list_gifts(people[0]["id"]))["gifts"]
        self.assertEqual(gifts[0]["title"], 'Livro de receitas vegetarianas')
        self.assertTrue(gifts[0]["image_data_url"].startswith('data:image/png;base64,'))
        self._evaluate("document.querySelector('.gift-image-button').click()")
        self._wait_for("document.querySelector('.gift-preview[open]') !== null")
        self.click_text('Fechar imagem')
        self._wait_for("document.querySelector('.gift-preview') === null")
        for theme, width in [('light', 1280), ('dark', 960)]:
            self.page.resize(width, 820)
            self._evaluate(f"document.documentElement.dataset.theme = '{theme}'")
            ui.QTest.qWait(150)
            self.assertTrue(self._evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
            self.assertTrue(self._evaluate("document.querySelector('.gift-card img').naturalWidth > 0"))
            self.page.grab().save(f'/tmp/taskmy-gifts-{theme}.png')

    def attach_image(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QImage, QPainter, QColor, QFont
        from PySide6.QtWidgets import QFileDialog, QLineEdit
        path = ui.Path(self.temporary_directory.name) / 'book.png'
        image = QImage(400, 240, QImage.Format.Format_RGB32)
        image.fill(QColor('#AED9E0'))
        painter = QPainter(image)
        painter.setPen(QColor('#243B53'))
        painter.setFont(QFont('Sans', 22))
        painter.drawText(70, 115, 'Livro de receitas')
        painter.end()
        image.save(str(path))
        def select():
            for widget in self.application.topLevelWidgets():
                if isinstance(widget, QFileDialog) and widget.isVisible():
                    widget.setDirectory(str(path.parent))
                    def accept():
                        widget.findChild(QLineEdit, 'fileNameEdit').setText(str(path))
                        widget.accept()
                    QTimer.singleShot(100, accept)
                    return
            QTimer.singleShot(50, select)
        QTimer.singleShot(50, select)
        self.click_text('Anexar imagem ou print')

    def test_unsaved_changes_and_gift_trash_restore(self):
        self.open_gifts()
        self.field('#gift-person-name', 'Ana')
        self.click_text('Adicionar pessoa')
        self._wait_for("document.querySelector('.gift-person') !== null")
        ui.QTest.qWait(100)
        self._wait_for("[...document.querySelectorAll('button')].some(b => b.textContent === 'Adicionar presente' && !b.disabled)")
        self.click_text('Adicionar presente')
        self._wait_for("document.querySelector('#gift-title') !== null")
        self.field('#gift-title', 'Caneca')
        self._evaluate("window.confirm = () => false")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Semana')).click()")
        self.assertEqual(self._evaluate("document.querySelector('#gift-title').value"), 'Caneca')
        self.click_text('Salvar presente')
        self._wait_for("document.querySelector('.gift-card') !== null")
        self.click_text('Mover para a lixeira')
        self._wait_for("document.querySelector('.gift-card') === null")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Lixeira')).click()")
        self._wait_for("document.querySelector('.trash-item') !== null")
        self.assertEqual(self._evaluate("document.querySelector('.trash-kind').textContent"), 'Presente')
        self.click_text('Restaurar')
        self._wait_for("document.querySelector('.trash-item') === null")
        self.open_gifts()
        self._wait_for("document.querySelector('.gift-card') !== null")
        self.assertTrue(self._evaluate("document.querySelector('.gift-card').textContent.includes('Caneca')"))
        self._evaluate("document.querySelector('[aria-label=\"Mover lista para a lixeira\"]').click()")
        self._wait_for("document.querySelector('.gift-person') === null")
        self._evaluate("[...document.querySelectorAll('.nav-item')].find(b => b.textContent.includes('Lixeira')).click()")
        self._wait_for("document.querySelector('.trash-kind')?.textContent === 'Lista de presentes'")
        self.click_text('Excluir permanentemente')
        self._wait_for("document.querySelector('.permanent-delete-dialog[open]') !== null")
        self.assertTrue(self._evaluate("document.querySelector('#permanent-delete-description').textContent.includes('Todos os presentes')"))
        self.click_text('Cancelar')
        self.click_text('Restaurar')
        self.open_gifts()
        self._wait_for("document.querySelector('.gift-card') !== null")
