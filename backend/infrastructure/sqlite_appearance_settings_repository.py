from __future__ import annotations

from backend.domain.appearance import AppearanceSettings, Theme
from backend.infrastructure.sqlite_database import SQLiteDatabase


class SQLiteAppearanceSettingsRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self._database = database
        self._database.initialize()

    def get(self) -> AppearanceSettings:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT theme FROM appearance_settings WHERE id = 1"
            ).fetchone()
        if row is None:
            raise RuntimeError("Appearance settings were not initialized.")
        return AppearanceSettings(theme=Theme(row["theme"]))

    def save(self, settings: AppearanceSettings) -> AppearanceSettings:
        with self._database.connect() as connection:
            connection.execute(
                "UPDATE appearance_settings SET theme = ? WHERE id = 1",
                (settings.theme.value,),
            )
        return settings
