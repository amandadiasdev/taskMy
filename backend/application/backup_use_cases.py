from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

from backend.application.ports import (
    BackupSettingsRepository,
    BackupStore,
    BackupStoreError,
)
from backend.domain.backup import (
    BackupFile,
    BackupKind,
    BackupManifest,
    BackupSettings,
)


AUTOMATIC_BACKUP_INTERVAL = timedelta(days=7)
AUTOMATIC_BACKUP_RETENTION = 8


class BackupDirectoryRequired(ValueError):
    """Raised when the backup directory is empty."""


class RestorationConfirmationRequired(RuntimeError):
    """Raised when a valid restoration has not been confirmed."""

    def __init__(self, manifest: BackupManifest) -> None:
        super().__init__("Backup restoration requires explicit confirmation.")
        self.manifest = manifest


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


class ValidateBackup:
    def __init__(self, backup_store: BackupStore) -> None:
        self._backup_store = backup_store

    def execute(self, path: str) -> BackupManifest:
        return self._backup_store.validate(path)


class RestoreBackup:
    def __init__(
        self,
        settings_repository: BackupSettingsRepository,
        backup_store: BackupStore,
    ) -> None:
        self._settings_repository = settings_repository
        self._backup_store = backup_store

    def execute(
        self,
        path: str,
        *,
        confirmed: bool,
        reference_time: datetime | None = None,
    ) -> BackupRestorationResult:
        manifest = self._backup_store.validate(path)
        if not confirmed:
            raise RestorationConfirmationRequired(manifest)
        settings = self._settings_repository.get()
        recovery_backup = self._backup_store.create(
            directory=settings.directory,
            created_at=reference_time or datetime.now(timezone.utc),
            installation_id=settings.installation_id,
            kind=BackupKind.RECOVERY,
        )
        try:
            restored_manifest = self._backup_store.restore(path)
            self._settings_repository.get()
            self._settings_repository.save(settings)
        except Exception as error:
            try:
                self._backup_store.restore(recovery_backup.path)
            except BackupStoreError as rollback_error:
                raise BackupStoreError(
                    "The restoration failed and the recovery backup "
                    f"is available at {recovery_backup.path}."
                ) from rollback_error
            raise BackupStoreError(
                "The backup could not be restored."
            ) from error
        return BackupRestorationResult(
            restored_manifest=restored_manifest,
            recovery_backup=recovery_backup,
        )


@dataclass(frozen=True, slots=True)
class BackupRestorationResult:
    restored_manifest: BackupManifest
    recovery_backup: BackupFile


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
    "BackupRestorationResult",
    "CreateManualBackup",
    "GetBackupSettings",
    "RestorationConfirmationRequired",
    "RestoreBackup",
    "RunAutomaticBackup",
    "UpdateBackupSettings",
    "ValidateBackup",
]
