from __future__ import annotations

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Optional, Tuple
from urllib.parse import urlparse, parse_qs

from database import init_db
from models import ValidationError
from repository import TaskRepository

repo = TaskRepository()

# Route patterns
_TASKS_COLLECTION = re.compile(r"^/tasks/?$")
_TASK_ITEM = re.compile(r"^/tasks/(\d+)/?$")
_TASK_COMPLETE = re.compile(r"^/tasks/(\d+)/complete/?$")
_TASK_INCOMPLETE = re.compile(r"^/tasks/(\d+)/incomplete/?$")


def _json_response(handler: BaseHTTPRequestHandler, status: int, body: Any) -> None:
    payload = json.dumps(body, ensure_ascii=False, indent=2).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def _read_json_body(handler: BaseHTTPRequestHandler) -> Tuple[Optional[dict], Optional[str]]:
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}, None
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw), None
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON: {exc}"


class TaskHandler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):  # noqa: D102  (suppress default logging)
        print(f"[API] {self.address_string()} - {fmt % args}", flush=True)

    # ------------------------------------------------------------------
    # Routing helpers
    # ------------------------------------------------------------------
    def _route(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if _TASKS_COLLECTION.match(path):
            if method == "GET":
                self._list_tasks(qs)
            elif method == "POST":
                self._create_task()
            else:
                _json_response(self, 405, {"error": "Method not allowed"})
            return

        m = _TASK_COMPLETE.match(path)
        if m and method == "PATCH":
            self._mark_complete(int(m.group(1)))
            return

        m = _TASK_INCOMPLETE.match(path)
        if m and method == "PATCH":
            self._mark_incomplete(int(m.group(1)))
            return

        m = _TASK_ITEM.match(path)
        if m:
            task_id = int(m.group(1))
            if method == "GET":
                self._get_task(task_id)
            elif method in ("PUT", "PATCH"):
                self._update_task(task_id)
            elif method == "DELETE":
                self._delete_task(task_id)
            else:
                _json_response(self, 405, {"error": "Method not allowed"})
            return

        _json_response(self, 404, {"error": "Endpoint not found"})

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_PUT(self):
        self._route("PUT")

    def do_PATCH(self):
        self._route("PATCH")

    def do_DELETE(self):
        self._route("DELETE")

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------
    def _list_tasks(self, qs: dict) -> None:
        status = qs.get("status", [None])[0]
        priority = qs.get("priority", [None])[0]
        try:
            tasks = repo.list_tasks(status=status, priority=priority)
        except ValidationError as exc:
            _json_response(self, 400, {"error": str(exc)})
            return
        _json_response(self, 200, [t.to_dict() for t in tasks])

    def _create_task(self) -> None:
        body, err = _read_json_body(self)
        if err:
            _json_response(self, 400, {"error": err})
            return
        try:
            task = repo.create(**body)
        except (ValidationError, TypeError) as exc:
            _json_response(self, 400, {"error": str(exc)})
            return
        _json_response(self, 201, task.to_dict())

    def _get_task(self, task_id: int) -> None:
        task = repo.get_by_id(task_id)
        if task is None:
            _json_response(self, 404, {"error": f"Task {task_id} not found"})
            return
        _json_response(self, 200, task.to_dict())

    def _update_task(self, task_id: int) -> None:
        body, err = _read_json_body(self)
        if err:
            _json_response(self, 400, {"error": err})
            return
        try:
            task = repo.update(task_id, **body)
        except (ValidationError, TypeError) as exc:
            _json_response(self, 400, {"error": str(exc)})
            return
        if task is None:
            _json_response(self, 404, {"error": f"Task {task_id} not found"})
            return
        _json_response(self, 200, task.to_dict())

    def _delete_task(self, task_id: int) -> None:
        deleted = repo.delete(task_id)
        if not deleted:
            _json_response(self, 404, {"error": f"Task {task_id} not found"})
            return
        _json_response(self, 200, {"message": f"Task {task_id} deleted successfully"})

    def _mark_complete(self, task_id: int) -> None:
        task = repo.mark_complete(task_id)
        if task is None:
            _json_response(self, 404, {"error": f"Task {task_id} not found"})
            return
        _json_response(self, 200, task.to_dict())

    def _mark_incomplete(self, task_id: int) -> None:
        task = repo.mark_incomplete(task_id)
        if task is None:
            _json_response(self, 404, {"error": f"Task {task_id} not found"})
            return
        _json_response(self, 200, task.to_dict())


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    init_db()
    server = HTTPServer((host, port), TaskHandler)
    print(f"[API] Task Management API running on http://{host}:{port}")
    print("[API] Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[API] Shutting down.")
        server.server_close()


if __name__ == "__main__":
    host = "127.0.0.1"
    port = 8000
    if len(sys.argv) >= 2:
        port = int(sys.argv[1])
    run_server(host, port)