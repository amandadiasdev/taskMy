# taskMy

<p align="center">
  <img src="BrandKit/Logo.png" alt="taskMy logo" width="220">
</p>

taskMy is a local-first desktop application for managing tasks, notes, time tracking, and personal organization.

## Project status

The first desktop vertical slice is under development on the
`feature/desktop-vertical-slice` branch. It connects the approved weekly
planning screen to a Python core, a local SQLite database, and a PySide6
desktop shell.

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
PYTHONPATH=. .venv/bin/python -m taskmy.presentation.desktop
```

The desktop slice stores its SQLite database in the Linux application data
directory, normally `~/.local/share/taskMy/taskmy.sqlite3`.

## Documentation

- [Project context](CONTEXT.md)
- [Specification](Specification.md)
- [Documentation](Documentation.md)
- [Design system](design-system.md)
- [Architecture Decision Records](docs/adr/)
- [Markdown note format](docs/markdown-note-format.md)
