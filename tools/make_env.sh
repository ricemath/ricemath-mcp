#!/usr/bin/env bash
# Makes the Python environment of the gate. Needs the network; a person or the CI runs it, not a task run.
set -euo pipefail
ENV_DIR="${RICEMATH_MCP_ENV:-$HOME/.local/share/ricemath-mcp-env}"
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "Python 3.11 or later is necessary"; exit 1; }
"$PYTHON" -m venv "$ENV_DIR"
"$ENV_DIR/bin/python" -m pip install -q "mcp==2.4.1" pytest pytest-bdd pyyaml ruff build \
  "pyrmathunitsglue==0.1.2" "pyrmathdimensional==0.1.2" "pyrmathgum==0.1.2" "pyrmathuncertain==0.1.2"
echo "ready: $ENV_DIR"
