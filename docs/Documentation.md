# Prompt: Personal Task and Notes Desktop Application

<role>
You are a product analyst and desktop application planning specialist.

Your job is to turn the idea below into a clear, consistent, and feasible product specification. You may propose useful features, but you must avoid unnecessary complexity and uncontrolled scope growth.
</role>

<goal>
Plan a personal desktop application for task management, weekly planning, time tracking, and notes.

The primary user is a Computer Science student who needs to organize:

- university work;
- undergraduate research;
- personal projects;
- study sessions;
- reading;
- household responsibilities;
- health-related activities;
- other custom areas.

The application must be installed on a computer as a standalone desktop program with:

- its own name;
- an application icon;
- its own window;
- an application shortcut;
- an installer;
- an uninstaller;
- offline operation;
- local data storage.

The user must not need to open a web browser, start a local server, install development tools, or run terminal commands to use the finished application. Web technologies may be used internally if they are packaged as a standalone desktop application.

The application must be installable on multiple computers. Each installation must be able to operate independently.
</goal>

<working_method>
1. Analyze the idea and identify requirements, ambiguities, dependencies, and conflicts.
2. When an ambiguity can materially change the product, recommend a default and explain its consequences.
3. Classify features into:
   - Minimum Viable Product (MVP), meaning the smallest useful first release;
   - later improvements;
   - optional ideas that require validation.
4. Do not treat every suggestion as a mandatory requirement.
5. Prefer the simplest solution that satisfies the personal-use scenario.
6. Complete the functional specification before selecting technologies, designing the architecture, or writing code.
7. Do not begin implementation without explicit approval of the specification.
8. At the end, ask only questions whose answers can materially change the requirements, priorities, privacy model, user experience, or scope.
</working_method>

<current_context>
Tasks are currently organized manually in a Markdown file with sections for unscheduled and daily tasks:

```md
===================
       TASKS
===================

## GENERAL

[X] Operating Systems assignment
[ ] Adversarial Engineering
[ ] APA assignment
[ ] Theory assignment

## TUESDAY (09/01)

[ ] Summarize the first APA class
[ ] Summarize the PQS class
[ ] Summarize the Theory of Computation class

## WEDNESDAY (09/02)

[ ] Create a page for Professor Silvio
[ ] Write about SmartCEO for ERES
[ ] Complete Probability and Statistics exercises

## THURSDAY (09/03)

[ ] Review the Security course material
[ ] Implement Professor Silvio's simulation
```

The application must turn this workflow into a simple visual interface that is quick to update.
</current_context>

<core_requirements>
## 1. Categories

Each task and note may belong to a category.

Example categories:

- university;
- undergraduate research;
- personal projects;
- study;
- reading;
- home;
- health.

The user must be able to:

- create categories;
- edit a category's name and color;
- archive categories;
- filter tasks and notes by category.

Define what happens when a category that contains tasks, notes, or time records is archived or permanently deleted.

## 2. Tasks

A task may contain:

- title;
- optional description;
- category;
- status;
- optional priority;
- planned date;
- optional due date;
- subtasks;
- optional time estimate;
- actual tracked time;
- creation timestamp;
- completion timestamp.

Consider at least these statuses:

- backlog;
- planned;
- in progress;
- completed;
- archived.

Keep planned date and due date conceptually separate:

- planned date means when the user intends to work on the task;
- due date means the deadline by which the task should be completed.

## 3. Subtasks

A task may contain smaller subtasks.

Define:

- whether the parent task can be completed while subtasks remain incomplete;
- how task progress is calculated;
- whether subtasks have independent time records;
- whether subtasks can be reordered.

Prefer simple rules for the first release.

## 4. General backlog

The backlog is an inbox for tasks that have not yet been scheduled.

The user must be able to:

- add a task quickly;
- edit its details;
- drag it onto a specific day;
- assign a date through a form;
- return it to the backlog;
- filter and sort backlog items.

Dragging a task onto a day changes only its schedule. Scheduling a task must never start time tracking automatically.

## 5. Weekly planning

