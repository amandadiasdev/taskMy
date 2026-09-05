from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
import re


class CategoryDomainError(ValueError):
    """Base error for invalid category data or state."""


class EmptyCategoryName(CategoryDomainError):
    """Raised when a category does not have a meaningful name."""


class InvalidCategoryColor(CategoryDomainError):
    """Raised when a category color is not a six-digit hexadecimal value."""


class InvalidCategoryEmoji(CategoryDomainError):
    """Raised when a category emoji is empty or unexpectedly long."""


class DuplicateCategoryName(CategoryDomainError):
    """Raised when a category name is already in use."""


_HEX_COLOR_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")


@dataclass(frozen=True, slots=True)
class Category:
    id: int
    name: str
    color: str
    emoji: str = "📁"
    archived: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.id < 0:
            raise CategoryDomainError(
                "A category identifier cannot be negative."
            )
        if not self.name.strip():
            raise EmptyCategoryName()
        if not _HEX_COLOR_PATTERN.fullmatch(self.color):
            raise InvalidCategoryColor()
        if not self.emoji.strip() or len(self.emoji) > 8:
            raise InvalidCategoryEmoji()

    @classmethod
    def create(
        cls,
        name: str,
        color: str,
        emoji: str = "📁",
    ) -> Category:
        now = datetime.now(timezone.utc)
        return cls(
            id=0,
            name=name.strip(),
            color=color.upper(),
            emoji=emoji.strip(),
            created_at=now,
            updated_at=now,
        )

    def rename(self, name: str) -> Category:
        if not name.strip():
            raise EmptyCategoryName()
        return replace(
            self,
            name=name.strip(),
            updated_at=datetime.now(timezone.utc),
        )

    def recolor(self, color: str) -> Category:
        normalized_color = color.upper()
        if not _HEX_COLOR_PATTERN.fullmatch(normalized_color):
            raise InvalidCategoryColor()
        return replace(
            self,
            color=normalized_color,
            updated_at=datetime.now(timezone.utc),
        )

    def change_emoji(self, emoji: str) -> Category:
        normalized_emoji = emoji.strip()
        if not normalized_emoji or len(normalized_emoji) > 8:
            raise InvalidCategoryEmoji()
        return replace(
            self,
            emoji=normalized_emoji,
            updated_at=datetime.now(timezone.utc),
        )

    def archive(self) -> Category:
        return replace(
            self,
            archived=True,
            updated_at=datetime.now(timezone.utc),
        )
