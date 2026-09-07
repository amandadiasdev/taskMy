"""Portable exports and the documented checklist migration format."""

import json
import os
import re
import tempfile
from datetime import date
from pathlib import Path
from typing import Protocol


def parse_task_markdown(content: str) -> list[dict]:
    tasks = []
    planned_date = None
    for line_number, line in enumerate(content.splitlines(), 1):
        if not line.strip():
            continue
        if line.startswith("#"):
            heading = line.lstrip("# ").strip()
            match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", heading)
            planned_date = date.fromisoformat(match.group()).isoformat() if match else None
            continue
        match = re.fullmatch(r"(\s*)[-*] \[([ xX])\] (.+)", line)
        if match:
            indent, checked, title = match.groups()
            if not title.strip():
                raise ValueError(f"A linha {line_number} precisa de um título.")
            item = {"title": title.strip(), "completed": checked.lower() == "x"}
            if indent:
                if not tasks:
                    raise ValueError(f"A subtarefa da linha {line_number} precisa de uma tarefa principal.")
                tasks[-1]["subtasks"].append(item)
            else:
                tasks.append({**item, "plannedDate": planned_date, "description": "", "subtasks": []})
        elif line[:1].isspace() and tasks:
            tasks[-1]["description"] += ("\n" if tasks[-1]["description"] else "") + line.strip()
        else:
            raise ValueError(f"Linha {line_number} não reconhecida. Use - [ ] Título e indente subtarefas e descrições.")
    if not tasks:
        raise ValueError("O arquivo não contém tarefas no formato de checklist.")
    for task in tasks:
        if task["completed"] and any(not child["completed"] for child in task["subtasks"]):
            raise ValueError("Uma tarefa concluída não pode conter subtarefas abertas.")
    return tasks


class DataTransferRepository(Protocol):
    def snapshot(self) -> dict: ...
    def import_tasks(self, records: list[dict]) -> int: ...
    def validate_export_path(self, path: Path) -> None: ...


class DataTransfer:
    def __init__(self, repository: DataTransferRepository):
        self.repository = repository

    def import_tasks(self, records: list[dict]) -> int:
        return self.repository.import_tasks(records)

    def export(self, path: Path, format_name: str) -> str:
        self.repository.validate_export_path(path)
        snapshot = self.repository.snapshot()
        if format_name == "json":
            content = json.dumps(snapshot, ensure_ascii=False, indent=2)
        elif format_name == "markdown":
            tables = snapshot["tables"]
            lines = ["# taskMy", "", "## Tasks", ""]
            for task in tables["tasks"]:
                lines.extend([f"### {task['title']}", "", task["description"] or "", ""])
                for label, key in (("Status", "status"), ("Planned date", "planned_date"), ("Due date", "due_date"), ("Category", "category"), ("Priority", "priority"), ("Planned minutes", "planned_time_minutes"), ("Created", "created_at"), ("Completed", "completed_at"), ("Archived", "archived_at"), ("Trashed", "trashed_at")):
                    if task[key] is not None:
                        lines.append(f"- {label}: {task[key]}")
                for child in tables["subtasks"]:
                    if child["task_id"] == task["id"]:
                        lines.append(f"- [{'x' if child['completed'] else ' '}] {child['title']}")
                for session in tables["work_sessions"]:
                    if session["task_id"] == task["id"]:
                        lines.append(f"- Work: {session['started_at']} to {session['ended_at'] or 'active'}; category: {session['historical_category'] or 'none'}")
                lines.append("")
            lines.extend(["## Notes", ""])
            for note in tables["notes"]:
                lines.extend([f"### {note['title']}", "", note["content_markdown"], ""])
            content = "\n".join(lines)
        else:
            raise ValueError("Formato de exportação inválido.")
        # Replace only after a complete write, preserving an existing export on failure.
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
                temporary_path = Path(stream.name)
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            temporary_path.replace(path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
        return str(path)
