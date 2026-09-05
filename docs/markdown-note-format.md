# Markdown note format

taskMy exports individual notes as UTF-8 Markdown files with a small,
versioned front matter block:

```md
---
taskmy: note
version: 1
title: "Architecture notes"
---

# Decision

Keep the layers independent.
```

The `title` value uses JSON string escaping so punctuation, quotation marks,
and Unicode characters remain valid. Everything after the front matter is the
note's Markdown content and is preserved during a round trip.

Plain Markdown files without taskMy front matter can also be imported. Their
file name, without the `.md` or `.markdown` extension, becomes the note title,
and their complete contents become the note body.

An imported note is created as an active, unpinned note without a category or
linked task. Those relationships use identifiers from one local database and
are intentionally not transferred by this single-note format.

This format is an export, not a backup. Importing creates a new note and never
replaces the local SQLite database. Files declaring an unsupported taskMy note
version are rejected before a note is persisted.
