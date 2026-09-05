from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

from backend import __version__
from backend.application.ports import BackupStoreError
from backend.domain.backup import (
    BackupFile,
    BackupKind,
    BackupManifest,
    BackupSettings,
)
from backend.infrastructure.sqlite_database import (
    LATEST_SCHEMA_VERSION,
    SQLiteDatabase,
    default_database_path,
)


BACKUP_FORMAT_VERSION = 1
DATABASE_ARCHIVE_NAME = "database.sqlite3"
MANIFEST_ARCHIVE_NAME = "manifest.json"


def default_backup_directory() -> Path:
    return default_database_path().parent / "backups"


class InvalidBackupPackage(BackupStoreError, ValueError):
    """Raised when a backup package cannot be safely validated."""


def _parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class SQLiteBackupSettingsRepository:
    def __init__(
        self,
        database: SQLiteDatabase,
        *,
        default_directory: Path,
    ) -> None:
        self._database = database
        self._default_directory = default_directory
        self._database.initialize()

    def get(self) -> BackupSettings:
        with self._database.connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO backup_settings (
                    id,
                    automatic_enabled,
                    directory,
                    installation_id
                )
                VALUES (1, 1, ?, ?)
                """,
                (str(self._default_directory), str(uuid.uuid4())),
            )
            row = connection.execute(
                "SELECT * FROM backup_settings WHERE id = 1"
            ).fetchone()

        return BackupSettings(
            automatic_enabled=bool(row["automatic_enabled"]),
            directory=row["directory"],
            installation_id=row["installation_id"],
            last_automatic_backup_at=(
                _parse_datetime(row["last_automatic_backup_at"])
                if row["last_automatic_backup_at"]
                else None
            ),
        )

    def save(self, settings: BackupSettings) -> BackupSettings:
        with self._database.connect() as connection:
            connection.execute(
                """
                UPDATE backup_settings
                SET
                    automatic_enabled = ?,
                    directory = ?,
                    installation_id = ?,
                    last_automatic_backup_at = ?
                WHERE id = 1
                """,
                (
                    int(settings.automatic_enabled),
                    settings.directory,
                    settings.installation_id,
                    (
                        settings.last_automatic_backup_at.isoformat()
                        if settings.last_automatic_backup_at
                        else None
                    ),
                ),
            )
        return settings


class TaskMyBackupStore:
    def __init__(self, database: SQLiteDatabase) -> None:
        self._database = database
        self._database.initialize()

    def create(
        self,
        *,
        directory: str,
        created_at: datetime,
        installation_id: str,
        kind: BackupKind,
        retention_count: int | None = None,
    ) -> BackupFile:
        try:
            return self._create(
                directory=directory,
                created_at=created_at,
                installation_id=installation_id,
                kind=kind,
                retention_count=retention_count,
            )
        except BackupStoreError:
            raise
        except (OSError, sqlite3.Error, BadZipFile) as error:
            raise BackupStoreError(
                "The backup package could not be created."
            ) from error

    def _create(
        self,
        *,
        directory: str,
        created_at: datetime,
        installation_id: str,
        kind: BackupKind,
        retention_count: int | None,
    ) -> BackupFile:
        destination_directory = Path(directory).expanduser()
        destination_directory.mkdir(parents=True, exist_ok=True)
        timestamp = created_at.strftime("%Y%m%dT%H%M%S%fZ")
        destination = destination_directory / (
            f"taskmy-{kind.value}-{timestamp}.taskmy-backup"
        )

        with tempfile.TemporaryDirectory(
            prefix=".taskmy-backup-",
            dir=destination_directory,
        ) as temporary_directory:
            temporary_root = Path(temporary_directory)
            snapshot_path = temporary_root / DATABASE_ARCHIVE_NAME
            package_path = temporary_root / "package.tmp"
            self._create_database_snapshot(snapshot_path)
            schema_version = self._read_schema_version(snapshot_path)
            manifest = {
                "format_version": BACKUP_FORMAT_VERSION,
                "application_version": __version__,
                "schema_version": schema_version,
                "created_at": created_at.isoformat(),
                "installation_id": installation_id,
                "kind": kind.value,
                "database_sha256": _sha256(snapshot_path),
            }
            with ZipFile(package_path, "w", ZIP_DEFLATED) as archive:
                archive.writestr(
                    MANIFEST_ARCHIVE_NAME,
                    json.dumps(manifest, indent=2, sort_keys=True),
                )
                archive.write(snapshot_path, DATABASE_ARCHIVE_NAME)

            self.validate(str(package_path))
            os.replace(package_path, destination)

        if kind is BackupKind.AUTOMATIC and retention_count is not None:
            self._apply_automatic_retention(
                destination_directory,
                retention_count,
            )

        return BackupFile(
            path=str(destination),
            created_at=created_at,
            kind=kind,
        )

    def validate(self, path: str) -> BackupManifest:
        try:
            with ZipFile(path) as archive:
                names = set(archive.namelist())
                required_names = {
                    MANIFEST_ARCHIVE_NAME,
                    DATABASE_ARCHIVE_NAME,
                }
                if not required_names.issubset(names):
                    raise InvalidBackupPackage(
                        "The backup package is incomplete."
                    )
                manifest_data = json.loads(
                    archive.read(MANIFEST_ARCHIVE_NAME).decode("utf-8")
                )
                with tempfile.TemporaryDirectory(
                    prefix="taskmy-backup-validation-"
                ) as temporary_directory:
                    database_path = Path(temporary_directory) / DATABASE_ARCHIVE_NAME
                    with archive.open(DATABASE_ARCHIVE_NAME) as source:
                        with database_path.open("wb") as destination:
                            shutil.copyfileobj(source, destination)
                    if _sha256(database_path) != manifest_data["database_sha256"]:
                        raise InvalidBackupPackage(
                            "The backup database checksum is invalid."
                        )
                    schema_version = self._read_schema_version(database_path)
                    self._validate_required_tables(
                        database_path,
                        schema_version,
                    )
        except (
            BadZipFile,
            KeyError,
            OSError,
            TypeError,
            ValueError,
            json.JSONDecodeError,
            sqlite3.DatabaseError,
        ) as error:
            if isinstance(error, InvalidBackupPackage):
                raise
            raise InvalidBackupPackage(
                "The backup package could not be validated."
            ) from error

        if manifest_data["format_version"] != BACKUP_FORMAT_VERSION:
            raise InvalidBackupPackage("The backup format is not supported.")
        if schema_version != manifest_data["schema_version"]:
            raise InvalidBackupPackage(
                "The backup schema metadata does not match its database."
            )
        if schema_version > LATEST_SCHEMA_VERSION:
            raise InvalidBackupPackage(
                "The backup database is newer than this application."
            )
        try:
            return BackupManifest(
                format_version=manifest_data["format_version"],
                application_version=manifest_data["application_version"],
                schema_version=manifest_data["schema_version"],
                created_at=_parse_datetime(manifest_data["created_at"]),
                installation_id=manifest_data["installation_id"],
                kind=BackupKind(manifest_data["kind"]),
                database_sha256=manifest_data["database_sha256"],
            )
        except (KeyError, TypeError, ValueError) as error:
            raise InvalidBackupPackage(
                "The backup manifest is invalid."
            ) from error

    def restore(self, path: str) -> BackupManifest:
        try:
            return self._restore(path)
        except BackupStoreError:
            raise
        except (OSError, sqlite3.Error, BadZipFile) as error:
            raise BackupStoreError(
                "The backup database could not be restored."
            ) from error

    def _restore(self, path: str) -> BackupManifest:
        manifest = self.validate(path)
        database_path = self._database.path
        database_path.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(
            prefix=".taskmy-restore-",
            dir=database_path.parent,
        ) as temporary_directory:
            temporary_root = Path(temporary_directory)
            candidate_path = temporary_root / "candidate.sqlite3"
            rollback_path = temporary_root / "rollback.sqlite3"
            with ZipFile(path) as archive:
                with archive.open(DATABASE_ARCHIVE_NAME) as source:
                    with candidate_path.open("wb") as destination:
                        shutil.copyfileobj(source, destination)
            self._read_schema_version(candidate_path)
            self._create_database_snapshot(rollback_path)
            os.replace(candidate_path, database_path)
            try:
                self._database.initialize()
                restored_schema_version = self._read_schema_version(
                    database_path
                )
                if restored_schema_version != LATEST_SCHEMA_VERSION:
                    raise InvalidBackupPackage(
                        "The restored database schema is not supported."
                    )
                self._validate_required_tables(
                    database_path,
                    restored_schema_version,
                )
            except Exception:
                os.replace(rollback_path, database_path)
                self._database.initialize()
                raise

        return manifest

    def _create_database_snapshot(self, destination: Path) -> None:
        with self._database.connect() as source:
            with sqlite3.connect(destination) as target:
                source.backup(target)

    @staticmethod
    def _apply_automatic_retention(
        directory: Path,
        retention_count: int,
    ) -> None:
        automatic_backups = sorted(
            directory.glob("taskmy-automatic-*.taskmy-backup")
        )
        for expired_backup in automatic_backups[:-retention_count]:
            expired_backup.unlink()

    @staticmethod
    def _read_schema_version(path: Path) -> int:
        with sqlite3.connect(path) as connection:
            check = connection.execute("PRAGMA quick_check").fetchone()[0]
            if check != "ok":
                raise InvalidBackupPackage(
                    "The backup database failed its integrity check."
                )
            row = connection.execute(
                "SELECT COALESCE(MAX(version), 0) FROM schema_migrations"
            ).fetchone()
        return int(row[0])

    @staticmethod
    def _validate_required_tables(path: Path, schema_version: int) -> None:
        required_tables = {
            "schema_migrations",
            "tasks",
            "subtasks",
        }
        if schema_version >= 3:
            required_tables.add("work_sessions")
        if schema_version >= 4:
            required_tables.add("categories")
        if schema_version >= 5:
            required_tables.add("notes")
        if schema_version >= 9:
            required_tables.add("backup_settings")
        if schema_version >= 11:
            required_tables.add("appearance_settings")

        with sqlite3.connect(path) as connection:
            rows = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        existing_tables = {row[0] for row in rows}
        if not required_tables.issubset(existing_tables):
            raise InvalidBackupPackage(
                "The backup database is missing required taskMy data."
            )


__all__ = [
    "InvalidBackupPackage",
    "SQLiteBackupSettingsRepository",
    "TaskMyBackupStore",
    "default_backup_directory",
]
