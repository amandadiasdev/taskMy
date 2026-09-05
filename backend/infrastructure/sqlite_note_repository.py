from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from backend.domain.note import Note
from backend.infrastructure.sqlite_database import SQLiteDatabase


def _parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class SQLiteNoteRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self._database = database
        self._database.initialize()

    def create(self, note: Note) -> Note:
        created_at = note.created_at or datetime.now(timezone.utc)
        updated_at = note.updated_at or created_at
        with self._database.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO notes (
                    title,
                    content_markdown,
                    category_id,
                    task_id,
                    pinned,
                    archived,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    note.title,
                    note.content_markdown,
                    note.category_id,
                    note.task_id,
                    int(note.pinned),
                    int(note.archived),
                    created_at.isoformat(),
                    updated_at.isoformat(),
                ),
            )
        return Note(
            id=int(cursor.lastrowid),
            title=note.title,
            content_markdown=note.content_markdown,
            category_id=note.category_id,
            task_id=note.task_id,
            pinned=note.pinned,
            archived=note.archived,
            created_at=created_at,
            updated_at=updated_at,
            trashed_at=note.trashed_at,
        )

    def get(self, note_id: int) -> Note | None:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM notes WHERE id = ? AND trashed_at IS NULL",
                (note_id,),
            ).fetchone()
            return self._row_to_note(row) if row else None

    def get_trashed(self, note_id: int) -> Note | None:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM notes WHERE id = ? AND trashed_at IS NOT NULL",
                (note_id,),
            ).fetchone()
            return self._row_to_note(row) if row else None

    def list_notes(self, archived: bool = False) -> list[Note]:
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM notes
                WHERE archived = ? AND trashed_at IS NULL
                ORDER BY pinned DESC, updated_at DESC, id DESC
                """,
                (int(archived),),
            ).fetchall()
            return [self._row_to_note(row) for row in rows]

    def list_trashed(self) -> list[Note]:
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM notes
                WHERE trashed_at IS NOT NULL
                ORDER BY trashed_at DESC, id DESC
                """
            ).fetchall()
            return [self._row_to_note(row) for row in rows]

    def search_notes(
        self,
        query: str,
        archived: bool = False,
    ) -> list[Note]:
        escaped_query = (
            query.strip()
            .replace("!", "!!")
            .replace("%", "!%")
            .replace("_", "!_")
        )
        pattern = f"%{escaped_query}%"
        with self._database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM notes
                WHERE archived = ?
                  AND trashed_at IS NULL
                  AND (
                    title LIKE ? ESCAPE '!' COLLATE NOCASE
                    OR content_markdown LIKE ? ESCAPE '!' COLLATE NOCASE
                  )
                ORDER BY pinned DESC, updated_at DESC, id DESC
                """,
                (int(archived), pattern, pattern),
            ).fetchall()
            return [self._row_to_note(row) for row in rows]

    def update(self, note: Note) -> Note | None:
        if note.updated_at is None:
            raise ValueError("An updated note must have an update timestamp.")
        with self._database.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE notes
                SET title = ?,
                    content_markdown = ?,
                    category_id = ?,
                    task_id = ?,
                    pinned = ?,
                    archived = ?,
                    updated_at = ?,
                    trashed_at = ?
                WHERE id = ?
                """,
                (
                    note.title,
                    note.content_markdown,
                    note.category_id,
                    note.task_id,
                    int(note.pinned),
                    int(note.archived),
                    note.updated_at.isoformat(),
                    note.trashed_at.isoformat() if note.trashed_at else None,
                    note.id,
                ),
            )
        return note if cursor.rowcount else None

    @staticmethod
    def _row_to_note(row: sqlite3.Row) -> Note:
        return Note(
            id=row["id"],
            title=row["title"],
            content_markdown=row["content_markdown"],
            category_id=row["category_id"],
            task_id=row["task_id"],
            pinned=bool(row["pinned"]),
            archived=bool(row["archived"]),
            created_at=_parse_datetime(row["created_at"]),
            updated_at=_parse_datetime(row["updated_at"]),
            trashed_at=(
                _parse_datetime(row["trashed_at"])
                if row["trashed_at"]
                else None
            ),
        )
