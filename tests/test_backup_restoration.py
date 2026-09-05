import hashlib
import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from backend.application.backup_use_cases import (
    CreateManualBackup,
    RestorationConfirmationRequired,
    RestoreBackup,
    ValidateBackup,
)
from backend.infrastructure.sqlite_backup import (
    DATABASE_ARCHIVE_NAME,
    MANIFEST_ARCHIVE_NAME,
    InvalidBackupPackage,
    SQLiteBackupSettingsRepository,
    TaskMyBackupStore,
)
from backend.infrastructure.sqlite_database import (
    LATEST_SCHEMA_VERSION,
    SQLiteDatabase,
)
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class BackupRestorationIntegrationTests(unittest.TestCase):
    def test_invalid_manifest_is_reported_as_an_invalid_backup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            SQLiteTaskRepository(database).create("Task in backup")
            settings = SQLiteBackupSettingsRepository(
                database,
                default_directory=root / "backups",
            )
            backup_store = TaskMyBackupStore(database)
            backup = CreateManualBackup(
                settings,
                backup_store,
            ).execute()
            with ZipFile(backup.path) as archive:
                manifest = json.loads(
                    archive.read(MANIFEST_ARCHIVE_NAME).decode("utf-8")
                )
                database_bytes = archive.read(DATABASE_ARCHIVE_NAME)
            manifest["kind"] = "unknown"
            invalid_backup = root / "invalid-manifest.taskmy-backup"
            with ZipFile(invalid_backup, "w", ZIP_DEFLATED) as archive:
                archive.writestr(
                    MANIFEST_ARCHIVE_NAME,
                    json.dumps(manifest),
                )
                archive.writestr(DATABASE_ARCHIVE_NAME, database_bytes)

            with self.assertRaises(InvalidBackupPackage):
                ValidateBackup(backup_store).execute(str(invalid_backup))

    def test_validation_returns_manifest_without_changing_the_database(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            SQLiteTaskRepository(database).create("Task in valid backup")
            settings = SQLiteBackupSettingsRepository(
                database,
                default_directory=root / "backups",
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
            backup = CreateManualBackup(
                settings,
                backup_store,
            ).execute(reference_time)

            manifest = ValidateBackup(backup_store).execute(backup.path)

            self.assertEqual(manifest.created_at, reference_time)
            self.assertEqual(manifest.kind.value, "manual")
            self.assertEqual(manifest.schema_version, LATEST_SCHEMA_VERSION)

    def test_unconfirmed_restoration_preserves_the_current_database(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_database = SQLiteDatabase(root / "source.sqlite3")
            SQLiteTaskRepository(source_database).create("Source task")
            source_settings = SQLiteBackupSettingsRepository(
                source_database,
                default_directory=root / "source-backups",
            )
            source_backup = CreateManualBackup(
                source_settings,
                TaskMyBackupStore(source_database),
            ).execute(datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc))

            target_database = SQLiteDatabase(root / "target.sqlite3")
            target_tasks = SQLiteTaskRepository(target_database)
            target_task = target_tasks.create("Current target task")
            target_backup_directory = root / "target-backups"
            target_settings = SQLiteBackupSettingsRepository(
                target_database,
                default_directory=target_backup_directory,
            )
            restore_backup = RestoreBackup(
                target_settings,
                TaskMyBackupStore(target_database),
            )

            with self.assertRaises(RestorationConfirmationRequired):
                restore_backup.execute(
                    source_backup.path,
                    confirmed=False,
                    reference_time=datetime(
                        2026,
                        9,
                        4,
                        13,
                        0,
                        tzinfo=timezone.utc,
                    ),
                )

            preserved_task = target_tasks.get(target_task.id)
            self.assertIsNotNone(preserved_task)
            self.assertEqual(preserved_task.title, "Current target task")
            self.assertFalse(target_backup_directory.exists())

    def test_confirmed_restoration_replaces_data_and_preserves_recovery(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_database = SQLiteDatabase(root / "source.sqlite3")
            source_tasks = SQLiteTaskRepository(source_database)
            source_task = source_tasks.create("Task from the backup")
            source_settings = SQLiteBackupSettingsRepository(
                source_database,
                default_directory=root / "source-backups",
            )
            source_backup = CreateManualBackup(
                source_settings,
                TaskMyBackupStore(source_database),
            ).execute(datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc))

            target_database = SQLiteDatabase(root / "target.sqlite3")
            target_tasks = SQLiteTaskRepository(target_database)
            target_task = target_tasks.create("Task before restoration")
            target_backup_directory = root / "target-backups"
            target_settings = SQLiteBackupSettingsRepository(
                target_database,
                default_directory=target_backup_directory,
            )
            original_target_settings = target_settings.get()

            result = RestoreBackup(
                target_settings,
                TaskMyBackupStore(target_database),
            ).execute(
                source_backup.path,
                confirmed=True,
                reference_time=datetime(
                    2026,
                    9,
                    4,
                    13,
                    0,
                    tzinfo=timezone.utc,
                ),
            )

            restored_task = target_tasks.get(source_task.id)
            self.assertIsNotNone(restored_task)
            self.assertEqual(restored_task.title, "Task from the backup")
            restored_settings = target_settings.get()
            self.assertEqual(
                restored_settings.directory,
                original_target_settings.directory,
            )
            self.assertEqual(
                restored_settings.installation_id,
                original_target_settings.installation_id,
            )
            self.assertEqual(result.recovery_backup.kind.value, "recovery")
            self.assertTrue(Path(result.recovery_backup.path).is_file())

            recovered_database = SQLiteDatabase(root / "recovered.sqlite3")
            TaskMyBackupStore(recovered_database).restore(
                result.recovery_backup.path
            )
            recovered_task = SQLiteTaskRepository(recovered_database).get(
                target_task.id
            )
            self.assertIsNotNone(recovered_task)
            self.assertEqual(recovered_task.title, "Task before restoration")

    def test_corrupted_backup_is_rejected_without_changing_current_data(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = SQLiteDatabase(root / "taskmy.sqlite3")
            tasks = SQLiteTaskRepository(database)
            current_task = tasks.create("Keep current data")
            backup_directory = root / "backups"
            settings = SQLiteBackupSettingsRepository(
                database,
                default_directory=backup_directory,
            )
            corrupted_backup = root / "corrupted.taskmy-backup"
            corrupted_backup.write_bytes(b"not a taskMy backup")

            with self.assertRaises(ValueError):
                RestoreBackup(
                    settings,
                    TaskMyBackupStore(database),
                ).execute(
                    str(corrupted_backup),
                    confirmed=True,
                    reference_time=datetime(
                        2026,
                        9,
                        4,
                        14,
                        0,
                        tzinfo=timezone.utc,
                    ),
                )

            preserved_task = tasks.get(current_task.id)
            self.assertIsNotNone(preserved_task)
            self.assertEqual(preserved_task.title, "Keep current data")
            self.assertFalse(backup_directory.exists())

    def test_newer_backup_is_rejected_before_recovery_is_created(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_database = SQLiteDatabase(root / "source.sqlite3")
            SQLiteTaskRepository(source_database).create("Future data")
            source_settings = SQLiteBackupSettingsRepository(
                source_database,
                default_directory=root / "source-backups",
            )
            source_backup = CreateManualBackup(
                source_settings,
                TaskMyBackupStore(source_database),
            ).execute(datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc))
            unsupported_database = root / "future.sqlite3"
            with ZipFile(source_backup.path) as archive:
                manifest = json.loads(
                    archive.read(MANIFEST_ARCHIVE_NAME).decode("utf-8")
                )
                unsupported_database.write_bytes(
                    archive.read(DATABASE_ARCHIVE_NAME)
                )
            with sqlite3.connect(unsupported_database) as connection:
                connection.execute(
                    "INSERT INTO schema_migrations (version, applied_at) "
                    "VALUES (?, ?)",
                    (LATEST_SCHEMA_VERSION + 1, "2026-09-04T12:30:00+00:00"),
                )
            manifest["schema_version"] = LATEST_SCHEMA_VERSION + 1
            manifest["database_sha256"] = hashlib.sha256(
                unsupported_database.read_bytes()
            ).hexdigest()
            unsupported_backup = root / "future.taskmy-backup"
            with ZipFile(unsupported_backup, "w", ZIP_DEFLATED) as archive:
                archive.writestr(
                    MANIFEST_ARCHIVE_NAME,
                    json.dumps(manifest),
                )
                archive.write(unsupported_database, DATABASE_ARCHIVE_NAME)

            target_database = SQLiteDatabase(root / "target.sqlite3")
            target_tasks = SQLiteTaskRepository(target_database)
            current_task = target_tasks.create("Current compatible data")
            target_backup_directory = root / "target-backups"
            target_settings = SQLiteBackupSettingsRepository(
                target_database,
                default_directory=target_backup_directory,
            )

            with self.assertRaises(InvalidBackupPackage):
                RestoreBackup(
                    target_settings,
                    TaskMyBackupStore(target_database),
                ).execute(
                    str(unsupported_backup),
                    confirmed=True,
                    reference_time=datetime(
                        2026,
                        9,
                        4,
                        14,
                        0,
                        tzinfo=timezone.utc,
                    ),
                )

            preserved_task = target_tasks.get(current_task.id)
            self.assertIsNotNone(preserved_task)
            self.assertEqual(preserved_task.title, "Current compatible data")
            self.assertFalse(target_backup_directory.exists())

    def test_backup_without_operational_tables_is_rejected_before_recovery(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            incomplete_database = root / "incomplete.sqlite3"
            with sqlite3.connect(incomplete_database) as connection:
                connection.execute(
                    "CREATE TABLE schema_migrations ("
                    "version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
                )
                connection.execute(
                    "INSERT INTO schema_migrations (version, applied_at) "
                    "VALUES (?, ?)",
                    (LATEST_SCHEMA_VERSION, "2026-09-04T15:00:00+00:00"),
                )
            manifest = {
                "format_version": 1,
                "application_version": "0.1.0",
                "schema_version": LATEST_SCHEMA_VERSION,
                "created_at": "2026-09-04T15:00:00+00:00",
                "installation_id": "incomplete-source",
                "kind": "manual",
                "database_sha256": hashlib.sha256(
                    incomplete_database.read_bytes()
                ).hexdigest(),
            }
            incomplete_backup = root / "incomplete.taskmy-backup"
            with ZipFile(incomplete_backup, "w", ZIP_DEFLATED) as archive:
                archive.writestr(
                    MANIFEST_ARCHIVE_NAME,
                    json.dumps(manifest),
                )
                archive.write(incomplete_database, DATABASE_ARCHIVE_NAME)

            target_database = SQLiteDatabase(root / "target.sqlite3")
            target_tasks = SQLiteTaskRepository(target_database)
            current_task = target_tasks.create("Preserve complete database")
            target_backup_directory = root / "target-backups"
            target_settings = SQLiteBackupSettingsRepository(
                target_database,
                default_directory=target_backup_directory,
            )

            with self.assertRaises(InvalidBackupPackage):
                RestoreBackup(
                    target_settings,
                    TaskMyBackupStore(target_database),
                ).execute(
                    str(incomplete_backup),
                    confirmed=True,
                )

            preserved_task = target_tasks.get(current_task.id)
            self.assertIsNotNone(preserved_task)
            self.assertEqual(preserved_task.title, "Preserve complete database")
            self.assertFalse(target_backup_directory.exists())


if __name__ == "__main__":
    unittest.main()
