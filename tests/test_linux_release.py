import configparser
import shlex
import unittest
from pathlib import Path


class LinuxReleaseTests(unittest.TestCase):
    def test_build_script_is_executable(self) -> None:
        root = Path(__file__).resolve().parents[1]
        build_script = root / "scripts" / "build_linux_release.sh"

        self.assertTrue(build_script.is_file())
        self.assertTrue(build_script.stat().st_mode & 0o111)

    def test_smoke_script_is_executable(self) -> None:
        root = Path(__file__).resolve().parents[1]
        smoke_script = root / "scripts" / "smoke_linux_release.sh"

        self.assertTrue(smoke_script.is_file())
        self.assertTrue(smoke_script.stat().st_mode & 0o111)

    def test_deploy_configuration_contains_release_resources(self) -> None:
        root = Path(__file__).resolve().parents[1]
        config_path = root / "pysidedeploy.spec"
        config = configparser.ConfigParser()

        loaded_files = config.read(config_path)

        self.assertEqual([str(config_path)], loaded_files)
        self.assertEqual("taskMy", config["app"]["title"])
        self.assertEqual(".", config["app"]["project_dir"])
        self.assertEqual("main.py", config["app"]["input_file"])
        self.assertEqual("dist/linux", config["app"]["exec_directory"])
        self.assertEqual(
            "packaging/linux/icons/hicolor/512x512/apps/taskmy.png",
            config["app"]["icon"],
        )
        self.assertEqual("onefile", config["nuitka"]["mode"])
        self.assertEqual("", config["python"]["python_path"])

        qt_modules = set(config["qt"]["modules"].split(","))
        self.assertIn("WebChannel", qt_modules)
        self.assertIn("WebEngineWidgets", qt_modules)

        nuitka_arguments = set(shlex.split(config["nuitka"]["extra_args"]))
        self.assertNotIn("--noinclude-qt-translations", nuitka_arguments)
        self.assertIn(
            "--include-data-dir=frontend/dist=frontend/dist",
            nuitka_arguments,
        )
        self.assertIn(
            "--include-data-dir=packaging/linux/icons=packaging/linux/icons",
            nuitka_arguments,
        )


if __name__ == "__main__":
    unittest.main()
