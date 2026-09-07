# Daily overview and birthdays

Status: Implemented

The dashboard now prioritizes today and the next two calendar days. It includes
tasks whose planned date or final deadline matches each day, including Sundays.
These labels stay distinct. A task matching both dates appears once in that day;
a task planned on one day and due on another can appear on both days.
Completed tasks remain visible with a completion label and follow open tasks.
Archived and trashed tasks stay outside the overview. Existing summaries and
attention lists remain below the daily sections. Selecting a task opens its
details through the existing navigation. The view refreshes every minute while
open and when revisited, using local calendar dates.

Gift people may have an optional annual birthday stored as MM-DD, without a
birth year or age. The gift form can add, edit, or clear the birthday. A partially
filled or impossible date is rejected. February 29 is supported; its occurrence
is shown on February 28 in non-leap years. The dashboard includes today through
30 days ahead, sorted by occurrence and then name. Trashed people are excluded.
Selecting a birthday opens that person's gift list. These are in-app reminders,
without system notifications, calendar integrations, or background services.

Schema version 14 adds the birthday column with a blank default and a date
constraint. Existing people and gift ideas are preserved. SQLite remains the
source of truth; birthdays are included in full JSON exports and local backups.
Version-aware backup validation requires the new column only for version 14
and later. Older supported backups remain migratable.

Validation uses real temporary SQLite databases and Qt WebChannel interfaces.
It covers three-day task grouping, year boundaries, leap-day birthdays,
invalid input, editing and clearing, migrations, backups, and dashboard links.
