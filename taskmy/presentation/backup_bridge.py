from __future__ import annotations

import json

from taskmy.application.backup_use_cases import (
    AUTOMATIC_BACKUP_INTERVAL,
    AUTOMATIC_BACKUP_RETENTION,
    BackupDirectoryRequired,
    CreateManualBackup,
    GetBackupSettings,
    UpdateBackupSettings,
)
from taskmy.application.ports import BackupStoreError
from taskmy.domain.backup import BackupSettings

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


class BackupBridge(QObject):
    """Small JSON seam for local backup settings."""

    def __init__(
        self,
        get_settings: GetBackupSettings,
        update_settings: UpdateBackupSettings,
        create_manual_backup: CreateManualBackup,
    ) -> None:
        super().__init__()
        self._get_settings = get_settings
        self._update_settings = update_settings
        self._create_manual_backup = create_manual_backup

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
                "backup": {
                    "path": backup.path,
                    "createdAt": backup.created_at.isoformat(),
                    "kind": backup.kind.value,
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
