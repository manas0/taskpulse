from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from taskpulse.cli import main
from taskpulse.reports import export_csv, export_json, format_task_table
from taskpulse.services import TaskPulseApp


class TaskPulseAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "taskpulse.sqlite"
        self.app = TaskPulseApp(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_list_and_complete_task(self) -> None:
        task = self.app.add_task(
            "Write clean Python examples",
            project="teaching",
            priority=1,
            due_date="2026-07-10",
        )
        self.assertEqual(task.project, "teaching")
        self.assertEqual(task.priority, 1)

        open_tasks = self.app.list_tasks()
        self.assertEqual(len(open_tasks), 1)
        self.assertEqual(open_tasks[0].title, "Write clean Python examples")

        completed = self.app.complete_task(task.id)
        self.assertEqual(completed.status, "done")
        self.assertEqual(self.app.list_tasks(), [])
        self.assertEqual(len(self.app.list_tasks(status="done")), 1)

    def test_validation_rejects_invalid_priority_and_due_date(self) -> None:
        with self.assertRaises(ValueError):
            self.app.add_task("Invalid", priority=9)
        with self.assertRaises(ValueError):
            self.app.add_task("Invalid", due_date="July 10")

    def test_work_session_and_summary(self) -> None:
        task = self.app.add_task("Build CLI", project="taskpulse")
        session = self.app.start_work(task_id=task.id, notes="Implementation")
        self.assertTrue(session.is_active)

        stopped = self.app.stop_work()
        self.assertFalse(stopped.is_active)

        summary = self.app.summary()
        self.assertIn("taskpulse", summary)
        self.assertEqual(summary["taskpulse"]["sessions"], 1)
        self.assertGreaterEqual(summary["taskpulse"]["tracked_seconds"], 0)

    def test_only_one_active_session_allowed(self) -> None:
        self.app.start_work(project="focus")
        with self.assertRaises(ValueError):
            self.app.start_work(project="focus")

    def test_exports_json_and_csv(self) -> None:
        self.app.add_task("Export data", project="ops")
        data = self.app.exportable_data()

        json_path = Path(self.temp_dir.name) / "export.json"
        csv_path = Path(self.temp_dir.name) / "export.csv"
        export_json(data, json_path)
        export_csv(data, csv_path)

        parsed = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(parsed["tasks"][0]["title"], "Export data")
        self.assertIn("record_type", csv_path.read_text(encoding="utf-8"))

    def test_task_table_formatting(self) -> None:
        task = self.app.add_task("Readable output", project="ui")
        table = format_task_table([task])
        self.assertIn("Readable output", table)
        self.assertIn("Project", table)


class TaskPulseCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "taskpulse.sqlite")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_cli_add_done_and_export(self) -> None:
        self.assertEqual(main(["--db", self.db_path, "init"]), 0)
        self.assertEqual(main(["--db", self.db_path, "add", "Use CLI", "--project", "demo"]), 0)
        self.assertEqual(main(["--db", self.db_path, "done", "1"]), 0)

        output = str(Path(self.temp_dir.name) / "data.json")
        self.assertEqual(main(["--db", self.db_path, "export", "--format", "json", "--output", output]), 0)
        self.assertTrue(Path(output).exists())

    def test_cli_returns_error_for_missing_task(self) -> None:
        self.assertEqual(main(["--db", self.db_path, "done", "999"]), 1)


if __name__ == "__main__":
    unittest.main()
