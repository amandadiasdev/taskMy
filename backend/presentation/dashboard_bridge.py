from __future__ import annotations

import json
from datetime import date

from backend.application.dashboard_use_cases import GetDashboard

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


class DashboardBridge(QObject):
    """Small JSON seam between React and the dashboard use case."""

    def __init__(self, get_dashboard: GetDashboard) -> None:
        super().__init__()
        self._get_dashboard = get_dashboard

    @Slot(str, result=str)
    def get_dashboard(self, reference_date: str) -> str:
        dashboard = self._get_dashboard.execute(
            date.fromisoformat(reference_date)
        )
        return json.dumps(
            {"ok": True, "dashboard": dashboard.to_dict()},
            ensure_ascii=False,
        )


__all__ = ["DashboardBridge"]
