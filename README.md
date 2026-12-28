# taskMy

<p align="center">
  <img src="BrandKit/Logo.png" alt="taskMy logo" width="220">
</p>

taskMy is a local-first desktop application for tasks, notes, elapsed time, and
personal gift lists. Its core features work offline, with data stored on your
computer in SQLite. The interface is in Brazilian Portuguese.

![Daily overview with the tasks of the next three days](docs/images/overview.png)

![Week view with the backlog and one column per day](docs/images/week.png)

The tasks in the screenshots are fictional.

## Project status

The desktop application implements task planning, notes, automatic elapsed time, gift
lists, local backups, and data transfer. Linux is the first target platform.
A standalone executable and Debian package can be built locally. Installation,
updates, and removal on a clean Ubuntu/Debian system still need acceptance
testing; no minimum distribution version is certified yet.

Each installation has its own database. No account or server is required, and
automatic synchronization between computers is outside the current scope.

## Features

| Area | Available behavior |
| --- | --- |
| Daily overview | Tasks for today and the next two days, distinct planning and deadline labels, upcoming birthdays, task counts, total elapsed time, and overdue or missed-planning lists. |
| Task planning | Separate backlog and archive views, week navigation, drag ordering, category and status filters, priorities, and deadlines. |
| Task details | Markdown descriptions, editable and reorderable checklists, explicit in-progress status, completion, reopening, and archive restoration. |
| Elapsed time | Automatic duration from creation until completion, displayed in days, hours, and minutes without start buttons or manual time fields. |
| Notes and search | Markdown notes, formatted preview, categories, pinning, archiving, file import/export, and global search that opens matching tasks and notes. |
| Gifts | A separate list per person in **Presentes**, with optional birthdays, gift names, links, observations, and embedded images. |
| Trash | Recoverable tasks, notes, gift ideas, and people, plus confirmed permanent deletion with protections for task time records. |
| Appearance and files | Light and dark themes, complete data exports, and Markdown task import with a preview before confirmation. |

The **Em andamento** card displays only the number of tasks marked as in
progress. This status is independent of elapsed time. **Pendentes** counts all
unfinished tasks, so it includes tasks in progress. Task names remain available
in the daily overview and attention lists.

Elapsed time includes waiting and periods when the application is closed. It
freezes when a task is completed. Reopening resumes the count from the original
creation date until the next completion. Planning and deadline dates do not
change this calculation. Previous session records remain in the database and
backups, but are not used for the displayed duration or task completion rules.
See the [automatic elapsed time decision](docs/adr/0012-automatic-task-elapsed-time.md).

Birthdays use day and month, without a birth year. The overview shows birthdays
from today through the next 30 days and opens the selected person's gift list.
Gift images are stored with the application data and included in backups and
complete exports. Opening an external gift link requires internet access.

## Data and backups

The default Linux database is `~/.local/share/taskMy/taskmy.sqlite3`. The path
respects `XDG_DATA_HOME` when set. Backups default to
`~/.local/share/taskMy/backups`; their destination can be changed in Settings.

Manual backups use versioned `.taskmy-backup` packages. Automatic backup checks
run at launch and while the application remains open, creating a copy when the
seven-day interval is due. Retention keeps the eight most recent automatic
copies without removing manual backups.

Restoration validates the selected package, asks for explicit confirmation,
creates a recovery backup of the current database, and then replaces it. It
rejects corrupted, incomplete, or unsupported newer packages. Restoration does
not merge databases.

Settings provides complete JSON exports and readable Markdown exports. Markdown
task import previews new tasks and subtasks before saving them together; it does
not replace existing tasks. A full database restoration requires a taskMy backup.

## Technology

- Python application and domain code in `backend/`.
- React and TypeScript interface in `frontend/`, built with Vite.
- PySide6 desktop shell with Qt WebEngine and Qt WebChannel.
- SQLite persistence, migrations, and local backup packages.

## Run the desktop application

Development requires Python 3.11 or newer, npm, and a supported Node.js version
(20.19 or newer within 20.x, or 22.12 or newer).

From the project root, create a Python environment, install the project, build
the frontend, and launch the application:

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
cd frontend
npm ci
npm run build
cd ..
PYTHONPATH=. .venv/bin/python -m backend.presentation.desktop
```

Rebuild the frontend after changing its source and restart taskMy to load the
updated application. The installed standalone executable does not require
Python, Node.js, or a local development server.

## Validation

Run the Python suite from the project root:

```bash
.venv/bin/python -m unittest discover -s tests -q
```

Desktop interface tests are opt-in. After building the frontend, include them
with:

```bash
TASKMY_RUN_UI_TESTS=1 QT_OPENGL=software QT_QUICK_BACKEND=software \
  .venv/bin/python -m unittest discover -s tests -q
```

The interface tests use Qt WebEngine and temporary SQLite databases. They do not
use your operational database. Run the frontend checks separately:

```bash
cd frontend
npm test
npm run build
```

## Linux distribution

From the project root, with the build prerequisites installed:

```bash
./scripts/build_linux_release.sh
./scripts/smoke_linux_release.sh
./scripts/build_debian_package.sh
```

The executable and Debian package are written to `dist/linux/`. See the
[Linux release guide](docs/linux-release.md) for prerequisites, installation,
data preservation, and the remaining distribution checks.

## UI prototype

The disposable interface prototype remains in `prototype/taskmy-ui/`. It does
not persist data and can be run separately:

```bash
cd prototype/taskmy-ui
npm ci
npm run dev
```

## Documentation

- [Project Context](docs/CONTEXT.md)
- [Specification](docs/Specification.md)
- [Documentation](docs/Documentation.md)
- [Design System](docs/design-system.md)
- [Architecture Decision Records](docs/adr/)
- [Markdown note format](docs/markdown-note-format.md)
- [Markdown task import](docs/markdown-task-format.md)
- [Gift lists and embedded images](docs/adr/0010-gift-lists-and-embedded-images.md)
- [Daily overview and birthdays](docs/adr/0011-daily-overview-and-birthdays.md)
- [Task workflow completion review](docs/mvp-completion-review.md)
- [Stability review and verification](docs/stability-review.md)
- [Linux release guide](docs/linux-release.md)
