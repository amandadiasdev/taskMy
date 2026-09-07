# Markdown task import

Open Settings, choose a Markdown task file, review the preview, and confirm the
import. Import creates new tasks in one transaction. It never replaces existing
data. Importing the same file again creates another set of tasks.

```markdown
# Backlog
- [ ] Read the article
  Context and **Markdown** description.
  - [x] Download the article
  - [ ] Write a summary

## 2026-09-08
- [x] Submit the exercise
```

- Top-level `- [ ]` or `* [ ]` lines create open tasks.
- `[x]` and `[X]` create completed tasks or subtasks.
- Indented checklist lines create subtasks of the preceding task.
- Other indented lines become that task's description.
- A heading containing an ISO date (`YYYY-MM-DD`) sets the planned date for
  subsequent tasks. A heading without a date returns subsequent tasks to backlog.
- An imported completed task cannot contain incomplete subtasks.
- Unknown lines, invalid dates, empty files, and subtasks without a parent are
  rejected before anything is saved.
- The preview is kept in memory. Confirming imports exactly the previewed data,
  even if the source file changes in the meantime.

This checklist format imports tasks. The existing individual-note import uses
[the note format](markdown-note-format.md). Complete JSON and readable Markdown
exports are available in Settings; only a taskMy backup restores the database.
