import json
import tempfile
import unittest
from pathlib import Path

from backend.application.backup_use_cases import (
    CreateManualBackup,
    GetBackupSettings,
    RestoreBackup,
    UpdateBackupSettings,
    ValidateBackup,
)
from backend.infrastructure.sqlite_backup import (
    SQLiteBackupSettingsRepository,
    TaskMyBackupStore,
)
from backend.infrastructure.sqlite_database import (
    LATEST_SCHEMA_VERSION,
    SQLiteDatabase,
)
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.backup_bridge import BackupBridge


class BackupBridgeIntegrationTests(unittest.TestCase):
    def test_bridge_explains_an_invalid_backup_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            settings = SQLiteBackupSettingsRepository(
                database,
                default_directory=root / "backups",
            )
            backup_store = TaskMyBackupStore(database)
            bridge = BackupBridge(
                get_settings=GetBackupSettings(settings),
                update_settings=UpdateBackupSettings(settings),
                create_manual_backup=CreateManualBackup(
                    settings,
                    backup_store,
                ),
                validate_backup=ValidateBackup(backup_store),
                restore_backup=RestoreBackup(settings, backup_store),
            )

            response = json.loads(
                bridge.validate_backup(str(root / "missing.taskmy-backup"))
            )

            self.assertFalse(response["ok"])
            self.assertEqual(response["error"]["code"], "invalid_backup")

    def test_bridge_validates_confirms_and_restores_a_real_backup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_database = SQLiteDatabase(root / "source.sqlite3")
            source_tasks = SQLiteTaskRepository(source_database)
            source_task = source_tasks.create("Task from selected backup")
            source_settings = SQLiteBackupSettingsRepository(
                source_database,
                default_directory=root / "source-backups",
            )
            source_backup = CreateManualBackup(
                source_settings,
                TaskMyBackupStore(source_database),
            ).execute()

            target_database = SQLiteDatabase(root / "target.sqlite3")
            target_tasks = SQLiteTaskRepository(target_database)
            current_task = target_tasks.create("Current local task")
            target_settings = SQLiteBackupSettingsRepository(
                target_database,
                default_directory=root / "target-backups",
            )
            target_store = TaskMyBackupStore(target_database)
            bridge = BackupBridge(
                get_settings=GetBackupSettings(target_settings),
                update_settings=UpdateBackupSettings(target_settings),
                create_manual_backup=CreateManualBackup(
                    target_settings,
                    target_store,
                ),
                validate_backup=ValidateBackup(target_store),
                restore_backup=RestoreBackup(target_settings, target_store),
            )

            preview = json.loads(bridge.validate_backup(source_backup.path))
            unconfirmed = json.loads(
                bridge.restore_backup(source_backup.path, False)
            )

            self.assertTrue(preview["ok"])
            self.assertEqual(preview["manifest"]["kind"], "manual")
            self.assertEqual(
                preview["manifest"]["schemaVersion"],
                LATEST_SCHEMA_VERSION,
            )
            self.assertFalse(unconfirmed["ok"])
            self.assertEqual(
                unconfirmed["error"]["code"],
                "restoration_confirmation_required",
            )
            self.assertEqual(
                target_tasks.get(current_task.id).title,
                "Current local task",
            )

            restored = json.loads(
                bridge.restore_backup(source_backup.path, True)
            )

            self.assertTrue(restored["ok"])
            self.assertTrue(
                Path(restored["restoration"]["recoveryBackup"]["path"])
                .is_file()
            )
            self.assertEqual(
                target_tasks.get(source_task.id).title,
                "Task from selected backup",
            )
    def test_bridge_updates_and_returns_persisted_settings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            default_directory = root / "default-backups"
            repository = SQLiteBackupSettingsRepository(
                database,
                default_directory=default_directory,
            )
            bridge = BackupBridge(
                get_settings=GetBackupSettings(repository),
                update_settings=UpdateBackupSettings(repository),
                create_manual_backup=CreateManualBackup(
                    repository,
                    TaskMyBackupStore(database),
                ),
                validate_backup=ValidateBackup(TaskMyBackupStore(database)),
                restore_backup=RestoreBackup(
                    repository,
                    TaskMyBackupStore(database),
                ),
            )
            selected_directory = root / "external-backups"

            updated = json.loads(
                bridge.update_settings(False, str(selected_directory))
            )
            reopened_repository = SQLiteBackupSettingsRepository(
                database,
                default_directory=default_directory,
            )
            restored = reopened_repository.get()
            loaded = json.loads(bridge.get_settings())

            self.assertTrue(updated["ok"])
            self.assertFalse(updated["settings"]["automaticEnabled"])
            self.assertEqual(
                updated["settings"]["directory"],
                str(selected_directory),
            )
            self.assertFalse(restored.automatic_enabled)
            self.assertEqual(restored.directory, str(selected_directory))
            self.assertEqual(loaded["settings"], updated["settings"])

    def test_bridge_creates_a_real_manual_backup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            backup_directory = root / "backups"
            repository = SQLiteBackupSettingsRepository(
                database,
                default_directory=backup_directory,
            )
            backup_store = TaskMyBackupStore(database)
            bridge = BackupBridge(
                get_settings=GetBackupSettings(repository),
                update_settings=UpdateBackupSettings(repository),
                create_manual_backup=CreateManualBackup(
                    repository,
                    backup_store,
                ),
                validate_backup=ValidateBackup(backup_store),
                restore_backup=RestoreBackup(repository, backup_store),
            )

            response = json.loads(bridge.create_backup_now())

            self.assertTrue(response["ok"])
            backup_path = Path(response["backup"]["path"])
            self.assertTrue(backup_path.is_file())
            manifest = backup_store.validate(str(backup_path))
            self.assertEqual(manifest.kind.value, "manual")
            self.assertIsNone(repository.get().last_automatic_backup_at)


if __name__ == "__main__":
    unittest.main()
