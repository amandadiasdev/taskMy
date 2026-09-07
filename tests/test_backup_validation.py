import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

from backend.application.backup_use_cases import RestoreBackup
from backend.domain.backup import BackupKind
from backend.infrastructure.sqlite_backup import (
    DATABASE_ARCHIVE_NAME,
    MANIFEST_ARCHIVE_NAME,
    InvalidBackupPackage,
    SQLiteBackupSettingsRepository,
    TaskMyBackupStore,
)
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository


class BackupValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.database = SQLiteDatabase(self.root / "current.sqlite3")
        self.tasks = SQLiteTaskRepository(self.database)
        self.task = self.tasks.create("Preserve current data")
        self.store = TaskMyBackupStore(self.database)
        self.settings = SQLiteBackupSettingsRepository(
            self.database, default_directory=self.root / "recovery",
        )
        self.backup = self.store.create(
            directory=str(self.root / "packages"),
            created_at=datetime(2026, 9, 6, 12, tzinfo=timezone.utc),
            installation_id="test-installation",
            kind=BackupKind.MANUAL,
        )

    def rewrite_package(self, *, sql: str = "", manifest_changes=None) -> str:
        with ZipFile(self.backup.path) as archive:
            manifest = json.loads(archive.read(MANIFEST_ARCHIVE_NAME))
            data = archive.read(DATABASE_ARCHIVE_NAME)
        candidate = self.root / "candidate.sqlite3"
        candidate.write_bytes(data)
        if sql:
            with closing(sqlite3.connect(candidate)) as connection, connection:
                connection.executescript(sql)
        data = candidate.read_bytes()
        manifest["database_sha256"] = hashlib.sha256(data).hexdigest()
        if manifest_changes is not None:
            manifest_changes(manifest)
        package = self.root / "invalid.taskmy-backup"
        with ZipFile(package, "w") as archive:
            archive.writestr(MANIFEST_ARCHIVE_NAME, json.dumps(manifest))
            archive.writestr(DATABASE_ARCHIVE_NAME, data)
        return str(package)

    def test_incomplete_schema_is_rejected_before_replacing_current_data(self) -> None:
        path = self.rewrite_package(
            sql="ALTER TABLE tasks RENAME COLUMN description TO damaged_description;",
        )
        with self.assertRaises(InvalidBackupPackage):
            RestoreBackup(self.settings, self.store).execute(path, confirmed=True)
        self.assertEqual(self.tasks.get(self.task.id).title, "Preserve current data")
        self.assertFalse((self.root / "recovery").exists())

    def test_orphaned_records_are_rejected(self) -> None:
        path = self.rewrite_package(
            sql="INSERT INTO subtasks (task_id, title) VALUES (9999, 'Orphan');",
        )
        with self.assertRaises(InvalidBackupPackage):
            self.store.validate(path)

    def test_required_settings_and_session_constraint_cannot_be_missing(self) -> None:
        for sql in [
            "DELETE FROM appearance_settings;",
            "DROP INDEX one_active_work_session;",
        ]:
            with self.subTest(sql=sql):
                path = self.rewrite_package(sql=sql)
                with self.assertRaises(InvalidBackupPackage):
                    self.store.validate(path)

    def test_missing_or_invalid_manifest_fields_are_rejected(self) -> None:
        mutations = [
            lambda manifest: manifest.pop("format_version"),
            lambda manifest: manifest.update(created_at=None),
            lambda manifest: manifest.update(created_at="2026-09-06T12:00:00"),
            lambda manifest: manifest.update(schema_version=True),
            lambda manifest: manifest.update(installation_id=""),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(case=index):
                path = self.rewrite_package(manifest_changes=mutate)
                with self.assertRaises(InvalidBackupPackage):
                    self.store.validate(path)

    def test_valid_legacy_backup_is_migrated_during_restoration(self) -> None:
        legacy = self.root / "legacy.sqlite3"
        with closing(sqlite3.connect(legacy)) as connection, connection:
            connection.execute(
                "CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, "
                "applied_at TEXT NOT NULL)"
            )
            SQLiteDatabase._apply_schema_v1(connection)
            connection.execute(
                "INSERT INTO tasks (title, status, created_at) "
                "VALUES ('Legacy task', 'not_started', '2026-09-01T12:00:00Z')"
            )
        with ZipFile(self.backup.path) as archive:
            manifest = json.loads(archive.read(MANIFEST_ARCHIVE_NAME))
        data = legacy.read_bytes()
        manifest.update(schema_version=1, database_sha256=hashlib.sha256(data).hexdigest())
        path = self.root / "legacy.taskmy-backup"
        with ZipFile(path, "w") as archive:
            archive.writestr(MANIFEST_ARCHIVE_NAME, json.dumps(manifest))
            archive.writestr(DATABASE_ARCHIVE_NAME, data)

        RestoreBackup(self.settings, self.store).execute(str(path), confirmed=True)

        task = self.tasks.get(1)
        self.assertEqual(task.title, "Legacy task")
        self.assertIsNone(task.description)
        self.assertIsNone(task.trashed_at)