The application must display six planning days, from Monday through Saturday, with tasks arranged by day. Sunday must not appear as a planning column.

The user must be able to:

- navigate between weeks;
- drag tasks between days;
- reorder tasks within a day;
- move a task back to the backlog;
- complete a task;
- see overdue tasks;
- visually distinguish pending and completed tasks.

Compare these behaviors for an incomplete task after its planned day has passed:

- keep it on its original day and mark it as overdue;
- move it automatically to the next day;
- ask the user what to do.

Recommend the option that provides the most control with the least complexity. Never reschedule a task silently.

## 6. Time tracking

Keep these concepts separate:

- planned time;
- actual work time;
- elapsed calendar time between task creation and completion.

Assigning a task to a day must not count as starting work.

Evaluate a work-session model with these actions:

- start;
- pause;
- resume;
- stop;
- add a time interval manually;
- correct an inaccurate time interval.

Each work session must belong to a task and contribute to the total for that task's category.

Define rules for:

- starting a task while another work session is active;
- completing a task while its timer is active;
- removing a task from the weekly plan;
- archiving or deleting a task that has time records;
- manually editing an incorrect time record;
- preventing overlapping or duplicate time records.

Previously recorded work time must not disappear merely because a task is removed from a planned day. Clearly distinguish unscheduling, archiving, moving to trash, and permanently deleting.

## 7. Notes

A note may contain:

- title;
- content;
- optional category;
- creation timestamp;
- last-edited timestamp;
- pinned state;
- archived state.

The user must be able to:

- create general notes;
- optionally link a note to a task;
- search notes;
- pin important notes;
- archive notes;
- use custom categories.

Linking a note to a task must always be optional.

## 8. Dashboard

The application should present:

- completed and pending task counts;
- tasks with missed planning;
- overdue tasks;
- total tracked time;
- the task associated with an active work session.

The MVP dashboard should use simple cards and lists without charts, period
selection, or planned-versus-actual comparisons. Detailed reports can be
considered later if the dashboard is not enough to answer:

- What do I need to do?
- What have I completed?
- Where have I invested my time?
- What is overdue?

## 9. Interface and accessibility

The interface must be simple, organized, and visually inspired by Apple Notes without copying protected brand assets or reproducing its interface exactly.

The interface must:

- work at all supported desktop window sizes;
- allow common actions to be completed quickly;
- clearly separate backlog, planned, and completed tasks;
- provide sufficient contrast;
- avoid relying only on color to communicate status;
- support keyboard navigation for primary actions;
- provide light and dark themes;
- require confirmation before permanent deletion;
- allow category colors to be customized.

For Portuguese and English spelling assistance, initially evaluate the spell-checking capability provided by the selected interface technology. A custom spell-checking system may be considered later.
</core_requirements>

<desktop_application_requirements>
## 1. Installation

The application must provide an appropriate installer for every supported operating system.

After installation, it must:

- appear in the operating system's application list;
- display its own icon;
- create a shortcut when requested;
- open in a standalone window;
- require no separately installed programming tools;
- require no terminal commands;
- provide a clear uninstall process.

The specification must distinguish between:

- running the project in a development environment;
- installing and running a release build as an ordinary user.

The release build must not depend on source code or a development environment being present.

## 2. Local and offline operation

These core functions must work without an internet connection:

- creating and editing tasks;
- organizing the weekly plan;
- recording work sessions;
- creating and editing notes;
- searching local data;
- viewing the dashboard;
- exporting data;
- creating and restoring backups.

The application must not require an online account or server authentication for normal use.

## 3. Installation on multiple computers

The application must be installable on multiple computers.

Clearly distinguish:

- installation, meaning that the application exists on multiple computers;
- synchronization, meaning that those computers automatically maintain the same data.

For the MVP, each installation may maintain its own independent local data.

To transfer data between computers, consider this workflow:

1. Create a backup on the source computer.
2. Copy the backup to the destination computer.
3. Import or restore the backup in the destination installation.

