import os
import sys
import tempfile
import time
import unittest
from pathlib import Path


RUN_UI_TESTS = os.environ.get("TASKMY_RUN_UI_TESTS") == "1"


@unittest.skipUnless(RUN_UI_TESTS, "set TASKMY_RUN_UI_TESTS=1 to run Qt interface tests")
class ThemeInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
        os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")

        from PySide6.QtCore import QUrl
        from PySide6.QtWidgets import QApplication
        from PySide6.QtWebChannel import QWebChannel
        from PySide6.QtWebEngineWidgets import QWebEngineView

        from backend.application.appearance_use_cases import (
            GetAppearanceSettings,
            UpdateAppearanceTheme,
        )
        from backend.infrastructure.sqlite_appearance_settings_repository import (
            SQLiteAppearanceSettingsRepository,
        )
        from backend.infrastructure.sqlite_database import SQLiteDatabase
        from backend.presentation.appearance_bridge import AppearanceBridge

        cls._temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(cls._temporary_directory.name) / "theme-interface.db"
        cls.repository = SQLiteAppearanceSettingsRepository(SQLiteDatabase(database_path))
        cls.bridge = AppearanceBridge(
            GetAppearanceSettings(cls.repository),
            UpdateAppearanceTheme(cls.repository),
        )

        cls.app = QApplication.instance() or QApplication(sys.argv)
        cls.view = QWebEngineView()
        cls.view.resize(1280, 820)
        cls.view.show()
        cls.channel = QWebChannel(cls.view.page())
        cls.channel.registerObject("taskMyAppearanceBridge", cls.bridge)
        cls.view.page().setWebChannel(cls.channel)

        frontend_path = (
            Path(__file__).resolve().parents[1] / "frontend" / "dist" / "index.html"
        )
        cls.url = QUrl.fromLocalFile(str(frontend_path))
        cls._load_page()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.view.close()
        cls.view.deleteLater()
        cls.app.processEvents()
        cls._temporary_directory.cleanup()

    @classmethod
    def _load_page(cls) -> None:
        loaded: list[bool] = []
        cls.view.loadFinished.connect(loaded.append)
        cls.view.load(cls.url)
        cls._wait_for(lambda: bool(loaded), "the interface did not finish loading")
        cls.view.loadFinished.disconnect(loaded.append)
        if not loaded[-1]:
            raise AssertionError("the interface failed to load")

    @classmethod
    def _run_javascript(cls, script: str):
        result: list[object] = []
        cls.view.page().runJavaScript(script, result.append)
        cls._wait_for(lambda: bool(result), "JavaScript did not return a result")
        return result[0]

    @classmethod
    def _wait_for(cls, condition, message: str, timeout: float = 5.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            cls.app.processEvents()
            if condition():
                return
            time.sleep(0.01)
        raise AssertionError(message)

    @classmethod
    def _wait_for_javascript(cls, script: str, message: str) -> None:
        cls._wait_for(lambda: bool(cls._run_javascript(script)), message)

    def test_dark_theme_is_visible_immediate_and_persistent(self) -> None:
        settings_button = """
            [...document.querySelectorAll('button')]
                .find((button) => button.textContent.includes('Configurações'))
        """
        self._wait_for_javascript(
            f"Boolean({settings_button})",
            "settings navigation was not rendered",
        )
        self._run_javascript(f"{settings_button}.click()")

        self._wait_for_javascript(
            """
                Boolean(
                    document.querySelector('#theme-dark')
                    && !document.querySelector('#theme-dark').disabled
                )
            """,
            "dark theme option was not available",
        )

        light_screenshot_path = os.environ.get("TASKMY_THEME_LIGHT_SCREENSHOT")
        if light_screenshot_path:
            for _ in range(20):
                self.app.processEvents()
                time.sleep(0.01)
            self.view.grab().save(light_screenshot_path)

        self._run_javascript("document.querySelector('#theme-dark').click()")

        self._wait_for_javascript(
            "document.documentElement.dataset.theme === 'dark'",
            "dark theme was not applied immediately",
        )
        self._wait_for_javascript(
            """
                getComputedStyle(document.documentElement)
                    .getPropertyValue('--app-background')
                    .trim() === '#111820'
            """,
            "dark theme colors were not active",
        )

        from backend.domain.appearance import Theme

        self.assertEqual(self.repository.get().theme, Theme.DARK)

        screenshot_path = os.environ.get("TASKMY_THEME_UI_SCREENSHOT")
        if screenshot_path:
            for _ in range(20):
                self.app.processEvents()
                time.sleep(0.01)
            self.view.grab().save(screenshot_path)

        self._load_page()
        self._wait_for_javascript(
            "document.documentElement.dataset.theme === 'dark'",
            "dark theme was not restored after reload",
        )


if __name__ == "__main__":
    unittest.main()
