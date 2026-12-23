#!/usr/bin/env bash
# Publish provider snapshots and link current observations for the dashboard.
set -u

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." || exit 1

run_cli() {
  uv run --env-file .env --no-sync python -m careersignal "$@"
}

started=$SECONDS
trap 'printf "Total sync time: %ss\n" "$((SECONDS - started))"' EXIT

sync_provider() {
  local provider=$1
  shift
  local provider_started=$SECONDS
  printf 'Syncing %s. Results appear when the provider finishes.\n' "$provider"
  if ! run_cli ingest "$provider" "$@"; then
    printf '%s sync failed after %ss. Continuing.\n' \
      "$provider" "$((SECONDS - provider_started))" >&2
    return 1
  else
    printf '%s sync finished in %ss.\n' \
      "$provider" "$((SECONDS - provider_started))"
  fi
}

# Give each background sync its own process group so cancellation reaches uv
# and Python as well as the shell function running them.
set -m
provider_pids=()

cancel_syncs() {
  local exit_code=$1 pid
  for pid in "${provider_pids[@]}"; do
    kill -TERM -- "-$pid" 2>/dev/null || true
  done
  wait
  exit "$exit_code"
}

trap 'cancel_syncs 130' INT
trap 'cancel_syncs 143' TERM
sync_provider jobicy &
provider_pids+=("$!")
sync_provider remote-ok &
provider_pids+=("$!")
sync_provider jooble-gr --keywords "${1:-FastAPI}" &
provider_pids+=("$!")

status=0
for pid in "${provider_pids[@]}"; do
  wait "$pid" || status=1
done
trap - INT TERM
set +m

linking_started=$SECONDS
printf 'Linking observations to canonical jobs.\n'
while true; do
  result=$(run_cli canonicalize --limit 1000) || exit 1
  printf '%s\n' "$result"
  [[ $result == '{"linked": 1000}' ]] || break
done

printf 'Linking finished in %ss.\n' "$((SECONDS - linking_started))"
exit "$status"
