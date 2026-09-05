import tempfile
import unittest
from pathlib import Path

from backend.presentation.resources import DesktopResources


class DesktopResourcesTests(unittest.TestCase):
    def test_resolves_frontend_and_icon_from_module_location(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module_file = root / "backend" / "presentation" / "resources.py"
            frontend_index = root / "frontend" / "dist" / "index.html"
            application_icon = (
                root
                / "packaging"
                / "linux"
                / "icons"
                / "hicolor"
                / "512x512"
                / "apps"
                / "taskmy.png"
            )
            module_file.parent.mkdir(parents=True)
            frontend_index.parent.mkdir(parents=True)
            application_icon.parent.mkdir(parents=True)
            module_file.touch()
            frontend_index.touch()
            application_icon.touch()

            resources = DesktopResources.from_module_file(module_file)

            self.assertEqual(frontend_index, resources.frontend_index)
            self.assertEqual(application_icon, resources.application_icon)


if __name__ == "__main__":
    unittest.main()
