"""Command-line interface for TaskPulse."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .api import run_api_server
from .reports import export_csv, export_json, format_summary, format_task_table
from .services import TaskPulseApp


def default_db_path() -> Path:
    env_path = os.getenv("TASKPULSE_DB")
    if env_path:
        return Path(env_path).expanduser()
    return Path.home() / ".taskpulse" / "taskpulse.sqlite"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="taskpulse",
        description="Local-first task and time-tracking app.",
    )
    parser.add_argument("--db", default=str(default_db_path()), help="Path to the SQLite database.")
    subcommands = parser.add_subparsers(dest="command", required=True)

    subcommands.add_parser("init", help="Initialize the local database.")

    add_parser = subcommands.add_parser("add", help="Add a task.")
    add_parser.add_argument("title")
    add_parser.add_argument("--description", default="")
    add_parser.add_argument("--project", default="inbox")
    add_parser.add_argument("--priority", type=int, default=3)
    add_parser.add_argument("--due", dest="due_date")

    list_parser = subcommands.add_parser("list", help="List tasks.")
    list_parser.add_argument("--status", default="open", help="Filter by status: open, done, archived. Use 'all' for all.")
    list_parser.add_argument("--project")

    done_parser = subcommands.add_parser("done", help="Mark a task as done.")
    done_parser.add_argument("task_id", type=int)

    archive_parser = subcommands.add_parser("archive", help="Archive a task.")
    archive_parser.add_argument("task_id", type=int)

    delete_parser = subcommands.add_parser("delete", help="Delete a task.")
    delete_parser.add_argument("task_id", type=int)

    start_parser = subcommands.add_parser("start", help="Start a work session.")
    start_parser.add_argument("--task", dest="task_id", type=int)
    start_parser.add_argument("--project")
    start_parser.add_argument("--notes", default="")

    stop_parser = subcommands.add_parser("stop", help="Stop a work session.")
    stop_parser.add_argument("session_id", type=int, nargs="?")

    subcommands.add_parser("summary", help="Show project-level summary.")

    export_parser = subcommands.add_parser("export", help="Export all data.")
    export_parser.add_argument("--format", choices=["json", "csv"], default="json")
    export_parser.add_argument("--output", required=True)

    serve_parser = subcommands.add_parser("serve", help="Run local REST API server.")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8080)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    app = TaskPulseApp(args.db)

    try:
        if args.command == "init":
            print(f"Initialized TaskPulse database at {Path(args.db).expanduser()}")
        elif args.command == "add":
            task = app.add_task(
                args.title,
                description=args.description,
                project=args.project,
                priority=args.priority,
                due_date=args.due_date,
            )
            print(f"Added task #{task.id}: {task.title}")
        elif args.command == "list":
            status = None if args.status == "all" else args.status
            print(format_task_table(app.list_tasks(status=status, project=args.project)))
        elif args.command == "done":
            task = app.complete_task(args.task_id)
            print(f"Completed task #{task.id}: {task.title}")
        elif args.command == "archive":
            task = app.archive_task(args.task_id)
            print(f"Archived task #{task.id}: {task.title}")
        elif args.command == "delete":
            app.delete_task(args.task_id)
            print(f"Deleted task #{args.task_id}")
        elif args.command == "start":
            session = app.start_work(task_id=args.task_id, project=args.project, notes=args.notes)
            print(f"Started session #{session.id} for project '{session.project}'")
        elif args.command == "stop":
            session = app.stop_work(args.session_id)
            print(f"Stopped session #{session.id}; duration {session.duration_seconds()} seconds")
        elif args.command == "summary":
            print(format_summary(app.summary()))
        elif args.command == "export":
            data = app.exportable_data()
            output = export_json(data, args.output) if args.format == "json" else export_csv(data, args.output)
            print(f"Exported data to {output}")
        elif args.command == "serve":
            run_api_server(args.db, host=args.host, port=args.port)
        else:  # pragma: no cover - argparse prevents this.
            parser.error(f"Unknown command {args.command}")
        return 0
    except (ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
