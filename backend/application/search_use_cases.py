from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from backend.application.ports import (
    NoteSearchRepository,
    TaskSearchRepository,
)


@dataclass(frozen=True, slots=True)
class SearchResultView:
    kind: str
    item_id: int
    title: str

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "id": self.item_id,
            "title": self.title,
        }


class SearchSource(Protocol):
    """Source that contributes results to the global search."""

    def search(self, query: str) -> list[SearchResultView]:
        ...


class TaskSearchSource:
    def __init__(self, repository: TaskSearchRepository) -> None:
        self._repository = repository

    def search(self, query: str) -> list[SearchResultView]:
        return [
            SearchResultView(kind="task", item_id=task.id, title=task.title)
            for task in self._repository.search_tasks(query)
        ]


class NoteSearchSource:
    def __init__(self, repository: NoteSearchRepository) -> None:
        self._repository = repository

    def search(self, query: str) -> list[SearchResultView]:
        return [
            SearchResultView(kind="note", item_id=note.id, title=note.title)
            for note in self._repository.search_notes(query)
        ]


class GlobalSearch:
    def __init__(self, sources: Sequence[SearchSource]) -> None:
        self._sources = tuple(sources)

    def execute(self, query: str) -> list[SearchResultView]:
        normalized_query = query.strip()
        if not normalized_query:
            return []

        return [
            result
            for source in self._sources
            for result in source.search(normalized_query)
        ]


__all__ = [
    "GlobalSearch",
    "NoteSearchSource",
    "SearchResultView",
    "SearchSource",
    "TaskSearchSource",
]
