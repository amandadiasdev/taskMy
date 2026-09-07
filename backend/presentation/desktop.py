from __future__ import annotations

import sys

from PySide6.QtCore import QUrl
from PySide6.QtGui import QIcon
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow

from backend import __version__
from backend.application.appearance_use_cases import (
    GetAppearanceSettings,
    UpdateAppearanceTheme,
)
from backend.application.backup_use_cases import (
    CreateManualBackup,
    GetBackupSettings,
    RestoreBackup,
    RunAutomaticBackup,
    UpdateBackupSettings,
    ValidateBackup,
)
from backend.application.dashboard_use_cases import GetDashboard
from backend.application.gift_use_cases import GiftLists
from backend.infrastructure.sqlite_gift_repository import SQLiteGiftRepository
from backend.presentation.gift_bridge import GiftBridge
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
from backend.application.search_use_cases import (
    GlobalSearch,
    NoteSearchSource,
    TaskSearchSource,
)
from backend.application.task_use_cases import (
    AddSubtask,
    AssignTaskCategory,
    ArchiveCategory,
    CreateCategory,
    CreateTask,
    ListCategories,
    ListWeekTasks,
    PlanTask,
    SetDueDate,
    StartWorkSession,
    StopWorkSession,
    ToggleTaskCompletion,
    ToggleSubtask,
    UpdateCategory,
    UpdateTaskDetails,
)
from backend.application.trash_use_cases import (
    ListTrash,
    MoveNoteToTrash,
    MoveTaskToTrash,
    RestoreNoteFromTrash,
    RestoreTaskFromTrash,
)
from backend.infrastructure.sqlite_database import (
    SQLiteDatabase,
    default_database_path,
)
from backend.infrastructure.sqlite_appearance_settings_repository import (
    SQLiteAppearanceSettingsRepository,
)
from backend.infrastructure.sqlite_backup import (
    SQLiteBackupSettingsRepository,
    TaskMyBackupStore,
    default_backup_directory,
)
from backend.infrastructure.markdown_note_file_gateway import (
    MarkdownNoteFileGateway,
)
from backend.infrastructure.sqlite_note_repository import SQLiteNoteRepository
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.appearance_bridge import AppearanceBridge
from backend.presentation.backup_bridge import BackupBridge
from backend.presentation.backup_scheduler import AutomaticBackupScheduler
from backend.presentation.bridge import TaskBridge
from backend.application.workspace_use_cases import WorkspaceActions
from backend.application.data_transfer import DataTransfer
from backend.infrastructure.sqlite_data_transfer import SQLiteDataTransferRepository
from backend.presentation.workspace_bridge import WorkspaceBridge
from backend.presentation.dashboard_bridge import DashboardBridge
from backend.presentation.note_bridge import NoteBridge
from backend.presentation.resources import DesktopResources
from backend.presentation.search_bridge import SearchBridge
from backend.presentation.trash_bridge import TrashBridge


def main(argv: list[str] | None = None) -> int:
    resources = DesktopResources.from_module_file(__file__)
    application = QApplication(argv or sys.argv)
    application.setApplicationName("taskMy")
    application.setApplicationVersion(__version__)
    application.setDesktopFileName("taskmy")

    database = SQLiteDatabase(default_database_path())
    repository = SQLiteTaskRepository(database)
    note_repository = SQLiteNoteRepository(database)
    gift_bridge = GiftBridge(GiftLists(SQLiteGiftRepository(database)))
    note_file_gateway = MarkdownNoteFileGateway()
    backup_settings_repository = SQLiteBackupSettingsRepository(
        database,
        default_directory=default_backup_directory(),
    )
    appearance_settings_repository = SQLiteAppearanceSettingsRepository(database)
    backup_store = TaskMyBackupStore(database)
    run_automatic_backup = RunAutomaticBackup(
        backup_settings_repository,
        backup_store,
    )
    window = QMainWindow()
    window.setWindowTitle("taskMy")
    window.setMinimumSize(960, 640)
    window.resize(1280, 820)
    gift_bridge.dialog_parent = window
    bridge = TaskBridge(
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
    note_bridge = NoteBridge(
        create_note=CreateNote(note_repository, repository, repository),
        list_notes=ListNotes(note_repository),
        update_note=UpdateNote(note_repository, repository, repository),
        toggle_note_pinned=ToggleNotePinned(note_repository),
        archive_note=ArchiveNote(note_repository),
        restore_note=RestoreNote(note_repository),
        search_notes=SearchNotes(note_repository),
        import_note_file=ImportNoteFile(note_repository, note_file_gateway),
        export_note_file=ExportNoteFile(note_repository, note_file_gateway),
        dialog_parent=window,
    )
    search_bridge = SearchBridge(
        GlobalSearch(
            (
                TaskSearchSource(repository),
                NoteSearchSource(note_repository),
            )
        )
    )
    dashboard_bridge = DashboardBridge(GetDashboard(repository, SQLiteGiftRepository(database)))
    trash_bridge = TrashBridge(
        list_trash=ListTrash(repository, note_repository),
        move_task_to_trash=MoveTaskToTrash(repository),
        move_note_to_trash=MoveNoteToTrash(note_repository),
        restore_task_from_trash=RestoreTaskFromTrash(repository),
        restore_note_from_trash=RestoreNoteFromTrash(note_repository),
    )
    backup_bridge = BackupBridge(
        get_settings=GetBackupSettings(backup_settings_repository),
        update_settings=UpdateBackupSettings(backup_settings_repository),
        create_manual_backup=CreateManualBackup(
            backup_settings_repository,
            backup_store,
        ),
        validate_backup=ValidateBackup(backup_store),
        restore_backup=RestoreBackup(
            backup_settings_repository,
            backup_store,
        ),
    )
    appearance_bridge = AppearanceBridge(
        get_settings=GetAppearanceSettings(appearance_settings_repository),
        update_theme=UpdateAppearanceTheme(appearance_settings_repository),
    )

    page = QWebEngineView()
    channel = QWebChannel(page.page())
    workspace_bridge = WorkspaceBridge(WorkspaceActions(repository), DataTransfer(SQLiteDataTransferRepository(database)), dialog_parent=window)
    channel.registerObject("taskMyWorkspaceBridge", workspace_bridge)
    channel.registerObject("taskMyBridge", bridge)
    channel.registerObject("taskMyNoteBridge", note_bridge)
    channel.registerObject("taskMyGiftBridge", gift_bridge)
    channel.registerObject("taskMySearchBridge", search_bridge)
    channel.registerObject("taskMyDashboardBridge", dashboard_bridge)
    channel.registerObject("taskMyTrashBridge", trash_bridge)
    channel.registerObject("taskMyBackupBridge", backup_bridge)
    channel.registerObject("taskMyAppearanceBridge", appearance_bridge)
    page.page().setWebChannel(channel)

    index_path = resources.frontend_index
    if not index_path.exists():
        raise FileNotFoundError(
            f"Frontend build not found: {index_path}. Run npm run build in frontend."
        )
    page.load(QUrl.fromLocalFile(str(index_path)))

    logo_path = resources.application_icon
    if logo_path.exists():
        window.setWindowIcon(QIcon(str(logo_path)))
    window.setCentralWidget(page)
    window.show()

    backup_scheduler = AutomaticBackupScheduler(
        run_automatic_backup,
        application,
    )
    backup_scheduler.start()

    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
