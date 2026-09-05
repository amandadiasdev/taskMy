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
tasks and notes. A local dashboard summarizes pending and completed tasks,
attention states, tracked time, and the active work session. Task descriptions
preserve Markdown text in local storage. Tasks and notes can also be moved to a
recoverable trash and restored without losing their persisted data.
Versioned local backups can be created manually, and an automatic backup check
runs at launch and while the application remains open. Automatic retention
keeps the eight most recent weekly copies without removing manual backups.
The Backups settings screen validates a selected package before restoration,
requires explicit replacement confirmation, preserves the current database in
a recovery backup, and rejects corrupted, incomplete, or newer packages.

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
