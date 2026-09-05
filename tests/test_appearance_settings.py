from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from backend.application.appearance_use_cases import (
    GetAppearanceSettings,
    UpdateAppearanceTheme,
)
from backend.infrastructure.sqlite_appearance_settings_repository import (
    SQLiteAppearanceSettingsRepository,
)
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.presentation.appearance_bridge import AppearanceBridge


class AppearanceSettingsIntegrationTests(unittest.TestCase):
    def test_theme_defaults_to_light_and_persists_dark_selection(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "taskmy.sqlite3"
            repository = SQLiteAppearanceSettingsRepository(
                SQLiteDatabase(database_path)
            )
            bridge = AppearanceBridge(
                get_settings=GetAppearanceSettings(repository),
                update_theme=UpdateAppearanceTheme(repository),
            )

            initial = json.loads(bridge.get_settings())
            updated = json.loads(bridge.update_theme("dark"))

            reopened_repository = SQLiteAppearanceSettingsRepository(
                SQLiteDatabase(database_path)
            )
            reopened_bridge = AppearanceBridge(
                get_settings=GetAppearanceSettings(reopened_repository),
                update_theme=UpdateAppearanceTheme(reopened_repository),
            )
            reopened = json.loads(reopened_bridge.get_settings())

            self.assertEqual(initial, {"ok": True, "settings": {"theme": "light"}})
            self.assertEqual(updated, {"ok": True, "settings": {"theme": "dark"}})
            self.assertEqual(reopened, updated)


if __name__ == "__main__":
    unittest.main()
