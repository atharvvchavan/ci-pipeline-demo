#!/usr/bin/env bash
# Show what is deployed where. Add --markdown to print the history as a table.
set -euo pipefail

STATE="${DEPLOY_STATE_DIR:-$HOME/.commit-check-deploy}"

short() {
  if [[ "$1" == *@sha256:* ]]; then
    echo "sha256:${1##*@sha256:}" | cut -c1-19
  else
    echo "$1"
  fi
}

if [[ "${1:-}" == "--markdown" ]]; then
  echo "| Time | Environment | Action | Image |"
  echo "|---|---|---|---|"
  if [[ -f "$STATE/history.log" ]]; then
    while read -r time env action image; do
      echo "| $time | $env | $action | \`$(short "$image")\` |"
    done < "$STATE/history.log"
  fi
  exit 0
fi

for env in staging production; do
  port=8001
  if [[ "$env" == production ]]; then port=8000; fi
  cur="$(cat "$STATE/$env.current" 2>/dev/null || echo "-")"
  prev="$(cat "$STATE/$env.previous" 2>/dev/null || echo "-")"
  live="$(curl -fs --max-time 2 "http://localhost:$port/health" 2>/dev/null || echo "not answering")"
  echo "== $env (port $port)"
  echo "   current : $(short "$cur")"
  echo "   previous: $(short "$prev")"
  echo "   live    : $live"
done

echo
echo "== last deploys"
if [[ -f "$STATE/history.log" ]]; then
  tail -n 10 "$STATE/history.log" | while read -r time env action image; do
    echo "   $time  $env  $action  $(short "$image")"
  done
else
  echo "   (none yet)"
fi