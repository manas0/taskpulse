# Architecture

TaskPulse follows a small layered architecture.

## Layers

1. **Models**: immutable dataclasses and validation helpers.
2. **Store**: SQLite repository layer. This is the only layer that writes SQL.
3. **Services**: application rules shared by the CLI and API.
4. **Interfaces**: `cli.py` and `api.py` expose the app to users.
5. **Reports**: formatting and exports.

## Why SQLite?

SQLite is built into Python and is appropriate for local-first applications. It
also makes the project easy to run without Docker, cloud accounts, or external
services.

## Why no third-party dependencies?

The first version intentionally uses the standard library only. This keeps the
project easy to review and demonstrates core Python knowledge: `argparse`,
`sqlite3`, `dataclasses`, `http.server`, `json`, `csv`, and `unittest`.

## Extension points

- Replace `http.server` with FastAPI.
- Add a React or HTMX dashboard.
- Add recurring tasks.
- Add `.ics` calendar export.
- Add project budgets and richer analytics.
