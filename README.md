# taskMy

<p align="center">
  <img src="BrandKit/Logo.png" alt="taskMy logo" width="220">
</p>

taskMy is a local-first desktop application for managing tasks, notes, time tracking, and personal organization.

https://github.com/user-attachments/assets/4187780a-a9e1-40cc-951e-95d2d1b81492

[Animation file](BrandKit/gif-taskmy.mp4)

## Project status

The MVP is under active development through small vertical slices. The desktop
application connects the approved weekly planning screen to a layered Python
core, a local SQLite database, and a PySide6 shell.

Implemented flows include adding and completing tasks, editable task details,
weekly planning, subtasks, priorities, planned and actual time, categories,
work sessions, Markdown notes, note file transfer, and global search across
tasks and notes. The dashboard puts today's tasks and the next two days first,
with distinct planning and deadline labels, followed by birthdays in the next
30 days. Task summaries, attention states, tracked time, and the active work
session remain available below. Task descriptions
preserve Markdown text in local storage. Tasks and notes can also be moved to a
recoverable trash and restored without losing their persisted data.
Versioned local backups can be created manually, and an automatic backup check
runs at launch and while the application remains open. Automatic retention
keeps the eight most recent weekly copies without removing manual backups.
The Backups settings screen validates a selected package before restoration,
requires explicit replacement confirmation, preserves the current database in
a recovery backup, and rejects corrupted, incomplete, or newer packages.

The workspace also provides separate backlog and archive views, week navigation,
persistent ordering, checklist editing, paused/resumed sessions, manual time
corrections, confirmed permanent deletion, complete exports, and previewed
Markdown task import. Search and dashboard items open their associated records.
See the [completion review](docs/mvp-completion-review.md) for the verification
scope and the [Linux release guide](docs/linux-release.md) for packaging.

The **Presentes** tab keeps a separate gift list for each person, with an optional
birthday (day and month). The dashboard opens the birthday person's list directly.
Gift ideas include names,
links, observations, and embedded images. Lists and ideas can be recovered from
Trash, and images are included in local backups and full JSON exports.
See the [gift lists decision](docs/adr/0010-gift-lists-and-embedded-images.md).
See the [daily overview and birthday rules](docs/adr/0011-daily-overview-and-birthdays.md).

The disposable UI prototype remains available under `prototype/taskmy-ui/`.

## Technical direction

- Python core
- React and TypeScript frontend
- PySide6 desktop shell
- SQLite local storage
- Linux as the first target platform

## Run the prototype

```bash
cd prototype/taskmy-ui
npm install
npm run dev
```

The prototype is intentionally temporary and does not persist data.

## Run the desktop slice

Create a Python environment, install the project, and build the frontend:

```bash
python -m venv .venv
.venv/bin/pip install -e .
cd frontend
npm install
npm run build
cd ..
PYTHONPATH=. .venv/bin/python -m backend.presentation.desktop
```

The desktop slice stores its SQLite database in the Linux application data
directory, normally `~/.local/share/taskMy/taskmy.sqlite3`.
The default backup directory is `~/.local/share/taskMy/backups` and can be
changed from the Backups settings screen.

## Documentation

- [Project Context](docs/CONTEXT.md)
- [Specification](docs/Specification.md)
- [Documentation](docs/Documentation.md)
- [Design System](docs/design-system.md)
- [Architecture Decision Records](docs/adr/)
- [Markdown note format](docs/markdown-note-format.md)
- [Stability review and verification](docs/stability-review.md)
