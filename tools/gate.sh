#!/usr/bin/env bash
# Every check of the repository. Offline. The last line of a green run is "GATE GREEN".
set -euo pipefail
cd "$(dirname "$0")/.."
ENV_DIR="${RICEMATH_MCP_ENV:-$HOME/.local/share/ricemath-mcp-env}"
PY="$ENV_DIR/bin/python"
[ -x "$PY" ] || { echo "FAILED: no Python environment at $ENV_DIR (see tools/make_env.sh)"; exit 1; }
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/python"

echo "== shell syntax"; for f in tools/*.sh; do bash -n "$f"; done
echo "== packages"; "$PY" -c "import mcp, pytest_bdd, pyrmathunitsglue, pyrmathdimensional, pyrmathgum, pyrmathuncertain"
echo "== ruff"; "$PY" -m ruff check --no-cache python tools tests; "$PY" -m ruff format --no-cache --check python tools tests
echo "== catalog drift"; "$PY" tools/gen_catalog.py --check; "$PY" tools/gen_llms.py --check
echo "== skill drift"; "$PY" tools/gen_skill.py --check
echo "== release"; "$PY" tools/check_release.py
echo "== name package"; "$PY" tools/check_name_package.py
echo "== pytest";"$PY" -m pytest -p no:cacheprovider tests
echo "GATE GREEN"
