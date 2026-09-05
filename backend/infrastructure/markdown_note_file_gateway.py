from __future__ import annotations

import json
from pathlib import Path

from backend.application.ports import (
    NoteDocument,
    UnsupportedNoteDocumentVersion,
)


class MarkdownNoteFileGateway:
    """Reads and writes taskMy note documents as UTF-8 Markdown files."""

    def read(self, path: str) -> NoteDocument:
        source = Path(path)
        markdown = source.read_text(encoding="utf-8")
        header_end = markdown.find("\n---\n", 4)

        if markdown.startswith("---\n") and header_end >= 0:
            metadata = self._parse_metadata(markdown[4:header_end])
            if metadata.get("taskmy") == "note":
                if metadata.get("version") != "1":
                    raise UnsupportedNoteDocumentVersion()
                title = json.loads(metadata["title"])
                if not isinstance(title, str):
                    raise ValueError("The note title must be text.")
                content_start = header_end + len("\n---\n")
                if markdown[content_start:].startswith("\n"):
                    content_start += 1
                return NoteDocument(
                    title=title,
                    content_markdown=markdown[content_start:],
                )

        return NoteDocument(
            title=source.stem,
            content_markdown=markdown,
        )

    def write(self, path: str, document: NoteDocument) -> str:
        destination = Path(path)
        if destination.suffix.lower() not in {".md", ".markdown"}:
            destination = destination.with_name(f"{destination.name}.md")

        title = json.dumps(document.title, ensure_ascii=False)
        markdown = (
            "---\n"
            "taskmy: note\n"
            "version: 1\n"
            f"title: {title}\n"
            "---\n\n"
            f"{document.content_markdown}"
        )
        destination.write_text(markdown, encoding="utf-8")
        return str(destination)

    @staticmethod
    def _parse_metadata(header: str) -> dict[str, str]:
        metadata: dict[str, str] = {}
        for line in header.splitlines():
            key, separator, value = line.partition(":")
            if separator:
                metadata[key.strip()] = value.strip()
        return metadata
