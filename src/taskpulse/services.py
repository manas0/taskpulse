"""Application layer for TaskPulse.

The service layer keeps user interfaces thin. Both the CLI and API call this
class instead of embedding persistence or validation logic directly.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .models import Task, WorkSession
from .store import TaskPulseStore


class TaskPulseApp:
    """High-level application service used by the CLI and API."""

    def __init__(self, db_path: str | Path):
        self.store = TaskPulseStore(db_path)
        self.store.initialize()

    def add_task(
        self,
        title: str,
        *,
        description: str = "",
        project: str = "inbox",
        priority: int = 3,
        due_date: str | None = None,
    ) -> Task:
        return self.store.create_task(
            title,
            description=description,
            project=project,
            priority=priority,
            due_date=due_date,
        )

    def list_tasks(self, *, status: str | None = "open", project: str | None = None) -> list[Task]:
        return self.store.list_tasks(status=status, project=project)

    def complete_task(self, task_id: int) -> Task:
        return self.store.update_task_status(task_id, "done")

    def archive_task(self, task_id: int) -> Task:
        return self.store.update_task_status(task_id, "archived")

    def delete_task(self, task_id: int) -> None:
        self.store.delete_task(task_id)

    def start_work(self, *, task_id: int | None = None, project: str | None = None, notes: str = "") -> WorkSession:
        return self.store.start_session(task_id=task_id, project=project, notes=notes)

    def stop_work(self, session_id: int | None = None) -> WorkSession:
        return self.store.stop_session(session_id)

    def summary(self) -> dict[str, dict[str, int]]:
        """Return summary metrics grouped by project."""
        data: dict[str, dict[str, int]] = defaultdict(
            lambda: {
                "open_tasks": 0,
                "completed_tasks": 0,
                "archived_tasks": 0,
                "tracked_seconds": 0,
                "sessions": 0,
            }
        )
        for task in self.store.list_tasks(status=None, include_archived=True):
            bucket = data[task.project]
            if task.status == "open":
                bucket["open_tasks"] += 1
            elif task.status == "done":
                bucket["completed_tasks"] += 1
            elif task.status == "archived":
                bucket["archived_tasks"] += 1
        for session in self.store.list_sessions():
            bucket = data[session.project]
            bucket["tracked_seconds"] += session.duration_seconds()
            bucket["sessions"] += 1
        return dict(sorted(data.items()))

    def exportable_data(self) -> dict[str, list[dict]]:
        return self.store.all_data()
