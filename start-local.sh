#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${ROOT_DIR}/.venv"
SETUP_ONLY=false
REINSTALL=false

usage() {
  cat <<'EOF'
Usage: ./start-local.sh [--setup-only] [--reinstall]

  --setup-only  Create the environment without starting the server.
  --reinstall   Reinstall the project and its runtime dependencies.
EOF
}

for arg in "$@"; do
  case "${arg}" in
    --setup-only) SETUP_ONLY=true ;;
    --reinstall) REINSTALL=true ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: ${arg}" >&2; usage >&2; exit 2 ;;
  esac
done

cd "${ROOT_DIR}"

if [[ ! -x "${VENV_DIR}/bin/python" ]]; then
  SYSTEM_PYTHON=""
  for candidate in python3 python; do
    if command -v "${candidate}" >/dev/null 2>&1 && \
      "${candidate}" -c 'import sys; raise SystemExit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
      SYSTEM_PYTHON="${candidate}"
      break
    fi
  done

  if [[ -z "${SYSTEM_PYTHON}" ]]; then
    echo "Python 3.9 or newer is required." >&2
    exit 1
  fi

  echo "Creating virtual environment in ${VENV_DIR}..."
  "${SYSTEM_PYTHON}" -m venv "${VENV_DIR}"
fi

VENV_PYTHON="${VENV_DIR}/bin/python"

if [[ "${REINSTALL}" == true ]] || ! "${VENV_PYTHON}" -c \
  'import flask, flask_socketio, httpx, dotenv, websocket, ha_workbench' >/dev/null 2>&1; then
  echo "Installing HA API Workbench and runtime dependencies..."
  "${VENV_PYTHON}" -m pip install -e .
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example."
fi

if [[ "${SETUP_ONLY}" == true ]]; then
  echo "Local environment is ready."
  exit 0
fi

echo "Starting HA API Workbench (host and port are configured in .env)..."
exec "${VENV_PYTHON}" wsgi.py
