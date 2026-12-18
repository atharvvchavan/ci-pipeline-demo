#!/usr/bin/env bash
# Put one image into one environment. If the new version is unhealthy, put the old one back.
# Usage: deploy/deploy.sh <staging|production> <image>
set -euo pipefail

ENV_NAME="${1:-}"
IMAGE="${2:-}"
if [[ -z "$ENV_NAME" || -z "$IMAGE" ]]; then
  echo "Usage: $0 <staging|production> <image>"
  exit 2
fi
if [[ "$IMAGE" == -* ]]; then
  echo "Bad image name: $IMAGE"
  exit 2
fi

case "$ENV_NAME" in
  staging)    PORT=8001 ;;
  production) PORT=8000 ;;
  *) echo "Environment must be staging or production"; exit 2 ;;
esac

NAME="commit-check-$ENV_NAME"
STATE="${DEPLOY_STATE_DIR:-$HOME/.commit-check-deploy}"
CURRENT="$STATE/$ENV_NAME.current"
PREVIOUS="$STATE/$ENV_NAME.previous"
mkdir -p "$STATE"

log() { echo "$(date -Is) $ENV_NAME $1 $2" >> "$STATE/history.log"; }

start() {
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker run -d --restart unless-stopped --name "$NAME" -p "$PORT:8000" \
    -e APP_NAME="Commit Check ($ENV_NAME)" "$1" >/dev/null
}

healthy() {
  for _ in $(seq 1 "${HEALTH_TRIES:-20}"); do
    if curl -fs "http://localhost:$PORT/health" >/dev/null; then
      return 0
    fi
    sleep 1
  done
  return 1
}

OLD=""
if [[ -f "$CURRENT" ]]; then
  OLD="$(cat "$CURRENT")"
fi

echo ">>> Deploying $IMAGE to $ENV_NAME (port $PORT)"
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker pull "$IMAGE"
start "$IMAGE"

if healthy; then
  RUNNING="$(docker inspect -f '{{.Config.Image}}' "$NAME")"
  if [[ "$RUNNING" != "$IMAGE" ]]; then
    echo ">>> FAIL: running image is $RUNNING, expected $IMAGE"
    exit 1
  fi
  if [[ -n "$OLD" && "$OLD" != "$IMAGE" ]]; then
    echo "$OLD" > "$PREVIOUS"
  fi
  echo "$IMAGE" > "$CURRENT"
  log "${DEPLOY_ACTION:-deploy}" "$IMAGE"
  echo ">>> OK: $ENV_NAME is running $IMAGE"
  exit 0
fi

echo ">>> FAIL: $ENV_NAME did not become healthy"
docker logs --tail 20 "$NAME" 2>&1 || true
log "failed" "$IMAGE"
if [[ -n "$OLD" ]]; then
  echo ">>> Automatic rollback to $OLD"
  start "$OLD"
  if healthy; then
    log "auto-rollback" "$OLD"
    echo ">>> Rolled back. $ENV_NAME is running $OLD again."
  else
    echo ">>> The rollback failed too. Fix it by hand."
  fi
else
  echo ">>> Nothing to roll back to (this was the first deploy)."
fi
exit 1