"""SQLite persistence layer for TaskPulse."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from .models import Task, WorkSession, utc_now, validate_due_date, validate_priority, validate_status


class ClosingConnection(sqlite3.Connection):
    """sqlite3 connection that closes when used as a context manager."""

    def __exit__(self, exc_type, exc_value, traceback):
        result = super().__exit__(exc_type, exc_value, traceback)
        self.close()
        return result


class TaskPulseStore:
    """Small repository class that owns all SQL used by the application."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, factory=ClosingConnection)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    project TEXT NOT NULL DEFAULT 'inbox',
                    priority INTEGER NOT NULL DEFAULT 3,
                    status TEXT NOT NULL DEFAULT 'open',
                    due_date TEXT,
                    created_at TEXT NOT NULL,
                    completed_at TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_tasks_status_project
                ON tasks(status, project);

                CREATE TABLE IF NOT EXISTS work_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER,
                    project TEXT NOT NULL DEFAULT 'inbox',
                    start_time TEXT NOT NULL,
                    end_time TEXT,
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_project
                ON work_sessions(project);
                """
            )

    def create_task(
        self,
        title: str,
        *,
        description: str = "",
        project: str = "inbox",
        priority: int = 3,
        due_date: str | None = None,
    ) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("Task title cannot be empty.")
        project = (project or "inbox").strip() or "inbox"
        priority = validate_priority(priority)
        due_date = validate_due_date(due_date)
        now = utc_now()
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks(title, description, project, priority, status, due_date, created_at)
                VALUES (?, ?, ?, ?, 'open', ?, ?)
                """,
                (title, description or "", project, priority, due_date, now),
            )
            return self.get_task(cursor.lastrowid, connection=connection)

    def get_task(self, task_id: int, *, connection: sqlite3.Connection | None = None) -> Task:
        owns_connection = connection is None
        conn = connection or self.connect()
        try:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(f"No task found with id {task_id}.")
            return _task_from_row(row)
        finally:
            if owns_connection:
                conn.close()

    def list_tasks(
        self,
        *,
        status: str | None = "open",
        project: str | None = None,
        include_archived: bool = False,
    ) -> list[Task]:
        clauses: list[str] = []
        params: list[object] = []
        if status:
            clauses.append("status = ?")
            params.append(validate_status(status))
        elif not include_archived:
            clauses.append("status != 'archived'")
        if project:
            clauses.append("project = ?")
            params.append(project)
        query = "SELECT * FROM tasks"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY status, priority ASC, COALESCE(due_date, '9999-12-31') ASC, id ASC"
        with self.connect() as connection:
            return [_task_from_row(row) for row in connection.execute(query, params).fetchall()]

    def update_task_status(self, task_id: int, status: str) -> Task:
        status = validate_status(status)
        completed_at = utc_now() if status == "done" else None
        with self.connect() as connection:
            result = connection.execute(
                "UPDATE tasks SET status = ?, completed_at = ? WHERE id = ?",
                (status, completed_at, task_id),
            )
            if result.rowcount == 0:
                raise KeyError(f"No task found with id {task_id}.")
            return self.get_task(task_id, connection=connection)

    def delete_task(self, task_id: int) -> None:
        with self.connect() as connection:
            result = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            if result.rowcount == 0:
                raise KeyError(f"No task found with id {task_id}.")

    def start_session(self, *, task_id: int | None = None, project: str | None = None, notes: str = "") -> WorkSession:
        if self.active_session() is not None:
            raise ValueError("A work session is already active. Stop it before starting another one.")
        inferred_project = project or "inbox"
        if task_id is not None:
            task = self.get_task(task_id)
            inferred_project = project or task.project
        now = utc_now()
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO work_sessions(task_id, project, start_time, notes)
                VALUES (?, ?, ?, ?)
                """,
                (task_id, inferred_project, now, notes or ""),
            )
            return self.get_session(cursor.lastrowid, connection=connection)

    def stop_session(self, session_id: int | None = None) -> WorkSession:
        session = self.active_session() if session_id is None else self.get_session(session_id)
        if session is None:
            raise ValueError("No active work session found.")
        if not session.is_active:
            raise ValueError(f"Session {session.id} has already been stopped.")
        with self.connect() as connection:
            connection.execute(
                "UPDATE work_sessions SET end_time = ? WHERE id = ?",
                (utc_now(), session.id),
            )
            return self.get_session(session.id, connection=connection)

    def get_session(self, session_id: int, *, connection: sqlite3.Connection | None = None) -> WorkSession:
        owns_connection = connection is None
        conn = connection or self.connect()
        try:
            row = conn.execute("SELECT * FROM work_sessions WHERE id = ?", (session_id,)).fetchone()
            if row is None:
                raise KeyError(f"No work session found with id {session_id}.")
            return _session_from_row(row)
        finally:
            if owns_connection:
                conn.close()

    def active_session(self) -> WorkSession | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM work_sessions WHERE end_time IS NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
            return _session_from_row(row) if row is not None else None

    def list_sessions(self) -> list[WorkSession]:
        with self.connect() as connection:
            return [
                _session_from_row(row)
                for row in connection.execute("SELECT * FROM work_sessions ORDER BY id ASC").fetchall()
            ]

    def all_data(self) -> dict[str, list[dict]]:
        return {
            "tasks": [task.to_dict() for task in self.list_tasks(status=None, include_archived=True)],
            "sessions": [session.to_dict() for session in self.list_sessions()],
        }


def _task_from_row(row: sqlite3.Row) -> Task:
    return Task(
        id=int(row["id"]),
        title=row["title"],
        description=row["description"],
        project=row["project"],
        priority=int(row["priority"]),
        status=row["status"],
        due_date=row["due_date"],
        created_at=row["created_at"],
        completed_at=row["completed_at"],
    )


def _session_from_row(row: sqlite3.Row) -> WorkSession:
    return WorkSession(
        id=int(row["id"]),
        task_id=row["task_id"],
        project=row["project"],
        start_time=row["start_time"],
        end_time=row["end_time"],
        notes=row["notes"],
    )
