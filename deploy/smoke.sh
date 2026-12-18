#!/usr/bin/env bash
# Quick checks on a running environment.
# Usage: deploy/smoke.sh <base-url> [expected-commit]
set -euo pipefail

URL="${1:?Usage: smoke.sh <base-url> [expected-commit]}"
EXPECTED="${2:-}"

pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; exit 1; }
post() { curl -fs -X POST "$URL/api/check" -H 'Content-Type: application/json' -d "$1"; }

health="$(curl -fs "$URL/health")" || fail "health does not answer"
grep -Eq '"status": ?"ok"' <<<"$health" || fail "health is not ok: $health"
pass "health answers"

if [[ -n "$EXPECTED" ]]; then
  grep -Eq "\"commit\": ?\"$EXPECTED\"" <<<"$health" || fail "wrong commit is running: $health"
  pass "running commit is ${EXPECTED:0:7}"
fi

good="$(post '{"message":"feat(api): add login endpoint"}')" || fail "check endpoint does not answer"
grep -Eq '"valid": ?true' <<<"$good" || fail "a good message was rejected"
pass "good message is valid"

bad="$(post '{"message":"Fixed stuff."}')" || fail "check endpoint does not answer"
grep -Eq '"valid": ?false' <<<"$bad" || fail "a bad message was accepted"
pass "bad message is rejected"