from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from taskmy.application.ports import (
    BackupSettingsRepository,
    BackupStore,
    BackupStoreError,
)
from taskmy.domain.backup import BackupFile, BackupKind


AUTOMATIC_BACKUP_INTERVAL = timedelta(days=7)
AUTOMATIC_BACKUP_RETENTION = 8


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


__all__ = ["AutomaticBackupResult", "RunAutomaticBackup"]