Automatic synchronization between computers is a later improvement because it requires network communication, conflict resolution, authentication, and additional data protection.

## 4. Updates

The application must allow newer versions to be installed without deleting tasks, notes, categories, settings, or time records.

Evaluate:

- manual updates through a new installer;
- automatic updates managed by the application.

Prefer the simplest safe option for the first release.

## 5. Application identity

The specification must account for:

- application name;
- icon assets in the required sizes and formats;
- window icon;
- installer icon;
- name shown in the operating system's application list;
- application version information;
- consistent visual identity;
- an About screen showing the installed version.

Do not create the final name, logo, icon, or visual identity without user approval.
</desktop_application_requirements>

<local_database_requirements>
Use SQLite as the application's primary local database.

SQLite stores the database in a file on the user's computer. It does not require a separate database server, an internet connection, or a separate database installation.

The database must store:

- categories;
- tasks;
- subtasks;
- weekly schedules;
- work sessions;
- notes;
- application settings;
- required historical records;
- database schema version information.

Mandatory data rules:

1. Create the database automatically on first launch.
2. Give each application installation its own local database.
3. Store the database in the operating system's appropriate application-data directory, not inside the program installation directory.
4. Closing or updating the application must not delete user data.
5. Save changes automatically.
6. Use atomic database transactions for related changes. If one part fails, do not retain a partially completed operation.
7. Normal deletion must move an item to trash.
8. Permanent deletion must require explicit confirmation.
9. Allow the user to create backups.
10. Allow the user to choose where an exported backup is saved.
11. Allow the user to restore a backup.
12. Preserve the current database before restoring another backup.
13. Reject an incompatible or corrupted backup without replacing the current database.
14. Use versioned database migrations when an application update changes the database structure.
15. Preserve existing user data during every database migration.
16. Explain save, backup, restore, and migration errors in plain language.

Do not store every task or note as a separate file. Use SQLite as the single authoritative source for operational application data.

The user must not need to locate, open, or manually edit the internal database file during normal use.
</local_database_requirements>

<backup_and_transfer_requirements>
Installing the application on another computer initially creates a new empty local database.

To transfer information, the user must be able to:

1. Create a backup on the source computer.
2. Copy that backup to another computer.
3. Restore it in the destination installation.

Do not implement automatic database synchronization in the MVP.

The restore process must clearly state whether it replaces existing data or attempts to merge data. For the first release, prefer replacement only after explicit confirmation and after preserving a recoverable copy of the current database.

Define a backup format that includes a format version and enough metadata to validate compatibility before restoration.

Automatic local backup is enabled by default. When the application starts and
while it remains open, it checks the last successful automatic backup. If at
least seven days have passed, it creates a backup in the configured directory.
The MVP must not install a background service to run while taskMy is closed.

Keep the eight most recent automatic backups. Never remove a manual backup as
part of automatic retention. A failed backup must preserve the current database,
the last successful timestamp, and all earlier valid backups.
</backup_and_transfer_requirements>

<privacy_and_security>
Because the application stores personal information, define requirements for:

- privacy;
- local data storage;
- backup creation;
- data export;
- restoration;
- permanent data deletion;
- protection against accidental public exposure;
- uninstall behavior for the local database and backups.

The first release is intended for one local user. Do not add multi-user collaboration without a demonstrated need.

Evaluate a local application lock and database encryption as later features. Do not claim that data is fully protected merely because the interface has a password screen.
</privacy_and_security>

<candidate_features>
Evaluate each feature below and classify it as:

- MVP;
- later improvement;
- optional;
- not recommended for the current scope.

Candidate features:

- global search across tasks and notes;
- saved filters;
- recurring tasks;
- reminders;
- priorities;
- tags in addition to categories;
- monthly calendar;
- daily planning;
- import from the current Markdown format;
- export to human-readable and portable formats;
- recurring task templates;
- task duplication;
- note attachments;
- formatted note editor;
- keyboard shortcuts;
- undo;
- recoverable trash;
- offline operation;
- synchronization between devices;
- external calendar integration;
- system notifications;
- weekly summary;
- time goals by category;
- estimated versus actual time comparison;
- a daily focus view containing a small selected set of tasks;
- quickly adding a task or note;
- history of important changes;
- manual backup;
- data restoration;
- complete data export;
- import on another computer;
- manual application updates;
- automatic application updates;
- a portable version that runs without installation;
- local application lock;
- local database encryption;
- optional storage in a user-selected folder.

