"""Output formatting and export helpers."""

from __future__ import annotations

import csv
import json
from io import StringIO
from pathlib import Path
from typing import Any

from .models import Task


def format_task_table(tasks: list[Task]) -> str:
    if not tasks:
        return "No tasks found."
    rows = [["ID", "Status", "Pr", "Project", "Due", "Title"]]
    for task in tasks:
        rows.append(
            [
                str(task.id),
                task.status,
                str(task.priority),
                task.project,
                task.due_date or "-",
                task.title,
            ]
        )
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = []
    for index, row in enumerate(rows):
        line = "  ".join(value.ljust(widths[i]) for i, value in enumerate(row))
        lines.append(line)
        if index == 0:
            lines.append("  ".join("-" * width for width in widths))
    return "\n".join(lines)


def format_summary(summary: dict[str, dict[str, int]]) -> str:
    if not summary:
        return "No activity yet."
    rows = [["Project", "Open", "Done", "Archived", "Sessions", "Tracked"]]
    for project, metrics in summary.items():
        rows.append(
            [
                project,
                str(metrics["open_tasks"]),
                str(metrics["completed_tasks"]),
                str(metrics["archived_tasks"]),
                str(metrics["sessions"]),
                _format_duration(metrics["tracked_seconds"]),
            ]
        )
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = []
    for index, row in enumerate(rows):
        lines.append("  ".join(value.ljust(widths[i]) for i, value in enumerate(row)))
        if index == 0:
            lines.append("  ".join("-" * width for width in widths))
    return "\n".join(lines)


def export_json(data: dict[str, Any], output: str | Path) -> Path:
    path = Path(output)
    path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    return path


def export_csv(data: dict[str, list[dict]], output: str | Path) -> Path:
    path = Path(output)
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["record_type", "id", "title_or_project", "status", "priority", "start_time", "end_time"])
    for task in data.get("tasks", []):
        writer.writerow(["task", task["id"], task["title"], task["status"], task["priority"], "", ""])
    for session in data.get("sessions", []):
        writer.writerow(
            [
                "session",
                session["id"],
                session["project"],
                "active" if session["end_time"] is None else "stopped",
                "",
                session["start_time"],
                session["end_time"] or "",
            ]
        )
    path.write_text(buffer.getvalue(), encoding="utf-8")
    return path


def _format_duration(seconds: int) -> str:
    minutes, sec = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes}m"
    if minutes:
        return f"{minutes}m {sec}s"
    return f"{sec}s"
