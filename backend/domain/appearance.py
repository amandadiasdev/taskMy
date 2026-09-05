from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum


class Theme(str, Enum):
    LIGHT = "light"
    DARK = "dark"


class InvalidTheme(ValueError):
    """Raised when an unsupported appearance theme is selected."""


@dataclass(frozen=True, slots=True)
class AppearanceSettings:
    theme: Theme = Theme.LIGHT

    def change_theme(self, theme: str) -> AppearanceSettings:
        try:
            selected_theme = Theme(theme)
        except ValueError as error:
            raise InvalidTheme() from error
        return replace(self, theme=selected_theme)
