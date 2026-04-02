# Task Management System

A RESTful Task Management API with a Command-Line Interface, built entirely in **core Python** (stdlib only) with **SQLite** for persistence.

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Setup](#setup)
3. [Running the API Server](#running-the-api-server)
4. [API Endpoint Documentation](#api-endpoint-documentation)
5. [CLI Usage](#cli-usage)
6. [Data Model](#data-model)

---

## Project Structure

```
task_manager/
├── api_server.py     # HTTP REST API (stdlib http.server)
├── cli.py            # Command-line interface
├── database.py       # SQLite connection & schema initialisation
├── models.py         # Task dataclass + validation logic
├── repository.py     # CRUD data-access layer
├── data/
│   └── tasks.db      # SQLite database (auto-created on first run)
├── requirements.txt  # No third-party dependencies
└── README.md
```

---

## Setup

### Prerequisites

- Python 3.8 or higher
- No third-party packages required (pure stdlib + SQLite)

### Installation

```bash
# Clone or extract the project
cd task_manager
# The SQLite database is created automatically on first run
```

---

## Running the API Server

```bash
# Default: http://127.0.0.1:8000
python api_server.py

# Custom port
python api_server.py 9000
```

The server prints a confirmation line and handles requests until `Ctrl+C`.

---

## API Endpoint Documentation

Base URL: `http://127.0.0.1:8000`

All request and response bodies are **JSON**. All responses include appropriate HTTP status codes.

---

### `GET /tasks`

List all tasks. Supports optional query-string filters.

**Query Parameters**

| Parameter  | Values                              | Description          |
|------------|-------------------------------------|----------------------|
| `status`   | `pending`, `in_progress`, `completed` | Filter by status     |
| `priority` | `low`, `medium`, `high`             | Filter by priority   |

**Example**

```bash
curl http://127.0.0.1:8000/tasks
curl "http://127.0.0.1:8000/tasks?status=pending&priority=high"
```

**Response `200 OK`**

```json
[
  {
    "id": 1,
    "title": "Buy groceries",
    "description": "",
    "status": "pending",
    "priority": "high",
    "due_date": "2025-12-31",
    "created_at": "2025-09-01 10:00:00"
  }
]
```

---

### `POST /tasks`

Create a new task.

**Request Body**

| Field         | Type   | Required | Description                                      |
|---------------|--------|----------|--------------------------------------------------|
| `title`       | string | ✅ Yes   | Task title (max 200 characters)                  |
| `description` | string | No       | Longer description. Defaults to `""`            |
| `status`      | string | No       | `pending` (default), `in_progress`, `completed`  |
| `priority`    | string | No       | `low`, `medium` (default), `high`                |
| `due_date`    | string | No       | ISO date `YYYY-MM-DD`                            |

**Example**

```bash
curl -X POST http://127.0.0.1:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Fix login bug", "priority": "high", "due_date": "2025-10-15"}'
```

**Response `201 Created`** — returns the created task object.

---

### `GET /tasks/<id>`

Get a single task by its ID.

**Example**

```bash
curl http://127.0.0.1:8000/tasks/1
```

**Response `200 OK`** — task object. `404` if not found.

---

### `PUT /tasks/<id>` or `PATCH /tasks/<id>`

Update one or more fields of an existing task. Both `PUT` and `PATCH` accept a partial body (only the fields you include are changed).

**Example**

```bash
curl -X PATCH http://127.0.0.1:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress", "priority": "low"}'
```

**Response `200 OK`** — updated task object. `404` if not found.

---

### `DELETE /tasks/<id>`

Permanently delete a task.

**Example**

```bash
curl -X DELETE http://127.0.0.1:8000/tasks/1
```

**Response `200 OK`**

```json
{ "message": "Task 1 deleted successfully" }
```

`404` if not found.

---

### `PATCH /tasks/<id>/complete`

Mark a task as `completed`.

```bash
curl -X PATCH http://127.0.0.1:8000/tasks/1/complete
```

**Response `200 OK`** — updated task object.

---

### `PATCH /tasks/<id>/incomplete`

Reset a task status back to `pending`.

```bash
curl -X PATCH http://127.0.0.1:8000/tasks/1/incomplete
```

**Response `200 OK`** — updated task object.

---

### Error Responses

| Status | Meaning                              |
|--------|--------------------------------------|
| `400`  | Validation error or bad JSON body    |
| `404`  | Task not found / endpoint not found  |
| `405`  | HTTP method not allowed on route     |

Error body format:

```json
{ "error": "Human-readable error message" }
```

---

## CLI Usage

```bash
python cli.py <command> [options]
```

### `add` — Create a task

```bash
python cli.py add --title="<title>" [--description="<desc>"] \
               [--priority=low|medium|high] \
               [--status=pending|in_progress|completed] \
               [--due=YYYY-MM-DD]
```

**Examples**

```bash
python cli.py add --title="Buy groceries"
python cli.py add --title="Fix login bug" --priority=high --status=in_progress
python cli.py add --title="Quarterly report" --due=2025-11-30 --priority=medium
```

---

### `list` — List tasks

```bash
python cli.py list [--status=<status>] [--priority=<priority>]
```

**Examples**

```bash
python cli.py list
python cli.py list --priority=high
python cli.py list --status=pending
python cli.py list --status=in_progress --priority=high
```

---

### `get` — View a single task

```bash
python cli.py get <id>
```

**Example**

```bash
python cli.py get 3
```

---

### `update` — Edit a task

```bash
python cli.py update <id> [--title=...] [--description=...] \
                          [--status=...] [--priority=...] [--due=...]
```

**Examples**

```bash
python cli.py update 2 --status=completed
python cli.py update 3 --priority=high --due=2025-10-01
python cli.py update 1 --title="Updated title" --description="New description"
```

---

### `done` — Mark a task complete

```bash
python cli.py done <id>
```

**Example**

```bash
python cli.py done 2
```

---

### `reopen` — Reopen a completed task

```bash
python cli.py reopen <id>
```

**Example**

```bash
python cli.py reopen 2
```

---

### `delete` — Delete a task

```bash
python cli.py delete <id>
```

Prompts for confirmation when run interactively.

```bash
python cli.py delete 4
# ⚠  Delete task #4? This cannot be undone. [y/N] y
```

---

## Data Model

| Field         | Type    | Constraints                                      | Default                  |
|---------------|---------|--------------------------------------------------|--------------------------|
| `id`          | integer | Primary key, auto-increment                      | —                        |
| `title`       | text    | Required, max 200 chars                          | —                        |
| `description` | text    | Optional                                         | `""`                     |
| `status`      | text    | `pending`, `in_progress`, `completed`            | `pending`                |
| `priority`    | text    | `low`, `medium`, `high`                          | `medium`                 |
| `due_date`    | text    | ISO date `YYYY-MM-DD`, optional                  | `null`                   |
| `created_at`  | text    | Set automatically on insert (local time)         | `datetime('now','localtime')` |

---