#!/usr/bin/env bash
# Put the previous release back. Running it twice swaps back again.
# Usage: deploy/rollback.sh <staging|production>
set -euo pipefail

ENV_NAME="${1:-}"
if [[ -z "$ENV_NAME" ]]; then
  echo "Usage: $0 <staging|production>"
  exit 2
fi

STATE="${DEPLOY_STATE_DIR:-$HOME/.commit-check-deploy}"
PREVIOUS="$STATE/$ENV_NAME.previous"
if [[ ! -f "$PREVIOUS" ]]; then
  echo "No previous release recorded for $ENV_NAME. Nothing to roll back to."
  exit 1
fi

TARGET="$(cat "$PREVIOUS")"
echo ">>> Rolling back $ENV_NAME to $TARGET"
DEPLOY_ACTION=rollback exec bash "$(dirname "$0")/deploy.sh" "$ENV_NAME" "$TARGET"