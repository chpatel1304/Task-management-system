"""
repository.py - CRUD operations for tasks (data access layer).
"""

from __future__ import annotations

from typing import List, Optional

from database import get_connection
from models import Task, validate_task_data


class TaskRepository:
    """Provides Create / Read / Update / Delete operations for tasks."""

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------
    def create(
        self,
        *,
        title: str,
        description: str = "",
        status: str = "pending",
        priority: str = "medium",
        due_date: Optional[str] = None,
    ) -> Task:
        """Insert a new task and return the created Task object."""
        data = validate_task_data(
            title=title,
            description=description,
            status=status,
            priority=priority,
            due_date=due_date,
            require_title=True,
        )

        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tasks (title, description, status, priority, due_date)
                VALUES (:title, :description, :status, :priority, :due_date)
                """,
                {
                    "title": data["title"],
                    "description": data.get("description", ""),
                    "status": data.get("status", "pending"),
                    "priority": data.get("priority", "medium"),
                    "due_date": data.get("due_date"),
                },
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        return Task.from_row(row)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------
    def get_by_id(self, task_id: int) -> Optional[Task]:
        """Return a single task by its primary key, or None if not found."""
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        return Task.from_row(row) if row else None

    def list_tasks(
        self,
        *,
        status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> List[Task]:
        """
        Return all tasks, optionally filtered by status and/or priority.
        Results are ordered: high → medium → low priority, then by created_at.
        """
        query = "SELECT * FROM tasks WHERE 1=1"
        params: list = []

        if status:
            query += " AND status = ?"
            params.append(status.lower())

        if priority:
            query += " AND priority = ?"
            params.append(priority.lower())

        query += """
            ORDER BY
                CASE priority
                    WHEN 'high'   THEN 1
                    WHEN 'medium' THEN 2
                    WHEN 'low'    THEN 3
                END,
                created_at ASC
        """

        with get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [Task.from_row(r) for r in rows]

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, task_id: int, **fields) -> Optional[Task]:
        """
        Update the specified fields on task *task_id*.
        Only the fields explicitly passed are modified.
        Returns the updated Task, or None if the task does not exist.
        """
        if not self.get_by_id(task_id):
            return None

        data = validate_task_data(**fields)
        if not data:
            # Nothing to update — return current state
            return self.get_by_id(task_id)

        set_clause = ", ".join(f"{col} = :{col}" for col in data)
        data["id"] = task_id

        with get_connection() as conn:
            conn.execute(
                f"UPDATE tasks SET {set_clause} WHERE id = :id", data
            )
            conn.commit()

        return self.get_by_id(task_id)

    def mark_complete(self, task_id: int) -> Optional[Task]:
        """Convenience: set status to 'completed'."""
        return self.update(task_id, status="completed")

    def mark_incomplete(self, task_id: int) -> Optional[Task]:
        """Convenience: set status back to 'pending'."""
        return self.update(task_id, status="pending")

    # ------------------------------------------------------------------
    # Delete
    # ------------------------------------------------------------------
    def delete(self, task_id: int) -> bool:
        """Delete a task. Returns True if a row was deleted, False otherwise."""
        with get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM tasks WHERE id = ?", (task_id,)
            )
            conn.commit()
        return cursor.rowcount > 0