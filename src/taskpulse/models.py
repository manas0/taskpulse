"""Domain models and validation helpers for TaskPulse."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, datetime, timezone
from typing import Any

VALID_STATUSES = {"open", "done", "archived"}


def utc_now() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def validate_status(status: str) -> str:
    normalized = status.strip().lower()
    if normalized not in VALID_STATUSES:
        raise ValueError(f"Invalid status {status!r}. Expected one of {sorted(VALID_STATUSES)}.")
    return normalized


def validate_priority(priority: int) -> int:
    if not 1 <= int(priority) <= 5:
        raise ValueError("Priority must be between 1 and 5, where 1 is highest priority.")
    return int(priority)


def validate_due_date(due_date: str | None) -> str | None:
    if due_date in (None, ""):
        return None
    try:
        date.fromisoformat(due_date)
    except ValueError as exc:
        raise ValueError("Due date must use YYYY-MM-DD format.") from exc
    return due_date


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    description: str
    project: str
    priority: int
    status: str
    due_date: str | None
    created_at: str
    completed_at: str | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class WorkSession:
    id: int
    task_id: int | None
    project: str
    start_time: str
    end_time: str | None
    notes: str

    @property
    def is_active(self) -> bool:
        return self.end_time is None

    def duration_seconds(self) -> int:
        if self.end_time is None:
            end = datetime.now(timezone.utc)
        else:
            end = datetime.fromisoformat(self.end_time)
        start = datetime.fromisoformat(self.start_time)
        return max(0, int((end - start).total_seconds()))

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["duration_seconds"] = self.duration_seconds()
        return data
