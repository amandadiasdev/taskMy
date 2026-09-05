from __future__ import annotations

import sys
from datetime import datetime, timezone

from PySide6.QtCore import QObject, QTimer, Slot

from backend.application.backup_use_cases import RunAutomaticBackup


BACKUP_CHECK_INTERVAL_MS = 60 * 60 * 1000


class AutomaticBackupScheduler(QObject):
    """Runs the automatic backup check at launch and while taskMy is open."""

    def __init__(
        self,
        run_automatic_backup: RunAutomaticBackup,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._run_automatic_backup = run_automatic_backup
        self._timer = QTimer(self)
        self._timer.setInterval(BACKUP_CHECK_INTERVAL_MS)
        self._timer.timeout.connect(self.check)

    def start(self) -> None:
        self.check()
        self._timer.start()

    @Slot()
    def check(self) -> None:
        try:
            result = self._run_automatic_backup.execute(
                datetime.now(timezone.utc)
            )
        except Exception as error:
            print(
                f"Automatic backup check failed: {error}",
                file=sys.stderr,
            )
            return
        if result.error:
            print(result.error, file=sys.stderr)


__all__ = ["AutomaticBackupScheduler"]
