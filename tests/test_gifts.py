import json
import tempfile
import unittest
from pathlib import Path

from backend.application.gift_use_cases import GiftLists
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_gift_repository import SQLiteGiftRepository
from backend.presentation.gift_bridge import GiftBridge


class GiftListsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database = SQLiteDatabase(Path(self.directory.name) / "taskmy.sqlite3")
        self.bridge = self.reopen()

    def reopen(self):
        return GiftBridge(GiftLists(SQLiteGiftRepository(self.database)))

    def result(self, payload):
        response = json.loads(payload)
        self.assertTrue(response["ok"], response)
        return response

    def test_create_person_and_reopen_list(self):
        person = self.result(self.bridge.save_person(0, "  Ana  "))["person"]
        self.assertGreater(person["id"], 0)
        self.assertEqual(person["name"], "Ana")
        self.assertEqual(self.result(self.reopen().list_people())["people"], [person])
        renamed = self.result(self.bridge.save_person(person["id"], "Ana Maria"))["person"]
        self.assertEqual(renamed["name"], "Ana Maria")
        self.assertEqual(renamed["id"], person["id"])

    def test_save_and_edit_gift_for_one_person(self):
        ana = self.result(self.bridge.save_person(0, "Ana"))["person"]["id"]
        mother = self.result(self.bridge.save_person(0, "Mãe"))["person"]["id"]
        gift = self.result(self.bridge.save_gift(0, ana, "Livro", "https://example.com/livro", "Ela quer aprender receitas.", ""))["gift"]
        self.assertEqual(self.result(self.reopen().list_gifts(ana))["gifts"], [gift])
        self.assertEqual(self.result(self.bridge.list_gifts(mother))["gifts"], [])
        edited = self.result(self.bridge.save_gift(gift["id"], ana, "Livro de receitas", "", "Capa dura", ""))["gift"]
        self.assertEqual(edited["title"], "Livro de receitas")
        self.assertEqual(edited["link"], "")
        self.assertEqual(edited["observation"], "Capa dura")
        self.assertEqual(self.result(self.reopen().list_gifts(ana))["gifts"], [edited])

    def test_invalid_link_and_image_do_not_replace_saved_gift(self):
        person = self.result(self.bridge.save_person(0, "Ana"))["person"]["id"]
        gift = self.result(self.bridge.save_gift(0, person, "Livro", "", "", ""))["gift"]
        for link, image in [("javascript:alert(1)", ""), ("file:///tmp/file", ""),
                            ("https://", ""), ("", "data:text/html;base64,PHNjcmlwdD4="),
                            ("", "data:image/png;base64,aW52YWxpZA==")]:
            with self.subTest(link=link, image=image):
                rejected = json.loads(self.bridge.save_gift(gift["id"], person, "Changed", link, "", image))
                self.assertFalse(rejected["ok"])
                self.assertEqual(self.result(self.reopen().list_gifts(person))["gifts"], [gift])

    def test_image_is_embedded_and_can_be_removed(self):
        from PySide6.QtGui import QImage
        from backend.presentation.gift_bridge import read_gift_image
        path = Path(self.directory.name) / "print.png"
        image = QImage(8, 8, QImage.Format.Format_RGB32)
        image.fill(0xffa69e)
        self.assertTrue(image.save(str(path)))
        data_url = read_gift_image(path)
        path.unlink()
        person = self.result(self.bridge.save_person(0, "Mãe"))["person"]["id"]
        gift = self.result(self.bridge.save_gift(0, person, "Caneca", "", "", data_url))["gift"]
        self.assertTrue(data_url.startswith("data:image/png;base64,"))
        self.assertEqual(self.result(self.reopen().list_gifts(person))["gifts"][0]["image_data_url"], data_url)
        self.result(self.bridge.save_gift(gift["id"], person, "Caneca", "", "", ""))
        self.assertEqual(self.result(self.reopen().list_gifts(person))["gifts"][0]["image_data_url"], "")

    def test_trash_and_restore_list_preserve_ideas_and_prior_removals(self):
        person = self.result(self.bridge.save_person(0, "Ana"))["person"]["id"]
        book = self.result(self.bridge.save_gift(0, person, "Livro", "", "Capa dura", ""))["gift"]
        mug = self.result(self.bridge.save_gift(0, person, "Caneca", "", "Azul", ""))["gift"]
        self.result(self.bridge.move_to_trash("gift", mug["id"]))
        self.result(self.bridge.move_to_trash("gift_person", person))
        self.assertEqual(self.result(self.reopen().list_people())["people"], [])
        items = self.result(self.bridge.list_trash())["items"]
        self.assertEqual([(item["kind"], item["id"]) for item in items], [("gift_person", person)])
        self.result(self.bridge.restore_item("gift_person", person))
        self.assertEqual(self.result(self.reopen().list_gifts(person))["gifts"], [book])
        self.result(self.bridge.restore_item("gift", mug["id"]))
        self.assertEqual(self.result(self.reopen().list_gifts(person))["gifts"], [mug, book])
        self.result(self.bridge.move_to_trash("gift_person", person))
        self.assertFalse(json.loads(self.bridge.delete_item("gift_person", person, False))["ok"])
        self.result(self.bridge.delete_item("gift_person", person, True))
        self.assertEqual(self.result(self.bridge.list_trash())["items"], [])
        self.assertFalse(json.loads(self.bridge.restore_item("gift", mug["id"]))["ok"])

    def test_export_contains_gift_lists_and_embedded_images(self):
        from backend.infrastructure.sqlite_data_transfer import SQLiteDataTransferRepository
        person = self.result(self.bridge.save_person(0, "Ana"))["person"]["id"]
        gift = self.result(self.bridge.save_gift(0, person, "Livro", "", "Receitas", ""))["gift"]
        exported = SQLiteDataTransferRepository(self.database).snapshot()
        self.assertEqual(exported["tables"]["gift_people"][0]["name"], "Ana")
        self.assertEqual(exported["tables"]["gift_ideas"][0]["id"], gift["id"])
        json.dumps(exported)

    def test_backup_rejects_missing_gift_tables(self):
        from backend.application.backup_use_cases import CreateManualBackup
        from backend.infrastructure.sqlite_backup import (
            SQLiteBackupSettingsRepository, TaskMyBackupStore, InvalidBackupPackage,
        )
        settings = SQLiteBackupSettingsRepository(self.database, default_directory=Path(self.directory.name) / "backups")
        with self.database.connect() as connection:
            connection.execute("DROP TABLE gift_ideas")
        with self.assertRaises(InvalidBackupPackage):
            CreateManualBackup(settings, TaskMyBackupStore(self.database)).execute()

    def test_backup_restores_image_after_source_file_is_removed(self):
        from PySide6.QtGui import QImage
        from backend.presentation.gift_bridge import read_gift_image
        from backend.application.backup_use_cases import CreateManualBackup
        from backend.infrastructure.sqlite_backup import SQLiteBackupSettingsRepository, TaskMyBackupStore
        path = Path(self.directory.name) / "image.png"
        image = QImage(10, 10, QImage.Format.Format_RGB32)
        image.fill(0xaed9e0)
        image.save(str(path))
        data_url = read_gift_image(path)
        person = self.result(self.bridge.save_person(0, "Ana"))["person"]["id"]
        gift = self.result(self.bridge.save_gift(0, person, "Caneca", "", "Azul", data_url))["gift"]
        settings = SQLiteBackupSettingsRepository(self.database, default_directory=Path(self.directory.name) / "backups")
        backup = CreateManualBackup(settings, TaskMyBackupStore(self.database)).execute()
        path.unlink()
        target = SQLiteDatabase(Path(self.directory.name) / "restored.sqlite3")
        TaskMyBackupStore(target).restore(backup.path)
        restored = GiftBridge(GiftLists(SQLiteGiftRepository(target)))
        self.assertEqual(self.result(restored.list_gifts(person))["gifts"], [gift])

    def test_upgrade_v1_and_v12_preserves_tasks_and_accepts_gifts(self):
        from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
        for version in (1, 12):
            with self.subTest(version=version):
                database = SQLiteDatabase(Path(self.directory.name) / f"v{version}.sqlite3")
                with database.connect() as connection:
                    connection.execute("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
                    for number in range(1, version + 1):
                        getattr(SQLiteDatabase, f"_apply_schema_v{number}")(connection)
                    connection.execute("INSERT INTO tasks (title, status, created_at) VALUES ('Keep me', 'not_started', '2026-09-01T10:00:00+00:00')")
                bridge = GiftBridge(GiftLists(SQLiteGiftRepository(database)))
                self.result(bridge.save_person(0, "Ana"))
                self.assertEqual(SQLiteTaskRepository(database).get(1).title, "Keep me")


if __name__ == "__main__":
    unittest.main()
