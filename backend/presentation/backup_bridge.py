from __future__ import annotations

import json

from backend.application.backup_use_cases import (
    AUTOMATIC_BACKUP_INTERVAL,
    AUTOMATIC_BACKUP_RETENTION,
    BackupDirectoryRequired,
    CreateManualBackup,
    GetBackupSettings,
    RestorationConfirmationRequired,
    RestoreBackup,
    UpdateBackupSettings,
    ValidateBackup,
)
from backend.application.ports import BackupStoreError
from backend.domain.backup import BackupFile, BackupManifest, BackupSettings

try:
    from PySide6.QtCore import QObject, Slot
except ImportError:  # pragma: no cover - allows core bridge tests without Qt
    class QObject:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

    def Slot(*_args: object, **_kwargs: object):
        def decorator(function):
            return function

        return decorator


def _settings_payload(settings: BackupSettings) -> dict[str, object]:
    return {
        "automaticEnabled": settings.automatic_enabled,
        "directory": settings.directory,
        "lastAutomaticBackupAt": (
            settings.last_automatic_backup_at.isoformat()
            if settings.last_automatic_backup_at
            else None
        ),
        "intervalDays": AUTOMATIC_BACKUP_INTERVAL.days,
        "retentionCount": AUTOMATIC_BACKUP_RETENTION,
    }


def _backup_payload(backup: BackupFile) -> dict[str, object]:
    return {
        "path": backup.path,
        "createdAt": backup.created_at.isoformat(),
        "kind": backup.kind.value,
    }


def _manifest_payload(manifest: BackupManifest) -> dict[str, object]:
    return {
        "formatVersion": manifest.format_version,
        "applicationVersion": manifest.application_version,
        "schemaVersion": manifest.schema_version,
        "createdAt": manifest.created_at.isoformat(),
        "kind": manifest.kind.value,
    }


class BackupBridge(QObject):
    """Small JSON seam for local backup settings."""

    def __init__(
        self,
        get_settings: GetBackupSettings,
        update_settings: UpdateBackupSettings,
        create_manual_backup: CreateManualBackup,
        validate_backup: ValidateBackup,
        restore_backup: RestoreBackup,
    ) -> None:
        super().__init__()
        self._get_settings = get_settings
        self._update_settings = update_settings
        self._create_manual_backup = create_manual_backup
        self._validate_backup = validate_backup
        self._restore_backup = restore_backup

    @Slot(result=str)
    def get_settings(self) -> str:
        settings = self._get_settings.execute()
        return json.dumps(
            {"ok": True, "settings": _settings_payload(settings)},
            ensure_ascii=False,
        )

    @Slot(result=str)
    def create_backup_now(self) -> str:
        try:
            backup = self._create_manual_backup.execute()
        except BackupStoreError:
            return json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "backup_creation_failed",
                        "message": "Não foi possível criar o backup.",
                    },
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {
                "ok": True,
                "backup": _backup_payload(backup),
            },
            ensure_ascii=False,
        )

    @Slot(str, result=str)
    def validate_backup(self, path: str) -> str:
        try:
            manifest = self._validate_backup.execute(path)
        except BackupStoreError:
            return json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "invalid_backup",
                        "message": (
                            "O arquivo selecionado não é um backup "
                            "compatível e íntegro do taskMy."
                        ),
                    },
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "manifest": _manifest_payload(manifest)},
            ensure_ascii=False,
        )

    @Slot(str, bool, result=str)
    def restore_backup(self, path: str, confirmed: bool) -> str:
        try:
            restoration = self._restore_backup.execute(
                path,
                confirmed=confirmed,
            )
        except RestorationConfirmationRequired:
            return json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "restoration_confirmation_required",
                        "message": (
                            "Confirme a substituição dos dados locais "
                            "antes de restaurar."
                        ),
                    },
                },
                ensure_ascii=False,
            )
        except BackupStoreError:
            return json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "backup_restoration_failed",
                        "message": "Não foi possível restaurar o backup.",
                    },
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {
                "ok": True,
                "restoration": {
                    "manifest": _manifest_payload(
                        restoration.restored_manifest
                    ),
                    "recoveryBackup": _backup_payload(
                        restoration.recovery_backup
                    ),
                },
            },
            ensure_ascii=False,
        )

    @Slot(bool, str, result=str)
    def update_settings(
        self,
        automatic_enabled: bool,
        directory: str,
    ) -> str:
        try:
            settings = self._update_settings.execute(
                automatic_enabled,
                directory,
            )
        except BackupDirectoryRequired:
            return json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "backup_directory_required",
                        "message": "Informe uma pasta para salvar os backups.",
                    },
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "settings": _settings_payload(settings)},
            ensure_ascii=False,
        )


__all__ = ["BackupBridge"]
