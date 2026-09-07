from typing import Protocol

from backend.domain.gift import GiftIdea, GiftPerson, InvalidGift
from backend.application.trash_use_cases import TrashItemView


class GiftRepository(Protocol):
    def list_people(self) -> list[GiftPerson]: ...
    def save_person(self, person: GiftPerson) -> GiftPerson: ...
    def list_gifts(self, person_id: int) -> list[GiftIdea]: ...
    def save_gift(self, gift: GiftIdea) -> GiftIdea: ...
    def list_trash(self) -> list[TrashItemView]: ...
    def change_lifecycle(self, kind: str, item_id: int, action: str) -> None: ...


class GiftLists:
    """Public operations for people's gift lists."""

    def __init__(self, repository: GiftRepository):
        self.repository = repository

    def list_people(self) -> list[GiftPerson]:
        return self.repository.list_people()

    def save_person(self, person_id: int, name: str, birthday: str = "") -> GiftPerson:
        if person_id < 0:
            raise InvalidGift("A pessoa não foi encontrada.")
        return self.repository.save_person(GiftPerson(person_id, name.strip(), birthday))

    def list_gifts(self, person_id: int) -> list[GiftIdea]:
        return self.repository.list_gifts(person_id)

    def save_gift(self, gift_id: int, person_id: int, title: str, link: str,
                  observation: str, image_data_url: str) -> GiftIdea:
        return self.repository.save_gift(GiftIdea(
            gift_id, person_id, title.strip(), link.strip(), observation, image_data_url,
        ))

    def list_trash(self) -> list[TrashItemView]:
        return self.repository.list_trash()

    def move_to_trash(self, kind: str, item_id: int) -> None:
        self.repository.change_lifecycle(kind, item_id, "trash")

    def restore_item(self, kind: str, item_id: int) -> None:
        self.repository.change_lifecycle(kind, item_id, "restore")

    def delete_item(self, kind: str, item_id: int, confirmed: bool) -> None:
        if not confirmed:
            raise InvalidGift("Confirme a exclusão permanente. Esta ação não pode ser desfeita.")
        self.repository.change_lifecycle(kind, item_id, "delete")
