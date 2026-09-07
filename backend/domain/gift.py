import base64
import binascii
from dataclasses import dataclass
from calendar import monthrange
from datetime import date
from urllib.parse import urlsplit


MAX_IMAGE_BYTES = 5 * 1024 * 1024


def validate_gift_link(link: str) -> None:
    if not link:
        return
    try:
        parsed = urlsplit(link)
        valid = (parsed.scheme in {"http", "https"} and parsed.hostname
                 and not parsed.username and not parsed.password
                 and not any(character.isspace() or ord(character) < 32 for character in link))
        parsed.port
    except ValueError:
        valid = False
    if not valid:
        raise InvalidGift("Use um link completo começando com https:// ou http://.")


def decode_gift_image(data_url: str) -> bytes:
    if not data_url:
        return b""
    if len(data_url) > MAX_IMAGE_BYTES * 4 // 3 + 100:
        raise InvalidGift("Escolha uma imagem de até 5 MB.")
    try:
        prefix, encoded = data_url.split(",", 1)
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise InvalidGift("Escolha uma imagem PNG, JPEG ou WebP válida.") from None
    valid = (
        (prefix == "data:image/png;base64" and data.startswith(b"\x89PNG\r\n\x1a\n"))
        or (prefix == "data:image/jpeg;base64" and data.startswith(b"\xff\xd8\xff"))
        or (prefix == "data:image/webp;base64" and data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    )
    if not valid or len(data) > MAX_IMAGE_BYTES:
        raise InvalidGift("Escolha uma imagem PNG, JPEG ou WebP válida, de até 5 MB.")
    return data


class InvalidGift(ValueError):
    """A gift list contains invalid user input."""


@dataclass(frozen=True, slots=True)
class GiftPerson:
    id: int
    name: str
    birthday: str = ""

    def __post_init__(self):
        if not self.name.strip():
            raise InvalidGift("Informe o nome da pessoa.")
        if self.birthday:
            try:
                parsed = date.fromisoformat(f"2000-{self.birthday}")
                if parsed.strftime('%m-%d') != self.birthday:
                    raise ValueError()
            except ValueError:
                raise InvalidGift("Informe um dia e mês válidos para o aniversário.") from None

    def next_birthday(self, today: date) -> date | None:
        if not self.birthday:
            return None
        month, day = map(int, self.birthday.split('-'))
        occurrence = date(today.year, month, min(day, monthrange(today.year, month)[1]))
        if occurrence < today:
            year = today.year + 1
            occurrence = date(year, month, min(day, monthrange(year, month)[1]))
        return occurrence


@dataclass(frozen=True, slots=True)
class GiftIdea:
    id: int
    person_id: int
    title: str
    link: str = ""
    observation: str = ""
    image_data_url: str = ""

    def __post_init__(self):
        if not self.title.strip():
            raise InvalidGift("Informe o nome do presente.")
        validate_gift_link(self.link)
        decode_gift_image(self.image_data_url)
