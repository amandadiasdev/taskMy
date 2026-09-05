import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.application.backup_use_cases import RunAutomaticBackup
from backend.domain.backup import BackupKind, BackupSettings
from backend.infrastructure.sqlite_backup import (
    SQLiteBackupSettingsRepository,
    TaskMyBackupStore,
)
from backend.infrastructure.sqlite_database import (
    LATEST_SCHEMA_VERSION,
    SQLiteDatabase,
)
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class AutomaticBackupIntegrationTests(unittest.TestCase):
    def test_due_backup_creates_a_valid_package_and_records_success(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            task_repository = SQLiteTaskRepository(database)
            task_repository.create("Preserve real task data")
            backup_directory = root / "backups"
            settings_repository = SQLiteBackupSettingsRepository(
                database,
                default_directory=backup_directory,
            )
            backup_store = TaskMyBackupStore(database)
            reference_time = datetime(
                2026,
                9,
                4,
                12,
                0,
                tzinfo=timezone.utc,
            )

            result = RunAutomaticBackup(
                settings_repository,
                backup_store,
            ).execute(reference_time)

            self.assertTrue(result.created)
            self.assertIsNotNone(result.backup)
            self.assertTrue(Path(result.backup.path).is_file())
            manifest = backup_store.validate(result.backup.path)
            self.assertEqual(manifest.format_version, 1)
            self.assertEqual(manifest.schema_version, LATEST_SCHEMA_VERSION)
            self.assertEqual(manifest.kind.value, "automatic")
            self.assertEqual(manifest.created_at, reference_time)
            self.assertEqual(
                settings_repository.get().last_automatic_backup_at,
                reference_time,
            )

    def test_backup_is_not_created_before_seven_days_have_passed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            SQLiteTaskRepository(database).create("Keep one weekly backup")
            backup_directory = root / "backups"
            settings_repository = SQLiteBackupSettingsRepository(
                database,
                default_directory=backup_directory,
            )
            use_case = RunAutomaticBackup(
                settings_repository,
                TaskMyBackupStore(database),
            )
            first_run = datetime(
                2026,
                9,
                4,
                12,
                0,
                tzinfo=timezone.utc,
            )
            use_case.execute(first_run)

            result = use_case.execute(first_run + timedelta(days=6, hours=23))

            self.assertFalse(result.created)
            self.assertIsNone(result.backup)
            self.assertEqual(
                settings_repository.get().last_automatic_backup_at,
                first_run,
            )
            self.assertEqual(
                len(list(backup_directory.glob("*.taskmy-backup"))),
                1,
            )

    def test_retention_keeps_eight_automatic_backups_and_all_manual_ones(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            SQLiteTaskRepository(database).create("Retain backup history")
            backup_directory = root / "backups"
            settings_repository = SQLiteBackupSettingsRepository(
                database,
                default_directory=backup_directory,
            )
            backup_store = TaskMyBackupStore(database)
            settings = settings_repository.get()
            first_run = datetime(
                2026,
                7,
                2,
                12,
                0,
                tzinfo=timezone.utc,
            )
            manual_backup = backup_store.create(
                directory=settings.directory,
                created_at=first_run - timedelta(days=1),
                installation_id=settings.installation_id,
                kind=BackupKind.MANUAL,
            )
            use_case = RunAutomaticBackup(settings_repository, backup_store)

            for week in range(9):
                use_case.execute(first_run + timedelta(days=7 * week))

            automatic_backups = list(
                backup_directory.glob("taskmy-automatic-*.taskmy-backup")
            )
            self.assertEqual(len(automatic_backups), 8)
            self.assertTrue(Path(manual_backup.path).is_file())

    def test_failed_backup_preserves_the_last_successful_date(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            SQLiteTaskRepository(database).create("Preserve prior backup state")
            valid_backup_directory = root / "backups"
            settings_repository = SQLiteBackupSettingsRepository(
                database,
                default_directory=valid_backup_directory,
            )
            original_settings = settings_repository.get()
            blocked_destination = root / "not-a-directory"
            blocked_destination.write_text("occupied", encoding="utf-8")
            last_success = datetime(
                2026,
                8,
                27,
                12,
                0,
                tzinfo=timezone.utc,
            )
            settings_repository.save(
                BackupSettings(
                    automatic_enabled=True,
                    directory=str(blocked_destination),
                    installation_id=original_settings.installation_id,
                    last_automatic_backup_at=last_success,
                )
            )

            result = RunAutomaticBackup(
                settings_repository,
                TaskMyBackupStore(database),
            ).execute(last_success + timedelta(days=8))

            self.assertFalse(result.created)
            self.assertIsNotNone(result.error)
            self.assertEqual(
                settings_repository.get().last_automatic_backup_at,
                last_success,
            )


if __name__ == "__main__":
    unittest.main()
