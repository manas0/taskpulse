# TaskPulse

**TaskPulse** is a local-first productivity and time-tracking application built in Python. It combines a command-line interface, a small REST API, SQLite persistence, CSV/JSON export, and testable business logic.

## Why this project exists

Many task tools are either too heavy or require cloud accounts. TaskPulse is intentionally simple:

- Store tasks locally in SQLite.
- Track focused work sessions.
- Review productivity summaries by project.
- Export data to JSON or CSV.
- Use it from the terminal or through a small HTTP API.

This makes it useful as a real personal productivity app and as a readable example of well-structured Python software.

## Features

- Add, list, complete, and delete tasks.
- Assign tasks to projects.
- Set priorities and due dates.
- Track work sessions connected to tasks or projects.
- Generate project-level summaries.
- Export tasks and sessions to JSON or CSV.
- Run a lightweight local REST API.
- Uses only the Python standard library.
- Includes unit tests and GitHub Actions CI.

## Project structure

```text
TaskPulse/
├── src/taskpulse/
│   ├── api.py          # Lightweight REST API using http.server
│   ├── cli.py          # argparse-based command-line interface
│   ├── models.py       # Dataclasses and validation helpers
│   ├── reports.py      # Formatting and export helpers
│   ├── services.py     # Application/business logic layer
│   └── store.py        # SQLite persistence layer
├── tests/              # Unit and CLI tests
├── examples/           # Demo script and sample usage
├── docs/               # Additional documentation
└── pyproject.toml
```

## Installation

Clone the repository and install it in editable mode:

```bash
git clone https://github.com/manas0/taskpulse.git
cd taskpulse
python -m pip install -e .
```

TaskPulse has no third-party runtime dependencies.

## Quick start

Initialize a local database:

```bash
taskpulse init
```

Add tasks:

```bash
taskpulse add "Prepare Python TA recitation examples" --project teaching --priority 1 --due 2026-07-10
taskpulse add "Review FastAPI basics" --project learning --priority 2
```

List open tasks:

```bash
taskpulse list
```

Complete a task:

```bash
taskpulse done 1
```

Track a work session:

```bash
taskpulse start --task 1 --notes "Worked on debugging examples"
taskpulse stop
```

View summary:

```bash
taskpulse summary
```

Export data:

```bash
taskpulse export --format json --output taskpulse-export.json
taskpulse export --format csv --output taskpulse-export.csv
```

## Local API server

Run the API server:

```bash
taskpulse serve --port 8080
```

Then try:

```bash
curl http://127.0.0.1:8080/health
curl http://127.0.0.1:8080/tasks
```

Create a task through the API:

```bash
curl -X POST http://127.0.0.1:8080/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Write Python examples","project":"teaching","priority":1}'
```

## Example API endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/tasks` | List tasks |
| `POST` | `/tasks` | Create a task |
| `PATCH` | `/tasks/{id}` | Update task status |
| `DELETE` | `/tasks/{id}` | Delete a task |
| `POST` | `/sessions/start` | Start a work session |
| `POST` | `/sessions/{id}/stop` | Stop a work session |
| `GET` | `/summary` | View project-level summary |

## Running tests

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

Or install in editable mode first:

```bash
python -m pip install -e .
python -m unittest discover -s tests
```

## Software design notes

TaskPulse separates responsibilities into layers:

- `models.py` contains data objects and validation helpers.
- `store.py` handles persistence and SQL.
- `services.py` enforces application rules.
- `cli.py` and `api.py` are user interfaces over the same service layer.
- `reports.py` handles output formatting and exports.

This separation keeps the code testable and makes it easier to add a GUI, a web dashboard, or extra database backends later.

## Future improvements

- Add recurring tasks.
- Add tags and saved filters.
- Add a small web dashboard.
- Add natural-language date parsing.
- Add calendar export using `.ics` files.
- Add richer analytics and charts.

## License

MIT License.