Do not add social features, gamification, or collaboration merely because they are common in other applications.
</candidate_features>

<constraints>
- The application is initially personal and intended for one user.
- Simplicity is more important than feature count.
- Categories, tags, and statuses must not represent the same concept.
- Unscheduling a task must not automatically delete its history.
- Archiving, moving to trash, and permanent deletion must remain distinct operations.
- Every proposed feature must be justified by the problem it solves.
- Do not invent user needs that are not supported by the provided context.
- Do not select an implementation stack before the product specification is understood and approved.
- The application must work locally and offline.
- The user must not need to open a web browser.
- The user must not need to run terminal commands to launch the release build.
- The release build must have an installer, an icon, and its own window.
- Installing an update must not delete user data.
- Installation on multiple computers does not imply automatic data synchronization.
- Automatic synchronization is outside the MVP unless explicitly approved.
- Initially support only the operating systems the user confirms are required.
- SQLite is the single authoritative source for local operational data.
- Do not begin implementation without explicit approval of the specification.
</constraints>

<required_output>
Return a complete functional specification with exactly these top-level sections:

1. Product summary
2. Problems the application solves
3. User profile and usage scenarios
4. Functional requirements
5. Business rules
6. Information model
7. Primary user flows
8. Minimum Viable Product
9. Later improvements
10. Optional features
11. Features not recommended now
12. Required screens
13. Local storage and backups
14. Installation, updates, and uninstallation
15. Dashboard
16. Risks, ambiguities, and pending decisions
17. MVP acceptance criteria
18. Recommended next steps

For every proposed feature, state:

- the problem it solves;
- its priority;
- its dependencies;
- its justification;
- one simple and testable acceptance criterion.

Use explicit language such as MUST, SHOULD, and MAY consistently:

- MUST means the behavior is mandatory;
- SHOULD means it is recommended but may be deferred with justification;
- MAY means it is optional.

Keep recommendations concise and explain technical terms in plain language. End with no more than ten questions. Ask only questions whose answers can materially change requirements, priority, privacy, user experience, or scope.
</required_output>

<evaluation_cases>
The resulting specification must define the expected behavior for all of these cases:

1. A task removed from Wednesday's plan becomes unscheduled without losing previously recorded work time.
2. Moving a task from the backlog to Tuesday does not automatically start a timer.
3. When the user starts a task while another work session is active, the application prevents simultaneous tracking or asks the user to stop the current session.
4. Archiving a category leaves its previous tasks, notes, and time records available for historical queries.
5. The specification defines whether a parent task can be completed while subtasks remain incomplete.
6. An overdue task is never rescheduled silently.
7. A note that is not linked to any task can still be created, edited, searched, and archived.
8. A dashboard with no data displays useful empty states rather than broken content.
9. All core features continue to work without an internet connection.
10. Data remains available after the application and computer are restarted.
11. Installing a newer application version preserves tasks, notes, categories, settings, and time records.
12. The release build can be installed on another computer without installing programming tools.
13. Two computers may maintain different independent local databases.
14. A backup can be copied to and restored on another computer.
15. An incompatible or corrupted backup is rejected without changing the current database.
16. An item moved to trash can be restored.
17. The installed program appears with its own name and icon.
18. The user can launch the release build without opening a browser or terminal.
19. The uninstall process clearly explains whether the local database and backups will be preserved or removed.
20. External integrations, synchronization, social features, and collaboration are not added to the MVP automatically.
</evaluation_cases>

<final_request>
Produce the complete functional specification using the required output structure.

Before proposing an architecture, choosing an implementation stack, or writing code, present the pending product decisions and wait for explicit user approval.
</final_request>
