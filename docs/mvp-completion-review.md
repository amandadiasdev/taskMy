# MVP completion review

Scope: the required first-version behavior in Specification.md. Later
improvements and optional features remain separate product scope.

## Gaps addressed

| Area | Implemented behavior | Verification |
| --- | --- | --- |
| Backlog and weeks | Dedicated backlog, previous/current/next week, category and status filters, title/priority/deadline sorting, drag movement and persistent order | SQLite integration and Qt interface |
| Task details | Arbitrary planned date, planning/deadline conflict warning, Markdown description preview, timestamps, explicit in-progress status, completion and reopening | Application tests and Qt interface |
| Checklist | Edit, remove, reorder, append after reordering; reopen a completed task before changing checklist progress | SQLite integration and Qt interface |
| Work sessions | Pause, resume, end paused sessions, live elapsed display, history, manual addition and correction, historical category preservation, overlap rejection | Real SQLite and Qt interface |
| Archive | Archive/restore tasks and restore categories; archived tasks cannot start timers | Application tests and Qt interface |
| Search and dashboard | Open matching tasks and notes, including tasks planned in older weeks; open attention and active-session tasks | Real bridge and Qt interface |
| Notes | Category filter, opening global search results, existing editor and file transfer preserved | Existing notes tests and Qt interface |
| Trash | Confirmed permanent deletion, protection for tasks with time, preserved linked note content | SQLite integration |
| Files | Previewed transactional checklist import, complete JSON export, readable task/note Markdown export, native file pickers | File tests and real Qt dialogs |
| Settings | Backup folder/file selection, application version, onboarding, documented keyboard shortcuts | Qt interface and persistence |
| Distribution | Self-contained executable and Debian package with launcher and icons; package removal preserves application data | Build, package inspection, isolated executable smoke |

## Verification results

- Full Python suite with desktop checks enabled: 131 tests passed, none skipped.
- Frontend tests: 3 test files passed.
- TypeScript and Vite production build passed.
- Python bytecode compilation and `git diff --check` passed.
- Graphify code graph refreshed using AST extraction.
- Self-contained Linux executable built and opened with an isolated database.
- Debian package inspected and extracted: executable hash matched the build,
  launcher and seven icons present, no user-data directories packaged.
- Extracted executable migrated a seeded schema 11 database to schema 12,
  preserved its task, and passed SQLite integrity_check with development
  Python variables removed from its environment.

## Verification boundary

Tests use temporary SQLite databases and files, not the user's operational
database. Desktop interface checks run with Qt WebEngine and software rendering
in offscreen mode. They verify actual Python/React communication, controls,
persistence, and file dialogs, but do not certify every graphics driver.

The local launcher points at this checkout. Closing and reopening taskMy loads
the rebuilt frontend and updated Python code. Existing local changes have been
preserved. No commit, push, or system package installation is part of this review.

Installation, upgrade, and uninstallation through a graphical package manager
on a clean Ubuntu/Debian machine remain external acceptance checks. The generated
package can be inspected and extracted locally without changing the host system.
