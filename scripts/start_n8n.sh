#!/usr/bin/env bash
set -Eeuo pipefail

# Start the pinned local n8n release with execution payload retention disabled.
# Existing workflows and credentials stay in the default $HOME/.n8n profile.

readonly N8N_VERSION="2.49.8"
readonly N8N_PORT="5678"
readonly PROFILE_DIR="${HOME:?HOME must be set}/.n8n"

fail() {
  printf 'start_n8n: %s\n' "$1" >&2
  exit 1
}

command -v lsof >/dev/null 2>&1 || fail "lsof is required to check port ${N8N_PORT}."
command -v npm >/dev/null 2>&1 || fail "npm is required to run n8n ${N8N_VERSION}."
readonly NPM_BIN="$(command -v npm)"

# This script intentionally uses the existing default profile. Refuse to create a
# new, empty profile that could look like the user's existing n8n installation.
[[ -f "${PROFILE_DIR}/config" ]] || fail "Existing n8n config was not found; refusing to start a new profile."
[[ -f "${PROFILE_DIR}/database.sqlite" ]] || fail "Existing n8n SQLite database was not found; refusing to select another profile."

# Resolve the pinned package before asking to stop any currently running n8n.
version="$("${NPM_BIN}" exec --yes --package="n8n@${N8N_VERSION}" -- n8n --version 2>/dev/null)" \
  || fail "Could not resolve the pinned n8n package; the current process was left running."
[[ "${version}" == "${N8N_VERSION}" ]] || fail "Resolved n8n version did not match the required pin."

listener_pids() {
  lsof -nP -t -iTCP:"${N8N_PORT}" -sTCP:LISTEN 2>/dev/null | sort -u || true
}

occupied_pids="$(listener_pids)"
if [[ -n "${occupied_pids}" ]]; then
  # Never terminate an unrelated application that happens to own port 5678.
  for pid in ${occupied_pids}; do
    comm="$(ps -p "${pid}" -o comm= 2>/dev/null | xargs || true)"
    command_line="$(ps -p "${pid}" -o command= 2>/dev/null || true)"
    # n8n can set the Node process title to "n8n start" after startup, so `comm`
    # is not necessarily the original executable basename. Accept that exact
    # n8n process title as well as the known CLI entrypoint paths below.
    if [[ "${comm##*/}" != "n8n" \
      && "${comm##*/}" != "n8n start" \
      && "${command_line}" != *"/node_modules/n8n/bin/n8n"* \
      && "${command_line}" != *"/node_modules/.bin/n8n"* ]]; then
      fail "Port ${N8N_PORT} is occupied by a process that is not identifiable as n8n; no process was stopped."
    fi
  done

  printf 'n8n already occupies port %s. Stop it gracefully and restart with the protected settings? [y/N] ' "${N8N_PORT}"
  read -r answer
  [[ "${answer}" == "y" || "${answer}" == "Y" ]] || fail "Existing n8n process left running."
  for pid in ${occupied_pids}; do
    kill -TERM "${pid}" 2>/dev/null || true
  done
  for _ in {1..30}; do
    [[ -z "$(listener_pids)" ]] && break
    sleep 1
  done
  [[ -z "$(listener_pids)" ]] || fail "Existing n8n did not release port ${N8N_PORT}; no force-kill was attempted."
fi

export N8N_USER_FOLDER="${HOME}"
export N8N_HOST="127.0.0.1"
export N8N_PORT
export N8N_LISTEN_ADDRESS="127.0.0.1"
export EXECUTIONS_DATA_SAVE_ON_ERROR="none"
export EXECUTIONS_DATA_SAVE_ON_SUCCESS="none"
export EXECUTIONS_DATA_SAVE_ON_PROGRESS="false"
export EXECUTIONS_DATA_SAVE_MANUAL_EXECUTIONS="false"

# npm exec launches this shell with the configured environment. The shell verifies
# the actual child environment, then exec replaces this PID with n8n so the same
# settings flow directly into the running process.
exec "${NPM_BIN}" exec --yes --package="n8n@${N8N_VERSION}" -- sh -c '
  set -eu
  [ "${N8N_USER_FOLDER:-}" = "${HOME}" ]
  [ "${N8N_HOST:-}" = "127.0.0.1" ]
  [ "${N8N_PORT:-}" = "5678" ]
  [ "${N8N_LISTEN_ADDRESS:-}" = "127.0.0.1" ]
  [ "${EXECUTIONS_DATA_SAVE_ON_ERROR:-}" = "none" ]
  [ "${EXECUTIONS_DATA_SAVE_ON_SUCCESS:-}" = "none" ]
  [ "${EXECUTIONS_DATA_SAVE_ON_PROGRESS:-}" = "false" ]
  [ "${EXECUTIONS_DATA_SAVE_MANUAL_EXECUTIONS:-}" = "false" ]
  printf "Retention and localhost settings verified in n8n launch process.\n"
  exec n8n start
'
