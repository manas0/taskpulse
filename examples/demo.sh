#!/usr/bin/env bash
set -euo pipefail

DB="./demo-taskpulse.sqlite"
rm -f "$DB"

taskpulse --db "$DB" init
taskpulse --db "$DB" add "Prepare Python debugging examples" --project teaching --priority 1 --due 2026-07-10
taskpulse --db "$DB" add "Review object-oriented design notes" --project learning --priority 2
taskpulse --db "$DB" list
taskpulse --db "$DB" start --task 1 --notes "Drafted examples for office hours"
taskpulse --db "$DB" stop
taskpulse --db "$DB" done 1
taskpulse --db "$DB" summary
taskpulse --db "$DB" export --format json --output demo-export.json
