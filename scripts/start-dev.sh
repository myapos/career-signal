#!/usr/bin/env bash
set -u

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." || exit 1

if (( $# > 1 )) || { (( $# == 1 )) && [[ -z $1 || $1 == -* ]]; }; then
  printf 'Usage: %s [compose-project-name]\n' "$0" >&2
  exit 2
fi

for command in docker uv npm; do
  if ! command -v "$command" >/dev/null 2>&1; then
    printf 'Missing required command: %s\n' "$command" >&2
    exit 1
  fi
done
if [[ ! -f .env ]]; then
  printf 'Missing .env; follow the local database setup in README.md.\n' >&2
  exit 1
fi

compose=(docker compose)
if (( $# == 1 )); then
  compose+=(-p "$1")
fi

set -m
pids=()
cleanup() {
  local pid
  trap - EXIT INT TERM
  for pid in "${pids[@]}"; do
    if kill -0 "$pid" 2>/dev/null; then
      kill -TERM -- "-$pid" 2>/dev/null || true
    fi
  done
  for pid in "${pids[@]}"; do
    wait "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf 'Starting database, API, and web server. Press Ctrl+C to stop the API and web server.\n'
"${compose[@]}" up -d --wait --wait-timeout 60 db meta studio &
db_pid=$!
pids+=("$db_pid")
uv run --env-file .env --no-sync uvicorn careersignal.api:app \
  --host 127.0.0.1 --reload --reload-dir src &
api_pid=$!
pids+=("$api_pid")
npm --prefix web run dev -- --strictPort &
web_pid=$!
pids+=("$web_pid")

while true; do
  for service in api web; do
    if [[ $service == api ]]; then
      pid=$api_pid
    else
      pid=$web_pid
    fi
    if ! kill -0 "$pid" 2>/dev/null; then
      wait "$pid"
      status=$?
      printf '%s server exited (status %s).\n' "$service" "$status" >&2
      if (( status == 0 )); then
        exit 1
      fi
      exit "$status"
    fi
  done

  if [[ -n $db_pid ]] && ! kill -0 "$db_pid" 2>/dev/null; then
    wait "$db_pid"
    status=$?
    if (( status != 0 )); then
      printf 'Database services failed to start (status %s).\n' "$status" >&2
      exit "$status"
    fi
    db_pid=
    pids=("$api_pid" "$web_pid")
    if ! uv run --env-file .env --no-sync python -m careersignal db-health; then
      printf 'Database is not ready. Check the selected project, .env, and migrations in README.md.\n' >&2
      exit 1
    fi
    printf 'Database is ready. API: http://127.0.0.1:8000/docs  Web: http://127.0.0.1:5173/  Studio: http://127.0.0.1:55300/\n'
  fi
  sleep 1
done
