# Stability review

Reviewed on 2026-09-06. Scope: the taskMy desktop application, its Python
layers, React interface, database migrations, note transfer, backups, and
release configuration. The disposable prototype is separate from the desktop
runtime.

## Corrected behavior

| Area | Failure reproduced | Correction and regression coverage |
| --- | --- | --- |
| SQLite connections | Leaving a connection block kept the database connection open. | Connections now close after commit or rollback, including backup readers and snapshots. Covered by `test_connection_is_closed_after_commit_or_rollback`. |
| Schema migration | An interrupted migration left a new column behind and failed on retry. | Initialization begins an explicit transaction before schema changes. Covered by `test_interrupted_migration_can_be_retried_without_partial_schema`. |
| Backup validation | A package with missing columns could replace the current database. | Validate columns for each supported schema version, foreign references, the active-session index, and required appearance settings before replacement. Covered by `test_backup_validation.py`. |
| Backup metadata | Missing fields and invalid timestamps could escape as unexpected exceptions. | Validate manifest types, required fields, versions, and timezone information. Valid version 1 backups still restore and migrate. |
| Restored interface | Tasks, categories, and theme remained from the previous database after restoration. | Clear old selections and reload application data and appearance. Covered by `test_restoration_refreshes_tasks_categories_and_theme`. |
| Note references | An archived category or trashed linked task blocked text editing. | Preserve existing references while continuing to reject new associations with inactive items. Covered by `test_edit_preserves_existing_inactive_references`. |
| Note drafts | Pinning replaced unsaved text with the saved version. | Update note metadata without replacing the draft. Covered by `test_pinning_preserves_the_unsaved_note_text`. |
| Repeated note submission | Two rapid submissions created two notes. | Guard in-flight saves and suspend editor interaction until the response arrives. Covered by `test_repeated_submit_creates_only_one_note`. |
| Leaving the note editor | Navigation silently discarded unsaved text. | Ask before discarding a draft through navigation, archival, or trash actions. Covered by `test_leaving_notes_keeps_the_draft_when_discard_is_cancelled`. |
| Trashed tasks | Planning, deadlines, and subtask actions still modified trashed tasks by identifier. | Ordinary repository actions require an active task. Covered by `test_normal_actions_cannot_modify_a_trashed_task`. |
| Calendar dates | UTC conversion changed the local calendar date near midnight. | Format calendar dates using local date components. Covered in Sao Paulo, Tokyo, and UTC by `dates.test.mjs`. |
| Desktop responses | Invalid JSON and transport exceptions escaped handlers that expected a result. | Return a structured failure that existing handlers display. Covered by `bridge.test.mjs`. |

Duplicate appearance initialization and channel registration were removed from
the desktop entry point. The frontend document language now matches its
Portuguese interface.

## Validation

- Complete Python suite: 112 tests passed, including 10 Qt WebEngine interface
  tests, with no skipped tests.
- Frontend tests: all three test files passed.
- TypeScript checking and Vite production build passed.
- Python compilation and shell syntax checks passed.
- Graphify code graph updated without model calls.
- Desktop entry point stayed running during an isolated startup check, created
  an intact schema version 11 database, and produced an automatic backup.

The regression scenarios use temporary SQLite databases and backup files.
Qt tests ran with software rendering outside the restricted execution sandbox.
Qt emitted graphics and page-cleanup warnings, but all interface assertions
passed. These automated tests do not replace interactive release testing on a
clean supported Linux installation.

The source changes and frontend build are local. The packaged Linux executable
was not rebuilt or published. Pre-existing editor, stylesheet, and specification
changes were preserved. No commit or push was made.

Draft protection covers in-application navigation. Unsaved text still depends
on explicit saving before closing the native window or terminating the process.
Large-database backup responsiveness also remains unmeasured because backups
currently run on the desktop event thread.

## Run the checks

From the project root:

```bash
.venv/bin/python -m unittest discover -s tests -q
npm --prefix frontend test
npm --prefix frontend run build
TASKMY_RUN_UI_TESTS=1 QT_OPENGL=software QT_QUICK_BACKEND=software \
  .venv/bin/python -m unittest discover -s tests -q
```

The last command includes the real Qt interface and requires an environment
that permits Chromium subprocesses. Build the frontend before running it.
