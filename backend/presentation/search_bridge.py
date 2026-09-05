from __future__ import annotations

import json

from backend.application.search_use_cases import GlobalSearch

try:
    from PySide6.QtCore import QObject, Slot
except ImportError:  # pragma: no cover - allows core bridge tests without Qt
    class QObject:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

    def Slot(*_args: object, **_kwargs: object):
        def decorator(function):
            return function

        return decorator


class SearchBridge(QObject):
    """Small JSON seam between React and the global search use case."""

    def __init__(self, global_search: GlobalSearch) -> None:
        super().__init__()
        self._global_search = global_search

    @Slot(str, result=str)
    def search(self, query: str) -> str:
        results = self._global_search.execute(query)
        return json.dumps(
            {
                "ok": True,
                "results": [result.to_dict() for result in results],
            },
            ensure_ascii=False,
        )


__all__ = ["SearchBridge"]
