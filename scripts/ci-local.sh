#!/usr/bin/env bash
# Runs the same checks as the GitHub pipeline, on your own machine.
set -euo pipefail
cd "$(dirname "$0")/.."

echo ">>> Lint";      ruff check .
echo ">>> Format";    ruff format --check .
echo ">>> Types";     mypy
echo ">>> Tests";     pytest
echo ">>> Security";  bandit -q -r commitcheck
echo ">>> Audit";     pip-audit -r requirements.txt

echo
echo "All checks passed. Safe to push."