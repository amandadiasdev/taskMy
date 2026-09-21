# Automatic task elapsed time

Status: Implemented

The requested time model is calendar elapsed time from task creation until
completion. It replaces manual session controls, pause/resume, interval editing,
and planned-duration fields in the desktop interface. Dates for planning and
deadlines keep their existing purpose.

For an unfinished task, duration is the current instant minus `created_at`.
For a completed task, it is `completed_at` minus `created_at`. The result is
clamped at zero if the computer clock has moved backward. Missing historical
creation or completion dates are displayed as unavailable instead of invented.
The calculation includes waiting and periods when the application is closed.
It does not measure focused work or exclude nights and weekends.

Completion stores its timestamp and freezes the result. Reopening clears the
completion timestamp and resumes from the original creation date. A later
completion freezes the new total. Task status remains independent: marking a
task in progress is optional and does not start or reset this calculation.

The task card and details show days, hours, and minutes. Details show creation
and completion dates without clock times. The dashboard sums elapsed durations
of the visible, non-archived, non-trashed tasks; durations with unavailable dates
do not contribute to the sum. Multiple unfinished tasks accrue time together.
Open views refresh their duration once per minute.

Existing session rows and planned-duration values are preserved for historical
exports and backup compatibility. Legacy domain and bridge operations remain
available for compatibility, but the desktop no longer exposes them. Active
legacy sessions do not block completion, archiving, or moving a task to trash.
Existing protection against permanently deleting historical work records stays
in place. No database migration or data deletion is required.

This decision supersedes the manual time requirements in Specification.md
(FR-TIM-01 through FR-TIM-11 and related session flows), the time indicators in
FR-REP-04/05, and the session-control interface described in ADR 0009. Earlier
documents and completion reviews describe historical versions where they differ.

Validation covers elapsed duration with real temporary SQLite persistence,
completion and reopening, legacy sessions, unavailable dates, duration formatting,
and desktop interaction without session or manual-hour controls.
