#!/bin/sh
# Restore the official Freefall.app from the backup made by ./install.sh.
#
#   ./restore.sh
#   ./restore.sh --app /path/Freefall.app
set -eu

APP="${FREEFALL_APP:-/Applications/Freefall.app}"
while [ $# -gt 0 ]; do
  case "$1" in
    --app) APP="$2"; shift 2 ;;
    -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

[ -d "$APP.orig" ] || { echo "error: backup not found: $APP.orig" >&2; exit 1; }

if pgrep -x Freefall >/dev/null 2>&1; then
  echo "==> Freefall is running; asking it to quit..."
  osascript -e 'tell application "Freefall" to quit' >/dev/null 2>&1 || true
  i=0
  while pgrep -x Freefall >/dev/null 2>&1 && [ "$i" -lt 10 ]; do
    sleep 1
    i=$((i + 1))
  done
  if pgrep -x Freefall >/dev/null 2>&1; then
    echo "error: Freefall is still running. Quit it, then run ./restore.sh again." >&2
    exit 1
  fi
fi

rm -rf "$APP"
ditto "$APP.orig" "$APP"
codesign --verify --strict "$APP" >/dev/null 2>&1 || true
echo "==> Restored the official Freefall.app from $APP.orig"
