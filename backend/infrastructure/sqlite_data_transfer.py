from datetime import datetime, timezone
from pathlib import Path

from backend import __version__
from backend.infrastructure.sqlite_database import SQLiteDatabase, LATEST_SCHEMA_VERSION


class SQLiteDataTransferRepository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database

    def validate_export_path(self, path: Path) -> None:
        if path.resolve() == self.database.path.resolve() or (
            path.exists() and path.samefile(self.database.path)
        ):
            raise ValueError("Escolha um arquivo de exportação diferente da base de dados.")

    def snapshot(self) -> dict:
        tables = {}
        with self.database.connect() as connection:
            connection.execute("BEGIN")
            for table in ("tasks", "subtasks", "work_sessions", "categories", "notes", "backup_settings", "appearance_settings", "interface_settings", "schema_migrations", "gift_people", "gift_ideas"):
                tables[table] = [dict(row) for row in connection.execute(f"SELECT * FROM {table}")]
        return {"formatVersion": 1, "applicationVersion": __version__, "schemaVersion": LATEST_SCHEMA_VERSION,
                "exportedAt": datetime.now(timezone.utc).isoformat(), "tables": tables}

    def import_tasks(self, records: list[dict]) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            for record in records:
                cursor = connection.execute(
                    "INSERT INTO tasks (title, description, status, planned_date, created_at, completed_at, sort_order) "
                    "VALUES (?, ?, ?, ?, ?, ?, (SELECT COALESCE(MAX(sort_order), -1) + 1 FROM tasks))",
                    (record["title"], record["description"] or None,
                     "completed" if record["completed"] else "not_started", record["plannedDate"], now, now if record["completed"] else None),
                )
                for index, subtask in enumerate(record["subtasks"]):
                    connection.execute("INSERT INTO subtasks (task_id, title, completed, sort_order) VALUES (?, ?, ?, ?)",
                                       (cursor.lastrowid, subtask["title"], int(subtask["completed"]), index))
        return len(records)
