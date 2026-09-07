import base64
import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QUrl, Slot
from PySide6.QtGui import QDesktopServices, QImageReader
from PySide6.QtWidgets import QFileDialog

from backend.application.gift_use_cases import GiftLists
from backend.domain.gift import InvalidGift, MAX_IMAGE_BYTES, decode_gift_image, validate_gift_link


def validate_image_pixels(data: bytes) -> None:
    buffer = QBuffer()
    buffer.setData(QByteArray(data))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer)
    size = reader.size()
    if (not size.isValid() or size.width() * size.height() > 20_000_000
            or reader.read().isNull()):
        raise InvalidGift("A imagem não pôde ser lida. Escolha PNG, JPEG ou WebP com até 20 milhões de pixels.")


def read_gift_image(path: Path) -> str:
    with path.open("rb") as source:
        data = source.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise InvalidGift("Escolha uma imagem de até 5 MB.")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        raise InvalidGift("Escolha uma imagem PNG, JPEG ou WebP válida.")
    validate_image_pixels(data)
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


class GiftBridge(QObject):
    """Desktop entry points for gift lists."""

    def __init__(self, gifts: GiftLists, dialog_parent=None):
        super().__init__()
        self.gifts = gifts
        self.dialog_parent = dialog_parent

    def _run(self, action):
        try:
            return json.dumps({"ok": True, **action()}, ensure_ascii=False)
        except InvalidGift as error:
            return json.dumps({"ok": False, "error": {
                "code": "invalid_gift", "message": str(error),
            }}, ensure_ascii=False)
        except (sqlite3.Error, OSError):
            return json.dumps({"ok": False, "error": {
                "code": "gift_storage_error",
                "message": "Não foi possível acessar os presentes. Tente novamente.",
            }}, ensure_ascii=False)

    @Slot(result=str)
    def list_people(self):
        return self._run(lambda: {"people": [asdict(person) for person in self.gifts.list_people()]})

    @Slot(int, str, result=str)
    @Slot(int, str, str, result=str)
    def save_person(self, person_id, name, birthday=""):
        return self._run(lambda: {"person": asdict(self.gifts.save_person(person_id, name, birthday))})

    @Slot(int, result=str)
    def list_gifts(self, person_id):
        return self._run(lambda: {"gifts": [asdict(gift) for gift in self.gifts.list_gifts(person_id)]})

    @Slot(int, int, str, str, str, str, result=str)
    def save_gift(self, gift_id, person_id, title, link, observation, image_data_url):
        def save():
            if image_data_url:
                validate_image_pixels(decode_gift_image(image_data_url))
            return {"gift": asdict(self.gifts.save_gift(
                gift_id, person_id, title, link, observation, image_data_url,
            ))}
        return self._run(save)

    @Slot(result=str)
    def choose_image(self):
        def choose():
            path, _ = QFileDialog.getOpenFileName(
                self.dialog_parent, "Escolher imagem do presente", "",
                "Imagens (*.png *.jpg *.jpeg *.webp)",
                options=QFileDialog.Option.DontUseNativeDialog,
            )
            return {"image": read_gift_image(Path(path)) if path else None}
        return self._run(choose)

    @Slot(str, result=str)
    def open_link(self, link):
        def open_url():
            validate_gift_link(link)
            if not link or not QDesktopServices.openUrl(QUrl(link)):
                raise InvalidGift("Não foi possível abrir o link no navegador.")
            return {}
        return self._run(open_url)

    @Slot(result=str)
    def list_trash(self):
        return self._run(lambda: {"items": [item.to_dict() for item in self.gifts.list_trash()]})

    @Slot(str, int, result=str)
    def move_to_trash(self, kind, item_id):
        return self._run(lambda: self.gifts.move_to_trash(kind, item_id) or {})

    @Slot(str, int, result=str)
    def restore_item(self, kind, item_id):
        return self._run(lambda: self.gifts.restore_item(kind, item_id) or {})

    @Slot(str, int, bool, result=str)
    def delete_item(self, kind, item_id, confirmed):
        return self._run(lambda: self.gifts.delete_item(kind, item_id, confirmed) or {})
