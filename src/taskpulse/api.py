"""A small standard-library REST API for TaskPulse.

This module intentionally avoids third-party frameworks so the project remains
easy to run in classrooms and coding interviews.
"""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from .services import TaskPulseApp


class TaskPulseRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler bound to a TaskPulseApp by create_handler."""

    app: TaskPulseApp

    def do_GET(self) -> None:  # noqa: N802 - http.server uses this naming convention.
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/health":
                self._send_json({"status": "ok"})
            elif parsed.path == "/tasks":
                query = parse_qs(parsed.query)
                status = query.get("status", ["open"])[0]
                project = query.get("project", [None])[0]
                tasks = self.app.list_tasks(status=None if status == "all" else status, project=project)
                self._send_json([task.to_dict() for task in tasks])
            elif parsed.path == "/summary":
                self._send_json(self.app.summary())
            else:
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
        except (ValueError, KeyError) as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            body = self._read_json()
            if parsed.path == "/tasks":
                task = self.app.add_task(
                    body.get("title", ""),
                    description=body.get("description", ""),
                    project=body.get("project", "inbox"),
                    priority=int(body.get("priority", 3)),
                    due_date=body.get("due_date"),
                )
                self._send_json(task.to_dict(), HTTPStatus.CREATED)
            elif parsed.path == "/sessions/start":
                session = self.app.start_work(
                    task_id=body.get("task_id"),
                    project=body.get("project"),
                    notes=body.get("notes", ""),
                )
                self._send_json(session.to_dict(), HTTPStatus.CREATED)
            elif parsed.path.startswith("/sessions/") and parsed.path.endswith("/stop"):
                parts = parsed.path.strip("/").split("/")
                session_id = int(parts[1])
                session = self.app.stop_work(session_id)
                self._send_json(session.to_dict())
            else:
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def do_PATCH(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            if parsed.path.startswith("/tasks/"):
                task_id = int(parsed.path.strip("/").split("/")[1])
                body = self._read_json()
                status = body.get("status")
                if status == "done":
                    task = self.app.complete_task(task_id)
                elif status == "archived":
                    task = self.app.archive_task(task_id)
                else:
                    raise ValueError("PATCH /tasks/{id} supports status 'done' or 'archived'.")
                self._send_json(task.to_dict())
            else:
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
        except (ValueError, KeyError, IndexError) as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def do_DELETE(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            if parsed.path.startswith("/tasks/"):
                task_id = int(parsed.path.strip("/").split("/")[1])
                self.app.delete_task(task_id)
                self._send_json({"deleted": task_id})
            else:
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
        except (ValueError, KeyError, IndexError) as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Keep CLI output clean. Real deployments can replace this with logging.
        return

    def _read_json(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length == 0:
            return {}
        raw = self.rfile.read(content_length).decode("utf-8")
        return json.loads(raw)

    def _send_json(self, payload: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def create_handler(app: TaskPulseApp) -> type[TaskPulseRequestHandler]:
    class BoundTaskPulseRequestHandler(TaskPulseRequestHandler):
        pass

    BoundTaskPulseRequestHandler.app = app
    return BoundTaskPulseRequestHandler


def run_api_server(db_path: str, *, host: str = "127.0.0.1", port: int = 8080) -> None:
    app = TaskPulseApp(db_path)
    server = ThreadingHTTPServer((host, port), create_handler(app))
    print(f"TaskPulse API running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping TaskPulse API server.")
    finally:
        server.server_close()
