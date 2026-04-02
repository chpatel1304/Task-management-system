"""
models.py - Task data model, validation, and serialisation helpers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


VALID_STATUSES = {"pending", "in_progress", "completed"}
VALID_PRIORITIES = {"low", "medium", "high"}
DATE_FORMAT = "%Y-%m-%d"


class ValidationError(ValueError):
    """Raised when task data fails validation."""


def _validate_date(value: str, field_name: str) -> str:
    """Ensure *value* is a valid YYYY-MM-DD date string."""
    try:
        datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        raise ValidationError(
            f"'{field_name}' must be a valid date in YYYY-MM-DD format, got: {value!r}"
        )
    return value


def validate_task_data(
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    due_date: Optional[str] = None,
    require_title: bool = False,
) -> dict:
    """
    Validate and clean task fields.

    Returns a dict containing only the fields that were provided (non-None).
    Raises ValidationError on any invalid value.
    """
    cleaned: dict = {}

    if title is not None or require_title:
        if not title or not title.strip():
            raise ValidationError("'title' is required and must not be empty.")
        if len(title.strip()) > 200:
            raise ValidationError("'title' must be 200 characters or fewer.")
        cleaned["title"] = title.strip()

    if description is not None:
        cleaned["description"] = description.strip()

    if status is not None:
        s = status.strip().lower()
        if s not in VALID_STATUSES:
            raise ValidationError(
                f"'status' must be one of {sorted(VALID_STATUSES)}, got: {status!r}"
            )
        cleaned["status"] = s

    if priority is not None:
        p = priority.strip().lower()
        if p not in VALID_PRIORITIES:
            raise ValidationError(
                f"'priority' must be one of {sorted(VALID_PRIORITIES)}, got: {priority!r}"
            )
        cleaned["priority"] = p

    if due_date is not None:
        cleaned["due_date"] = _validate_date(due_date, "due_date")

    return cleaned


@dataclass
class Task:
    """In-memory representation of a task row."""
    id: int
    title: str
    description: str
    status: str
    priority: str
    created_at: str
    due_date: Optional[str] = None

    @classmethod
    def from_row(cls, row) -> Task:
        """Build a Task from a sqlite3.Row object."""
        return cls(
            id=row["id"],
            title=row["title"],
            description=row["description"] or "",
            status=row["status"],
            priority=row["priority"],
            created_at=row["created_at"],
            due_date=row["due_date"],
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "due_date": self.due_date,
            "created_at": self.created_at,
        }