#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT=8765
HOSTS_BACKUP="$(mktemp)"
PASSWD_BACKUP="$(mktemp)"
DEMO_FILE="/tmp/sysaudit-demo-largefile.bin"
DEMO_PACKAGE="sl"
FILE_SIZE_MB=100
SERVER_PID=""
DEMO_USER="sysauditdemo"

log() {
  echo "[demo] $*"
}

step() {
  echo
  echo "========== $* =========="
}

restore_drift() {
  if [[ -n "${SERVER_PID}" ]]; then
    kill "${SERVER_PID}" >/dev/null 2>&1 || true
    SERVER_PID=""
  fi
  if [[ -f "${HOSTS_BACKUP}" ]]; then
    cat "${HOSTS_BACKUP}" > /etc/hosts || true
  fi
  if [[ -f "${PASSWD_BACKUP}" ]]; then
    cat "${PASSWD_BACKUP}" > /etc/passwd || true
  fi
  if [[ -f "${DEMO_FILE}" ]]; then
    rm -f "${DEMO_FILE}" || true
  fi
  apt-get remove -y "${DEMO_PACKAGE}" libgpm2 >/dev/null 2>&1 && apt-get autoremove -y >/dev/null 2>&1 || true
}

cleanup() {
  log "Cleanup: restoring modified files and stopping temporary services."
  restore_drift
  rm -f "${HOSTS_BACKUP}"
  rm -f "${PASSWD_BACKUP}"
}
trap cleanup EXIT

run_snapshot() {
  local out
  out="$(bash "${ROOT_DIR}/scripts/collect.sh" | python3 "${ROOT_DIR}/scripts/snapshot.py")"
  echo "${out}" >&2
  echo "${out}" | sed -n 's/^Snapshot saved: //p' | head -n1
}

diff_and_label() {
  local label="$1"
  local old_path="$2"
  local new_path="$3"
  local expectation="$4"
  step "${label}"
  log "Old snapshot: ${old_path}"
  log "New snapshot: ${new_path}"
  log "Expectation: ${expectation}"
  python3 "${ROOT_DIR}/scripts/diff.py" "${old_path}" "${new_path}"
}

wait_for_user() {
  echo
  read -p "Press ENTER to continue to the next step..."
  echo
}

step "1/10 Baseline snapshot"
BASELINE_PATH="$(run_snapshot)"
log "Baseline snapshot: ${BASELINE_PATH}"

if [[ -z "${BASELINE_PATH}" ]]; then
  echo "Could not determine baseline snapshot path."
  exit 1
fi

wait_for_user

step "2/10 Control snapshot without changes"
CONTROL_PATH="$(run_snapshot)"
log "Control snapshot: ${CONTROL_PATH}"

if [[ -z "${CONTROL_PATH}" ]]; then
  echo "Could not determine control snapshot path."
  exit 1
fi

wait_for_user

diff_and_label \
  "3/10 No-drift check (baseline -> control)" \
  "${BASELINE_PATH}" \
  "${CONTROL_PATH}" \
  "No drift expected."

wait_for_user

step "4/10 Apply intentional drift"
log "Backing up /etc/hosts and /etc/passwd."
cat /etc/hosts > "${HOSTS_BACKUP}"
cat /etc/passwd > "${PASSWD_BACKUP}"

log "Drift case A: append a demo host entry to /etc/hosts."
echo "127.0.0.1 sysaudit-demo.local" >> /etc/hosts

log "Drift case B: append a demo user in /etc/passwd (UID 1999)."
echo "${DEMO_USER}:x:1999:1999::/home/${DEMO_USER}:/bin/sh" >> /etc/passwd

log "Drift case C: start a temporary HTTP listener on 127.0.0.1:${PORT}."
python3 -m http.server "${PORT}" --bind 127.0.0.1 >/tmp/sysaudit-demo-http.log 2>&1 &
SERVER_PID="$!"
sleep 2

log "Drift case D: install a package (${DEMO_PACKAGE})."
apt-get update >/dev/null 2>&1 && apt-get install -y "${DEMO_PACKAGE}" >/dev/null 2>&1 || true

log "Drift case E: write a large file to simulate disk usage change (${FILE_SIZE_MB}MB)."
dd if=/dev/zero of="${DEMO_FILE}" bs=1M count="${FILE_SIZE_MB}" >/dev/null 2>&1

wait_for_user

step "5/10 Snapshot while drift is active"
DRIFT_PATH="$(run_snapshot)"
log "Drifted snapshot: ${DRIFT_PATH}"

if [[ -z "${DRIFT_PATH}" ]]; then
  echo "Could not determine drifted snapshot path."
  exit 1
fi

diff_and_label \
  "6/10 Drift check (control -> drifted)" \
  "${CONTROL_PATH}" \
  "${DRIFT_PATH}" \
  "Drift expected (hosts, users, ports, package, and disk usage)."

wait_for_user

step "7/10 Revert drift and take recovered snapshot"
log "Restoring /etc/hosts and /etc/passwd, stopping temporary listener."
restore_drift
sync
sleep 1
RECOVERED_PATH="$(run_snapshot)"
log "Recovered snapshot: ${RECOVERED_PATH}"

if [[ -z "${RECOVERED_PATH}" ]]; then
  echo "Could not determine recovered snapshot path."
  exit 1
fi

diff_and_label \
  "8/10 Recovered no-drift check (baseline -> recovered)" \
  "${BASELINE_PATH}" \
  "${RECOVERED_PATH}" \
  "No drift expected after rollback."

wait_for_user

echo
log "Demo finished successfully."
log "Generated snapshots:"
log "  baseline : ${BASELINE_PATH}"
log "  control  : ${CONTROL_PATH}"
log "  drifted  : ${DRIFT_PATH}"
log "  recovered: ${RECOVERED_PATH}"
