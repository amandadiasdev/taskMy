from __future__ import annotations

import json

from backend.application.appearance_use_cases import (
    GetAppearanceSettings,
    UpdateAppearanceTheme,
)
from backend.domain.appearance import AppearanceSettings, InvalidTheme

try:
    from PySide6.QtCore import QObject, Slot
except ImportError:  # pragma: no cover - allows bridge tests without Qt
    class QObject:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

    def Slot(*_args: object, **_kwargs: object):
        def decorator(function):
            return function

        return decorator


def _settings_payload(settings: AppearanceSettings) -> dict[str, str]:
    return {"theme": settings.theme.value}


class AppearanceBridge(QObject):
    """JSON seam for persisted application appearance settings."""

    def __init__(
        self,
        get_settings: GetAppearanceSettings,
        update_theme: UpdateAppearanceTheme,
    ) -> None:
        super().__init__()
        self._get_settings = get_settings
        self._update_theme = update_theme

    @Slot(result=str)
    def get_settings(self) -> str:
        return json.dumps(
            {
                "ok": True,
                "settings": _settings_payload(self._get_settings.execute()),
            },
            ensure_ascii=False,
        )

    @Slot(str, result=str)
    def update_theme(self, theme: str) -> str:
        try:
            settings = self._update_theme.execute(theme)
        except InvalidTheme:
            return json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "invalid_theme",
                        "message": "Escolha o tema claro ou escuro.",
                    },
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {"ok": True, "settings": _settings_payload(settings)},
            ensure_ascii=False,
        )


__all__ = ["AppearanceBridge"]
