from __future__ import annotations

from backend.application.ports import AppearanceSettingsRepository
from backend.domain.appearance import AppearanceSettings


class GetAppearanceSettings:
    def __init__(self, repository: AppearanceSettingsRepository) -> None:
        self._repository = repository

    def execute(self) -> AppearanceSettings:
        return self._repository.get()


class UpdateAppearanceTheme:
    def __init__(self, repository: AppearanceSettingsRepository) -> None:
        self._repository = repository

    def execute(self, theme: str) -> AppearanceSettings:
        settings = self._repository.get().change_theme(theme)
        return self._repository.save(settings)
