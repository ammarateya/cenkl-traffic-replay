#!/usr/bin/env bash
set -euo pipefail
git init submitted/source
git -C submitted/source fetch --depth 1 "$REPO" "$(cat revision)"
git -C submitted/source checkout --detach FETCH_HEAD
mkdir -p work
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=server -addext subjectAltName=DNS:server -keyout work/server-key.pem -out work/server-cert.pem >/dev/null 2>&1
docker compose -f compose.yaml build server
dc() { docker compose -p cenkl-smoke -f compose.yaml -f adapter.yaml "$@"; }
cleanup() { dc logs --no-color || true; dc down -v || true; }
trap cleanup EXIT
dc up -d --build server proxy-server proxy-client
for attempt in {1..3}; do
  if dc run --rm client && dc logs server | grep -F 'verified 3 TLS records'; then exit 0; fi
  dc up -d --force-recreate server
  sleep 2
done
exit 1
