from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path


LATEST_SCHEMA_VERSION = 14


def default_database_path() -> Path:
    data_home = os.environ.get("XDG_DATA_HOME")
    base_directory = (
        Path(data_home)
        if data_home
        else Path.home() / ".local" / "share"
    )
    return base_directory / "taskMy" / "taskmy.sqlite3"


class SQLiteDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self.path)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                yield connection

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            # DDL needs an explicit transaction to roll back a failed migration.
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )
            current_version = connection.execute(
                "SELECT COALESCE(MAX(version), 0) FROM schema_migrations"
            ).fetchone()[0]

            if current_version > LATEST_SCHEMA_VERSION:
                raise RuntimeError(
                    "The database schema is newer than this application."
                )

            if current_version < 1:
                self._apply_schema_v1(connection)
                current_version = 1

            if current_version < 2:
                self._apply_schema_v2(connection)
                current_version = 2

            if current_version < 3:
                self._apply_schema_v3(connection)
                current_version = 3

            if current_version < 4:
                self._apply_schema_v4(connection)
                current_version = 4

            if current_version < 5:
                self._apply_schema_v5(connection)
                current_version = 5

            if current_version < 6:
                self._apply_schema_v6(connection)
                current_version = 6

            if current_version < 7:
                self._apply_schema_v7(connection)
                current_version = 7

            if current_version < 8:
                self._apply_schema_v8(connection)
                current_version = 8

            if current_version < 9:
                self._apply_schema_v9(connection)
                current_version = 9

            if current_version < 10:
                self._apply_schema_v10(connection)
                current_version = 10

            if current_version < 11:
                self._apply_schema_v11(connection)

            if current_version < 12:
                self._apply_schema_v12(connection)

            if current_version < 13:
                self._apply_schema_v13(connection)

            if current_version < 14:
                self._apply_schema_v14(connection)

    @staticmethod
    def _apply_schema_v14(connection: sqlite3.Connection) -> None:
        connection.execute("""
            ALTER TABLE gift_people ADD COLUMN birthday TEXT NOT NULL DEFAULT ''
            CHECK (birthday = '' OR (
                birthday GLOB '[0-1][0-9]-[0-3][0-9]'
                AND substr(birthday, 1, 2) BETWEEN '01' AND '12'
                AND substr(birthday, 4, 2) BETWEEN '01' AND
                    CASE substr(birthday, 1, 2)
                        WHEN '02' THEN '29'
                        WHEN '04' THEN '30' WHEN '06' THEN '30'
                        WHEN '09' THEN '30' WHEN '11' THEN '30'
                        ELSE '31'
                    END
            ))
        """)
        connection.execute(
            "INSERT INTO schema_migrations (version, applied_at) "
            "VALUES (14, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))"
        )

    @staticmethod
    def _apply_schema_v13(connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE gift_people (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "name TEXT NOT NULL CHECK (length(trim(name)) > 0), trashed_at TEXT)"
        )
        connection.execute(
            "CREATE TABLE gift_ideas (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "person_id INTEGER NOT NULL REFERENCES gift_people(id) ON DELETE CASCADE, "
            "title TEXT NOT NULL CHECK (length(trim(title)) > 0), "
            "link TEXT NOT NULL DEFAULT '', observation TEXT NOT NULL DEFAULT '', "
            "image_data_url TEXT NOT NULL DEFAULT '', trashed_at TEXT)"
        )
        connection.execute("CREATE INDEX gift_ideas_person_id ON gift_ideas(person_id)")
        connection.execute(
            "INSERT INTO schema_migrations (version, applied_at) "
            "VALUES (13, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))"
        )

    @staticmethod
    def _apply_schema_v12(connection: sqlite3.Connection) -> None:
        connection.execute("ALTER TABLE tasks ADD COLUMN archived_at TEXT")
        connection.execute(
            "ALTER TABLE work_sessions ADD COLUMN paused INTEGER NOT NULL DEFAULT 0 "
            "CHECK (paused IN (0, 1))"
        )
        connection.execute("ALTER TABLE work_sessions ADD COLUMN session_group_id INTEGER")
        connection.execute(
            "CREATE TABLE interface_settings (id INTEGER PRIMARY KEY CHECK (id = 1), "
            "welcome_dismissed INTEGER NOT NULL DEFAULT 0 CHECK (welcome_dismissed IN (0, 1)))"
        )
        connection.execute("INSERT INTO interface_settings (id) VALUES (1)")
        connection.execute(
            "INSERT INTO schema_migrations (version, applied_at) "
            "VALUES (12, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))"
        )

    @staticmethod
    def _apply_schema_v1(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL CHECK (length(trim(title)) > 0),
                status TEXT NOT NULL CHECK (
                    status IN ('not_started', 'in_progress', 'completed')
                ),
                planned_date TEXT,
                category TEXT,
                category_color TEXT,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE subtasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                title TEXT NOT NULL CHECK (length(trim(title)) > 0),
                completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
                sort_order INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (1, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v2(connection: sqlite3.Connection) -> None:
        connection.execute("ALTER TABLE tasks ADD COLUMN due_date TEXT")
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (2, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v3(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE work_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                historical_category TEXT,
                CHECK (ended_at IS NULL OR ended_at > started_at),
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE RESTRICT
            )
            """
        )
        connection.execute(
            """
            CREATE UNIQUE INDEX one_active_work_session
            ON work_sessions ((1))
            WHERE ended_at IS NULL
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (3, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v4(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL COLLATE NOCASE
                    CHECK (length(trim(name)) > 0)
                    UNIQUE,
                color TEXT NOT NULL,
                archived INTEGER NOT NULL DEFAULT 0
                    CHECK (archived IN (0, 1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            ALTER TABLE tasks
            ADD COLUMN category_id INTEGER
                REFERENCES categories(id) ON DELETE RESTRICT
            """
        )
        connection.execute(
            "CREATE INDEX tasks_category_id ON tasks(category_id)"
        )
        connection.execute(
            """
            INSERT INTO categories (name, color, created_at, updated_at)
            SELECT DISTINCT
                category,
                CASE
                    WHEN upper(category_color) GLOB
                        '#[0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F][0-9A-F]'
                    THEN upper(category_color)
                    ELSE '#7A8B99'
                END,
                strftime('%Y-%m-%dT%H:%M:%SZ', 'now'),
                strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
            FROM tasks
            WHERE category IS NOT NULL AND length(trim(category)) > 0
            ON CONFLICT(name) DO NOTHING
            """
        )
        connection.execute(
            """
            UPDATE tasks
            SET
                category_id = (
                    SELECT categories.id
                    FROM categories
                    WHERE categories.name = tasks.category
                ),
                category = (
                    SELECT categories.name
                    FROM categories
                    WHERE categories.name = tasks.category
                ),
                category_color = (
                    SELECT categories.color
                    FROM categories
                    WHERE categories.name = tasks.category
                )
            WHERE category IS NOT NULL
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (4, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v5(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL CHECK (length(trim(title)) > 0),
                content_markdown TEXT NOT NULL DEFAULT '',
                category_id INTEGER,
                task_id INTEGER,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (category_id)
                    REFERENCES categories(id) ON DELETE RESTRICT,
                FOREIGN KEY (task_id)
                    REFERENCES tasks(id) ON DELETE SET NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX notes_category_id ON notes(category_id)"
        )
        connection.execute(
            "CREATE INDEX notes_task_id ON notes(task_id)"
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (5, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v6(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            ALTER TABLE notes
            ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0
                CHECK (pinned IN (0, 1))
            """
        )
        connection.execute(
            """
            ALTER TABLE notes
            ADD COLUMN archived INTEGER NOT NULL DEFAULT 0
                CHECK (archived IN (0, 1))
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (6, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v7(connection: sqlite3.Connection) -> None:
        connection.execute(
            "ALTER TABLE tasks ADD COLUMN description TEXT"
        )
        connection.execute(
            """
            ALTER TABLE tasks
            ADD COLUMN priority TEXT
                CHECK (priority IS NULL OR priority IN ('low', 'medium', 'high'))
            """
        )
        connection.execute(
            """
            ALTER TABLE tasks
            ADD COLUMN planned_time_minutes INTEGER
                CHECK (
                    planned_time_minutes IS NULL
                    OR planned_time_minutes > 0
                )
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (7, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v8(connection: sqlite3.Connection) -> None:
        connection.execute("ALTER TABLE tasks ADD COLUMN trashed_at TEXT")
        connection.execute("ALTER TABLE notes ADD COLUMN trashed_at TEXT")
        connection.execute(
            "CREATE INDEX tasks_trashed_at ON tasks(trashed_at)"
        )
        connection.execute(
            "CREATE INDEX notes_trashed_at ON notes(trashed_at)"
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (8, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v9(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE backup_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                automatic_enabled INTEGER NOT NULL DEFAULT 1
                    CHECK (automatic_enabled IN (0, 1)),
                directory TEXT NOT NULL
                    CHECK (length(trim(directory)) > 0),
                installation_id TEXT NOT NULL
                    CHECK (length(trim(installation_id)) > 0),
                last_automatic_backup_at TEXT
            )
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (9, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v10(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            ALTER TABLE categories
            ADD COLUMN emoji TEXT NOT NULL DEFAULT '📁'
                CHECK (length(trim(emoji)) BETWEEN 1 AND 8)
            """
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (10, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )

    @staticmethod
    def _apply_schema_v11(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE appearance_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                theme TEXT NOT NULL DEFAULT 'light'
                    CHECK (theme IN ('light', 'dark'))
            )
            """
        )
        connection.execute(
            "INSERT INTO appearance_settings (id, theme) VALUES (1, 'light')"
        )
        connection.execute(
            """
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (11, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """
        )
