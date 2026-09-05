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

## Current boundary

This artifact is a distribution bundle, not the final installer. The following
work remains for the installation phase:

- select and build the Ubuntu and Debian-compatible installer format;
- register the desktop entry and icon during installation;
- validate installation on a clean supported Linux system;
- validate manual update and data preservation;
- provide a clear uninstall flow that preserves user data by default.
