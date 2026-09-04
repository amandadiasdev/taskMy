import json
import tempfile
import unittest
from pathlib import Path

from taskmy.application.backup_use_cases import (
    CreateManualBackup,
    GetBackupSettings,
    UpdateBackupSettings,
)
from taskmy.infrastructure.sqlite_backup import (
    SQLiteBackupSettingsRepository,
    TaskMyBackupStore,
)
from taskmy.infrastructure.sqlite_database import SQLiteDatabase
from taskmy.presentation.backup_bridge import BackupBridge


class BackupBridgeIntegrationTests(unittest.TestCase):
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
