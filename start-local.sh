#!/usr/bin/env bash

set -euo pipefail

SCRIPT_PATH="${BASH_SOURCE[0]}"
SCRIPT_DIR="${SCRIPT_PATH%/*}"
if [[ "${SCRIPT_DIR}" == "${SCRIPT_PATH}" ]]; then
  SCRIPT_DIR="."
fi
ROOT_DIR="$(cd -- "${SCRIPT_DIR}" && pwd)"
VENV_DIR="${ROOT_DIR}/.venv"
VENV_PYTHON=""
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

find_system_python() {
  for candidate in python3 python; do
    if command -v "${candidate}" >/dev/null 2>&1 && \
      "${candidate}" -c 'import sys; raise SystemExit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
      printf '%s\n' "${candidate}"
      return 0
    fi
  done
  return 1
}

find_venv_python() {
  local candidate
  for candidate in "${VENV_DIR}/bin/python" "${VENV_DIR}/Scripts/python.exe"; do
    if [[ -x "${candidate}" ]] && \
      "${candidate}" -c \
        'import sys; raise SystemExit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
      printf '%s\n' "${candidate}"
      return 0
    fi
  done
  return 1
}

if ! VENV_PYTHON="$(find_venv_python)"; then
  if [[ -L "${VENV_DIR}" ]]; then
    echo "${VENV_DIR} is a symbolic link; move or remove it first." >&2
    exit 1
  fi
  if [[ -e "${VENV_DIR}" && ! -d "${VENV_DIR}" ]]; then
    echo "${VENV_DIR} exists but is not a directory; move or remove it first." >&2
    exit 1
  fi
  if [[ -d "${VENV_DIR}" && ! -f "${VENV_DIR}/pyvenv.cfg" ]]; then
    echo "${VENV_DIR} is not a recognizable virtual environment; move or remove it first." >&2
    exit 1
  fi

  if ! SYSTEM_PYTHON="$(find_system_python)"; then
    echo "Python 3.9 or newer is required." >&2
    exit 1
  fi

  if [[ -d "${VENV_DIR}" ]]; then
    echo "Recreating unusable virtual environment in ${VENV_DIR}..."
    "${SYSTEM_PYTHON}" -m venv --clear "${VENV_DIR}"
  else
    echo "Creating virtual environment in ${VENV_DIR}..."
    "${SYSTEM_PYTHON}" -m venv "${VENV_DIR}"
  fi

  if ! VENV_PYTHON="$(find_venv_python)"; then
    echo "The virtual environment was created but its Python is not usable." >&2
    exit 1
  fi
fi

if [[ "${REINSTALL}" == true ]] || ! "${VENV_PYTHON}" -c \
  'import flask, flask_socketio, httpx, dotenv, websocket, ha_workbench' >/dev/null 2>&1; then
  if ! "${VENV_PYTHON}" -m pip --version >/dev/null 2>&1; then
    echo "Bootstrapping pip in the virtual environment..."
    "${VENV_PYTHON}" -m ensurepip --upgrade
  fi
  echo "Ensuring pip supports editable pyproject installs..."
  "${VENV_PYTHON}" -m pip install --upgrade 'pip>=21.3'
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
