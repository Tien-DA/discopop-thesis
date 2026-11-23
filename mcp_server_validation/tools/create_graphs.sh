#!/usr/bin/env bash
# Create the evaluation figures and statistics from the benchmark runs.
#
# Reads mcp_server_validation/runs and writes PDF figures to tools/figures.
# Uses the repository venv (venv/bin/python) when it exists, otherwise python3.
# Override the interpreter with PYTHON=/path/to/python ./create_graphs.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

if [[ -n "${PYTHON:-}" ]]; then
    PYTHON_BIN="$PYTHON"
elif [[ -x "$REPO_ROOT/venv/bin/python" ]]; then
    PYTHON_BIN="$REPO_ROOT/venv/bin/python"
else
    PYTHON_BIN="python3"
fi

if ! "$PYTHON_BIN" -c "import matplotlib, numpy, scipy" 2>/dev/null; then
    echo "Missing plotting dependencies for $PYTHON_BIN." >&2
    echo "Install them with: $PYTHON_BIN -m pip install matplotlib numpy scipy" >&2
    exit 1
fi

exec "$PYTHON_BIN" "$SCRIPT_DIR/create_figures.py" "$@"
