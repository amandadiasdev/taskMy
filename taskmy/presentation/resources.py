from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DesktopResources:
    root: Path

    @classmethod
    def from_module_file(cls, module_file: str | Path) -> DesktopResources:
        return cls(Path(module_file).resolve().parents[2])

    @property
    def frontend_index(self) -> Path:
        return self.root / "frontend" / "dist" / "index.html"

    @property
    def application_icon(self) -> Path:
        return (
            self.root
            / "packaging"
            / "linux"
            / "icons"
            / "hicolor"
            / "512x512"
            / "apps"
            / "taskmy.png"
        )
