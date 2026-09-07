from dataclasses import replace
from datetime import datetime, timezone

from backend.application.trash_use_cases import TrashItemView
from backend.domain.gift import GiftIdea, GiftPerson, InvalidGift
from backend.infrastructure.sqlite_database import SQLiteDatabase


class SQLiteGiftRepository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database
        database.initialize()

    def list_people(self) -> list[GiftPerson]:
        with self.database.connect() as connection:
            return [GiftPerson(**dict(row)) for row in connection.execute(
                "SELECT id, name, birthday FROM gift_people WHERE trashed_at IS NULL "
                "ORDER BY name COLLATE NOCASE, id"
            )]

    def save_person(self, person: GiftPerson) -> GiftPerson:
        with self.database.connect() as connection:
            if person.id == 0:
                cursor = connection.execute("INSERT INTO gift_people (name, birthday) VALUES (?, ?)", (person.name, person.birthday))
                return replace(person, id=int(cursor.lastrowid))
            cursor = connection.execute(
                "UPDATE gift_people SET name = ?, birthday = ? WHERE id = ? AND trashed_at IS NULL",
                (person.name, person.birthday, person.id),
            )
            if not cursor.rowcount:
                raise InvalidGift("A pessoa não foi encontrada.")
        return person

    def list_gifts(self, person_id: int) -> list[GiftIdea]:
        with self.database.connect() as connection:
            self._require_person(connection, person_id)
            return [GiftIdea(**dict(row)) for row in connection.execute(
                "SELECT id, person_id, title, link, observation, image_data_url "
                "FROM gift_ideas WHERE person_id = ? AND trashed_at IS NULL ORDER BY id DESC",
                (person_id,),
            )]

    @staticmethod
    def _require_person(connection, person_id):
        if not connection.execute(
            "SELECT 1 FROM gift_people WHERE id = ? AND trashed_at IS NULL", (person_id,),
        ).fetchone():
            raise InvalidGift("A pessoa não foi encontrada. Restaure a lista se ela estiver na lixeira.")

    def save_gift(self, gift: GiftIdea) -> GiftIdea:
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            self._require_person(connection, gift.person_id)
            values = (gift.title, gift.link, gift.observation, gift.image_data_url)
            if gift.id == 0:
                cursor = connection.execute(
                    "INSERT INTO gift_ideas (title, link, observation, image_data_url, person_id) "
                    "VALUES (?, ?, ?, ?, ?)", (*values, gift.person_id),
                )
                return replace(gift, id=int(cursor.lastrowid))
            cursor = connection.execute(
                "UPDATE gift_ideas SET title = ?, link = ?, observation = ?, image_data_url = ? "
                "WHERE id = ? AND person_id = ? AND trashed_at IS NULL",
                (*values, gift.id, gift.person_id),
            )
            if not cursor.rowcount:
                raise InvalidGift("O presente não foi encontrado nesta lista.")
        return gift

    def list_trash(self) -> list[TrashItemView]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT 'gift_person' AS kind, id, name AS title, trashed_at FROM gift_people "
                "WHERE trashed_at IS NOT NULL UNION ALL "
                "SELECT 'gift', g.id, g.title, g.trashed_at FROM gift_ideas g "
                "JOIN gift_people p ON p.id = g.person_id "
                "WHERE g.trashed_at IS NOT NULL AND p.trashed_at IS NULL ORDER BY trashed_at DESC"
            )
            return [TrashItemView(row["kind"], row["id"], row["title"],
                                  datetime.fromisoformat(row["trashed_at"])) for row in rows]

    def change_lifecycle(self, kind: str, item_id: int, action: str) -> None:
        tables = {"gift_person": "gift_people", "gift": "gift_ideas"}
        if kind not in tables or action not in {"trash", "restore", "delete"}:
            raise InvalidGift("Este tipo de item não pertence à aba Presentes.")
        table = tables[kind]
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,)).fetchone()
            if row is None or (row["trashed_at"] is None) != (action == "trash"):
                raise InvalidGift("O item não foi encontrado no estado esperado.")
            if kind == "gift":
                self._require_person(connection, row["person_id"])
            if action == "delete":
                connection.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
            else:
                timestamp = datetime.now(timezone.utc).isoformat() if action == "trash" else None
                connection.execute(f"UPDATE {table} SET trashed_at = ? WHERE id = ?", (timestamp, item_id))
