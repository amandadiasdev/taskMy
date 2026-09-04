from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

from taskmy.application.ports import (
    BackupSettingsRepository,
    BackupStore,
    BackupStoreError,
)
from taskmy.domain.backup import BackupFile, BackupKind, BackupSettings


AUTOMATIC_BACKUP_INTERVAL = timedelta(days=7)
AUTOMATIC_BACKUP_RETENTION = 8


class BackupDirectoryRequired(ValueError):
    """Raised when the backup directory is empty."""


class GetBackupSettings:
    def __init__(self, repository: BackupSettingsRepository) -> None:
        self._repository = repository

    def execute(self) -> BackupSettings:
        return self._repository.get()


class UpdateBackupSettings:
    def __init__(self, repository: BackupSettingsRepository) -> None:
        self._repository = repository

    def execute(
        self,
        automatic_enabled: bool,
        directory: str,
    ) -> BackupSettings:
        normalized_directory = directory.strip()
        if not normalized_directory:
            raise BackupDirectoryRequired()
        current = self._repository.get()
        return self._repository.save(
            replace(
                current,
                automatic_enabled=automatic_enabled,
                directory=normalized_directory,
            )
        )


class CreateManualBackup:
    def __init__(
        self,
        settings_repository: BackupSettingsRepository,
        backup_store: BackupStore,
    ) -> None:
        self._settings_repository = settings_repository
        self._backup_store = backup_store

    def execute(
        self,
        reference_time: datetime | None = None,
    ) -> BackupFile:
        settings = self._settings_repository.get()
        return self._backup_store.create(
            directory=settings.directory,
            created_at=reference_time or datetime.now(timezone.utc),
            installation_id=settings.installation_id,
            kind=BackupKind.MANUAL,
        )


@dataclass(frozen=True, slots=True)
class AutomaticBackupResult:
    created: bool
    backup: BackupFile | None = None
    error: str | None = None


class RunAutomaticBackup:
    def __init__(
        self,
        settings_repository: BackupSettingsRepository,
        backup_store: BackupStore,
    ) -> None:
        self._settings_repository = settings_repository
        self._backup_store = backup_store

    def execute(self, reference_time: datetime) -> AutomaticBackupResult:
        settings = self._settings_repository.get()
        if not settings.automatic_enabled:
            return AutomaticBackupResult(created=False)
        if (
            settings.last_automatic_backup_at is not None
            and reference_time - settings.last_automatic_backup_at
            < AUTOMATIC_BACKUP_INTERVAL
        ):
            return AutomaticBackupResult(created=False)

        try:
            backup = self._backup_store.create(
                directory=settings.directory,
                created_at=reference_time,
                installation_id=settings.installation_id,
                kind=BackupKind.AUTOMATIC,
                retention_count=AUTOMATIC_BACKUP_RETENTION,
            )
        except BackupStoreError:
            return AutomaticBackupResult(
                created=False,
                error="The automatic backup could not be created.",
            )
        self._settings_repository.save(
            settings.record_automatic_backup(reference_time)
        )
        return AutomaticBackupResult(created=True, backup=backup)


__all__ = [
    "AutomaticBackupResult",
    "BackupDirectoryRequired",
    "CreateManualBackup",
    "GetBackupSettings",
    "RunAutomaticBackup",
    "UpdateBackupSettings",
]
