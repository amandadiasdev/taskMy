# Linux release bundle

This slice produces the first self-contained Linux executable for taskMy. It
validates the PySide6, Qt WebEngine, React, and SQLite distribution seam before
an installer format is selected.

## Build prerequisites

The development machine needs:

- Python 3.11 or newer;
- the project installed in `.venv`;
- Node.js and the frontend dependencies;
- network access during the first build so `pyside6-deploy` can install its
  pinned Nuitka and `patchelf` dependencies in `.venv`.

These tools are build-time dependencies. The generated executable does not
require Python, Node.js, Vite, or a local server on the user's computer.

## Build

Run from the project root:

```bash
./scripts/build_linux_release.sh
```

The script builds the Vite frontend, creates the release output directory, and
runs `pyside6-deploy` with a temporary copy of `pysidedeploy.spec`. The
temporary copy prevents local Python paths discovered by the deployment tool
from changing the versioned configuration.

The resulting executable is:

```text
dist/linux/taskMy.bin
```

## Smoke test

After building, run:

```bash
./scripts/smoke_linux_release.sh
```

The smoke test copies the executable to a temporary directory, opens it with
software rendering, waits for the desktop event loop, and verifies that the
application creates an isolated SQLite database. It uses the real executable,
Qt WebEngine, frontend files, and database without mocks.

## Debian package

After building the executable, run `./scripts/build_debian_package.sh`.
The result is `dist/linux/taskmy_0.1.0_amd64.deb` on an x86-64 build machine.
The package includes the executable under `/opt/taskmy`, a `/usr/bin/taskmy`
launcher, desktop entry, and application icons. It declares native runtime
libraries as package dependencies and does not require Python or Node.js.

Open the package in the system's graphical package installer to install it.
Launch taskMy from the application menu. To update, close taskMy and install the
newer package. Database migrations run on the next launch. Remove taskMy through
the system package manager to uninstall the program. User data and backups under
`~/.local/share/taskMy` remain untouched, including when purging the package.

## Validation boundary

The executable and package are built locally. An isolated extraction verifies
that the packaged executable opens and creates its own database without the
source checkout or development Python on its path. This does not replace testing
installation, updates, graphical launcher registration, and removal on a clean
supported Ubuntu/Debian system. No minimum distribution version is certified yet.
