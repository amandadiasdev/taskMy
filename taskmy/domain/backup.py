from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum


class BackupKind(str, Enum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    RECOVERY = "recovery"


@dataclass(frozen=True, slots=True)
class BackupSettings:
    automatic_enabled: bool
    directory: str
    installation_id: str
    last_automatic_backup_at: datetime | None = None

    def record_automatic_backup(self, created_at: datetime) -> BackupSettings:
        return replace(self, last_automatic_backup_at=created_at)


@dataclass(frozen=True, slots=True)
class BackupFile:
    path: str
    created_at: datetime
    kind: BackupKind


@dataclass(frozen=True, slots=True)
class BackupManifest:
    format_version: int
    application_version: str
    schema_version: int
    created_at: datetime
    installation_id: str
    kind: BackupKind
    database_sha256: str
