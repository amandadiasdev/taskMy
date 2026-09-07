# Workspace completion and paused work intervals

Status: Implemented

The existing architecture remains Python application use cases, SQLite
repositories, Qt WebChannel entry points, and React views.

WorkspaceActions adds the missing task ordering, checklist editing, task
archiving, category restoration, manual time editing, and confirmed deletion.
WorkspaceBridge exposes these operations without changing the existing bridge
constructors. DataTransfer separates checklist parsing and export formatting
from transactional database access and native file dialogs.

Schema version 12 adds task archive timestamps, interface onboarding state, and
work interval grouping. An existing database is migrated in a transaction.
Previous backup versions remain supported and are migrated after validation.

Each work_sessions row remains one continuous work interval. Pausing closes
that interval and marks it as paused. Resuming creates the next interval with
the same session_group_id and original historical category. Time between the
intervals is not counted. Ending a paused session clears its paused state;
an ended session cannot be resumed directly. Starting another session on the
same task requires ending or resuming its paused session first.

Manual interval edits preserve identifiers and historical categories. The
application rejects future dates, nonpositive durations, timezone-free values,
and overlap with any other task's intervals, including an active interval.
Overlap checks and writes execute together under a SQLite write transaction.

Task archiving preserves content, dates, checklists, and time records. Archived
tasks are listed separately and can be restored. Permanent deletion requires
confirmation and an item already in trash. Tasks with recorded time cannot be
permanently deleted. SQLite removes only a deleted task's relationship to a
note, preserving the note itself.
