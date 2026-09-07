import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.application.dashboard_use_cases import GetDashboard
from backend.application.gift_use_cases import GiftLists
from backend.domain.gift import InvalidGift
from backend.infrastructure.sqlite_database import SQLiteDatabase
from backend.infrastructure.sqlite_gift_repository import SQLiteGiftRepository
from backend.infrastructure.sqlite_task_repository import SQLiteTaskRepository
from backend.presentation.gift_bridge import GiftBridge


class DailyOverviewTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database = SQLiteDatabase(Path(self.directory.name) / 'tasks.sqlite3')
        self.tasks = SQLiteTaskRepository(self.database)
        self.people = SQLiteGiftRepository(self.database)
        self.gifts = GiftLists(self.people)

    def test_birthday_can_be_saved_edited_cleared_and_reopened(self):
        bridge = GiftBridge(self.gifts)
        response = json.loads(bridge.save_person(0, 'Ana', '02-29'))
        self.assertTrue(response['ok'])
        person_id = response['person']['id']
        reopened = GiftLists(SQLiteGiftRepository(self.database))
        self.assertEqual(reopened.list_people()[0].birthday, '02-29')
        reopened.save_person(person_id, 'Ana Maria', '12-31')
        self.assertEqual(reopened.list_people()[0].birthday, '12-31')
        reopened.save_person(person_id, 'Ana Maria', '')
        self.assertEqual(reopened.list_people()[0].birthday, '')

    def test_invalid_birthdays_do_not_write_a_person(self):
        for birthday in ('02-30', '04-31', '00-12', '12-00', '13-01', '2-9', 'not a date'):
            with self.subTest(birthday=birthday), self.assertRaises(InvalidGift):
                self.gifts.save_person(0, 'Invalid', birthday)
        self.assertEqual(self.gifts.list_people(), [])

    def test_three_days_include_plans_and_deadlines_once_per_day(self):
        today = self.tasks.create('Today')
        self.tasks.plan_task(today.id, date(2026, 12, 31))
        self.tasks.set_due_date(today.id, date(2026, 12, 31))
        tomorrow = self.tasks.create('Tomorrow deadline')
        self.tasks.set_due_date(tomorrow.id, date(2027, 1, 1))
        done = self.tasks.create('Finished day after tomorrow')
        self.tasks.plan_task(done.id, date(2027, 1, 2))
        self.tasks.save(self.tasks.get(done.id).complete())
        outside = self.tasks.create('Outside the window')
        self.tasks.plan_task(outside.id, date(2027, 1, 3))
        trashed = self.tasks.create('Trashed')
        self.tasks.plan_task(trashed.id, date(2026, 12, 31))
        self.tasks.save(self.tasks.get(trashed.id).move_to_trash())
        result = GetDashboard(self.tasks, self.people).execute(date(2026, 12, 31)).to_dict()
        days = result['days']
        self.assertEqual([day['date'] for day in days], ['2026-12-31', '2027-01-01', '2027-01-02'])
        self.assertEqual([[task['id'] for task in day['tasks']] for day in days], [[today.id], [tomorrow.id], [done.id]])
        self.assertTrue(days[0]['tasks'][0]['planned'])
        self.assertTrue(days[0]['tasks'][0]['due'])
        self.assertTrue(days[2]['tasks'][0]['completed'])

    def test_birthdays_include_today_and_next_thirty_days_across_years(self):
        self.gifts.save_person(0, 'Today', '12-31')
        self.gifts.save_person(0, 'Tomorrow', '01-01')
        self.gifts.save_person(0, 'Last included', '01-30')
        self.gifts.save_person(0, 'Too far', '01-31')
        self.gifts.save_person(0, 'No date')
        hidden = self.gifts.save_person(0, 'Trashed', '01-02')
        self.gifts.move_to_trash('gift_person', hidden.id)
        result = GetDashboard(self.tasks, self.people).execute(date(2026, 12, 31)).to_dict()
        self.assertEqual([person['name'] for person in result['birthdays']], ['Today', 'Tomorrow', 'Last included'])
        self.assertEqual([person['daysUntil'] for person in result['birthdays']], [0, 1, 30])
        self.assertEqual(result['birthdays'][1]['date'], '2027-01-01')

    def test_february_29_is_observed_on_february_28_in_non_leap_years(self):
        self.gifts.save_person(0, 'Leap birthday', '02-29')
        dashboard = GetDashboard(self.tasks, self.people)
        self.assertEqual(dashboard.execute(date(2027, 2, 28)).to_dict()['birthdays'][0]['daysUntil'], 0)
        self.assertEqual(dashboard.execute(date(2028, 2, 28)).to_dict()['birthdays'][0]['daysUntil'], 1)

    def test_upgrade_v13_preserves_people_and_gifts_without_a_birthday(self):
        old = SQLiteDatabase(Path(self.directory.name) / 'old.sqlite3')
        with old.connect() as connection:
            connection.execute('CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)')
            for version in range(1, 14):
                getattr(old, f'_apply_schema_v{version}')(connection)
            connection.execute("INSERT INTO gift_people (name) VALUES ('Existing person')")
            connection.execute("INSERT INTO gift_ideas (person_id, title) VALUES (1, 'Existing idea')")
        repository = SQLiteGiftRepository(old)
        self.assertEqual(repository.list_people()[0].birthday, '')
        self.assertEqual(repository.list_gifts(1)[0].title, 'Existing idea')

    def test_backup_and_export_include_birthday(self):
        from backend.application.backup_use_cases import CreateManualBackup
        from backend.infrastructure.sqlite_backup import SQLiteBackupSettingsRepository, TaskMyBackupStore
        from backend.infrastructure.sqlite_data_transfer import SQLiteDataTransferRepository
        self.gifts.save_person(0, 'Ana', '09-12')
        exported = SQLiteDataTransferRepository(self.database).snapshot()
        self.assertEqual(exported['tables']['gift_people'][0]['birthday'], '09-12')
        settings = SQLiteBackupSettingsRepository(self.database, default_directory=Path(self.directory.name) / 'backups')
        backup = CreateManualBackup(settings, TaskMyBackupStore(self.database)).execute()
        restored = SQLiteDatabase(Path(self.directory.name) / 'restored.sqlite3')
        TaskMyBackupStore(restored).restore(backup.path)
        self.assertEqual(SQLiteGiftRepository(restored).list_people()[0].birthday, '09-12')
