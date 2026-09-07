"""Desktop entry points for complete workspace actions."""

import json
import sqlite3
from pathlib import Path

from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QFileDialog

from backend import __version__
from backend.application.task_use_cases import TaskNotFound
from backend.application.workspace_use_cases import WorkspaceActions
from backend.application.data_transfer import parse_task_markdown
from backend.domain.work_session import WorkSessionError
from backend.domain.task import TaskStartBlocked


class WorkspaceBridge(QObject):
    def __init__(self, actions: WorkspaceActions, transfer=None, dialog_parent=None):
        super().__init__()
        self.actions = actions
        self.transfer = transfer
        self.dialog_parent = dialog_parent
        self._import_preview = None

    def _call(self, action, *args, key="result"):
        try:
            return json.dumps({"ok": True, key: action(*args)}, ensure_ascii=False)
        except TaskNotFound:
            message = "A tarefa não foi encontrada."
        except WorkSessionError:
            message = "Informe início anterior ao fim, sem datas futuras e com duração positiva."
        except TaskStartBlocked:
            message = "Reabra a tarefa antes de retomar a sessão."
        except ValueError as error:
            message = str(error) or "Verifique os campos. O título não pode ficar vazio."
        except (OSError, sqlite3.Error):
            message = "Não foi possível salvar ou ler os dados. Verifique o arquivo e tente novamente."
        return json.dumps({"ok": False, "error": {"code": "workspace_action_failed", "message": message}}, ensure_ascii=False)

    @Slot(result=str)
    def list_tasks(self):
        return self._call(lambda: self.actions.list_tasks() + self.actions.list_tasks(True), key="tasks")

    @Slot(int, result=str)
    def get_task(self, task_id):
        return self._call(self.actions.task_view, task_id, key="task")

    @Slot(int, str, int, result=str)
    def move_task(self, task_id, planned_date, position):
        return self._call(self.actions.move_task, task_id, planned_date, position)

    @Slot(int, bool, result=str)
    def archive_task(self, task_id, archived):
        return self._call(self.actions.archive_task, task_id, archived)

    @Slot(int, result=str)
    def mark_in_progress(self, task_id):
        return self._call(self.actions.mark_in_progress, task_id)

    @Slot(int, int, str, result=str)
    def edit_subtask(self, task_id, subtask_id, title):
        return self._call(self.actions.edit_subtask, task_id, subtask_id, title)

    @Slot(int, int, result=str)
    def remove_subtask(self, task_id, subtask_id):
        return self._call(self.actions.remove_subtask, task_id, subtask_id)

    @Slot(int, int, int, result=str)
    def move_subtask(self, task_id, subtask_id, direction):
        return self._call(self.actions.move_subtask, task_id, subtask_id, direction)

    @Slot(int, result=str)
    def list_sessions(self, task_id):
        return self._call(self.actions.list_sessions, task_id, key="sessions")

    @Slot(int, int, str, str, result=str)
    def save_interval(self, task_id, session_id, start, end):
        return self._call(self.actions.save_interval, task_id, session_id, start, end)

    @Slot(int, result=str)
    def pause_session(self, task_id):
        return self._call(self.actions.pause_session, task_id)

    @Slot(int, result=str)
    def resume_session(self, task_id):
        return self._call(self.actions.resume_session, task_id)

    @Slot(int, result=str)
    def finish_paused_session(self, task_id):
        return self._call(self.actions.finish_paused_session, task_id)

    @Slot(str, int, bool, result=str)
    def delete_item(self, kind, item_id, confirmed):
        return self._call(self.actions.delete_item, kind, item_id, confirmed)

    @Slot(result=str)
    def list_categories(self):
        return self._call(self.actions.list_categories, key="categories")

    @Slot(int, result=str)
    def restore_category(self, category_id):
        return self._call(self.actions.restore_category, category_id)

    @Slot(result=str)
    def get_info(self):
        return self._call(lambda: {"version": __version__, "welcomeDismissed": self.actions.welcome_dismissed()}, key="info")

    @Slot(result=str)
    def dismiss_welcome(self):
        return self._call(self.actions.dismiss_welcome)

    @Slot(str, result=str)
    def choose_path(self, kind):
        if kind == "directory":
            path = QFileDialog.getExistingDirectory(self.dialog_parent, "Pasta de backups")
        else:
            path, _ = QFileDialog.getOpenFileName(self.dialog_parent, "Selecionar backup", "", "Backup taskMy (*.taskmy-backup)")
        return json.dumps({"ok": True, "path": path})

    @Slot(str, result=str)
    def export_data(self, format_name):
        if format_name not in ("json", "markdown"):
            return json.dumps({"ok": False, "error": {"code": "invalid_format", "message": "Formato inválido."}})
        suffix = "json" if format_name == "json" else "md"
        path, _ = QFileDialog.getSaveFileName(self.dialog_parent, "Exportar dados", f"taskmy-export.{suffix}", f"{suffix.upper()} (*.{suffix})")
        if not path:
            return json.dumps({"ok": True, "cancelled": True})
        return self._call(self.transfer.export, Path(path), format_name, key="path")

    @Slot(result=str)
    def preview_task_import(self):
        self._import_preview = None
        path, _ = QFileDialog.getOpenFileName(self.dialog_parent, "Importar tarefas Markdown", "", "Markdown (*.md *.markdown)")
        if not path:
            return json.dumps({"ok": True, "cancelled": True})
        def preview():
            self._import_preview = parse_task_markdown(Path(path).read_text(encoding="utf-8-sig"))
            return self._import_preview
        return self._call(preview, key="tasks")

    @Slot(bool, result=str)
    def import_tasks(self, confirmed):
        def commit_import():
            if confirmed is not True or self._import_preview is None:
                raise ValueError("Selecione o arquivo e confirme a prévia antes de importar.")
            count = self.transfer.import_tasks(self._import_preview)
            self._import_preview = None
            return count
        return self._call(commit_import, key="count")
