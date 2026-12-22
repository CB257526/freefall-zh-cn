#!/bin/sh
# Patch an installed, official Freefall.app with the prebuilt zh-Hans payload.
#
#   ./install.sh                                  # /Applications/Freefall.app + payload/<its version>
#   ./install.sh --app /path/Freefall.app         # another installed copy
#   ./install.sh --payload payload/0.3.0          # explicit payload directory
#
# No compiler is needed on the user's Mac. The original app is backed up once
# as Freefall.app.orig; ./restore.sh puts it back. Only built-in macOS tools
# are used (sh, PlistBuddy, codesign, ditto, xattr).
set -eu

ROOT="$(cd "$(dirname "$0")" && pwd)"
APP="${FREEFALL_APP:-/Applications/Freefall.app}"
PAYLOAD=""

while [ $# -gt 0 ]; do
  case "$1" in
    --app) APP="$2"; shift 2 ;;
    --payload) PAYLOAD="$2"; shift 2 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
done

# Convenience: if the default path is missing, try ~/Applications too.
if [ -z "${FREEFALL_APP:-}" ] && [ "$APP" = "/Applications/Freefall.app" ] && [ ! -d "$APP" ] \
   && [ -d "$HOME/Applications/Freefall.app" ]; then
  APP="$HOME/Applications/Freefall.app"
fi

[ "$(uname -s)" = Darwin ] || { echo "error: Freefall runs on macOS only." >&2; exit 1; }
[ "$(uname -m)" = arm64 ] || { echo "error: Freefall supports Apple silicon (arm64) only." >&2; exit 1; }
[ -d "$APP" ] || { echo "error: Freefall.app not found at $APP (use --app /path/Freefall.app)." >&2; exit 1; }
[ -f "$APP/Contents/Info.plist" ] || { echo "error: $APP is not a Freefall app bundle." >&2; exit 1; }

PB=/usr/libexec/PlistBuddy
VERSION="$($PB -c 'Print :CFBundleShortVersionString' "$APP/Contents/Info.plist" 2>/dev/null || true)"
BUNDLE_ID="$($PB -c 'Print :CFBundleIdentifier' "$APP/Contents/Info.plist" 2>/dev/null || true)"
[ "$BUNDLE_ID" = "ai.freefall.app" ] || { echo "error: $APP is not Freefall (bundle id: ${BUNDLE_ID:-unknown})." >&2; exit 1; }
[ -n "$VERSION" ] || { echo "error: could not read Freefall version from $APP." >&2; exit 1; }

if [ -z "$PAYLOAD" ]; then
  PAYLOAD="$ROOT/payload/$VERSION"
fi
[ -d "$PAYLOAD" ] || {
  echo "error: no payload for Freefall $VERSION (looked in $PAYLOAD)." >&2
  echo "       This version is not adapted yet. Update the localization package, or install a supported version." >&2
  exit 1
}
[ -x "$PAYLOAD/Freefall" ] || { echo "error: payload is missing the compiled Freefall binary: $PAYLOAD/Freefall" >&2; exit 1; }
[ -d "$PAYLOAD/zh-Hans.lproj" ] || { echo "error: payload is missing zh-Hans.lproj" >&2; exit 1; }
[ -d "$PAYLOAD/i18n/zh-Hans" ] || { echo "error: payload is missing i18n/zh-Hans" >&2; exit 1; }
if [ -f "$PAYLOAD/version.json" ]; then
  P_VER="$(sed -n 's/.*"upstream_version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$PAYLOAD/version.json" | head -n 1)"
  if [ -n "$P_VER" ] && [ "$P_VER" != "$VERSION" ]; then
    echo "error: payload is for Freefall $P_VER, but $APP is $VERSION." >&2
    exit 1
  fi
fi

if [ ! -w "$APP/Contents" ]; then
  echo "error: no write permission for $APP. Run again with sudo, or pass --app to a copy you own." >&2
  exit 1
fi

# Ask a running Freefall to quit; never force-kill it.
if pgrep -x Freefall >/dev/null 2>&1; then
  echo "==> Freefall is running; asking it to quit..."
  osascript -e 'tell application "Freefall" to quit' >/dev/null 2>&1 || true
  i=0
  while pgrep -x Freefall >/dev/null 2>&1 && [ "$i" -lt 10 ]; do
    sleep 1
    i=$((i + 1))
  done
  if pgrep -x Freefall >/dev/null 2>&1; then
    echo "error: Freefall is still running. Quit it, then run ./install.sh again." >&2
    exit 1
  fi
fi

echo "==> Backing up the original app once: $APP.orig"
if [ ! -d "$APP.orig" ]; then
  ditto "$APP" "$APP.orig"
fi

echo "==> Installing payload for Freefall $VERSION"
cp "$PAYLOAD/Freefall" "$APP/Contents/MacOS/Freefall"
chmod +x "$APP/Contents/MacOS/Freefall"
rm -rf "$APP/Contents/Resources/zh-Hans.lproj"
ditto "$PAYLOAD/zh-Hans.lproj" "$APP/Contents/Resources/zh-Hans.lproj"
mkdir -p "$APP/Contents/Resources/i18n"
rm -rf "$APP/Contents/Resources/i18n/zh-Hans"
ditto "$PAYLOAD/i18n/zh-Hans" "$APP/Contents/Resources/i18n/zh-Hans"

echo "==> Marking the bundle as zh-Hans"
$PB -c 'Set :CFBundleDevelopmentRegion zh-Hans' "$APP/Contents/Info.plist" >/dev/null 2>&1 \
  || $PB -c 'Add :CFBundleDevelopmentRegion string zh-Hans' "$APP/Contents/Info.plist"
$PB -c 'Delete :CFBundleLocalizations' "$APP/Contents/Info.plist" >/dev/null 2>&1 || true
$PB -c 'Add :CFBundleLocalizations array' "$APP/Contents/Info.plist"
$PB -c 'Add :CFBundleLocalizations:0 string zh-Hans' "$APP/Contents/Info.plist"
plutil -lint "$APP/Contents/Info.plist" >/dev/null

echo "==> Re-signing (ad-hoc, hardened runtime)"
resign() {
  if [ -f "$PAYLOAD/Freefall.entitlements" ]; then
    codesign --force "$@" --options runtime --entitlements "$PAYLOAD/Freefall.entitlements" --sign - "$APP"
  else
    codesign --force "$@" --options runtime --sign - "$APP"
  fi
}
if ! resign; then
  echo "warning: standard re-sign failed; retrying with --deep..." >&2
  if ! resign --deep; then
    echo "error: re-sign failed; restoring the original app from $APP.orig" >&2
    rm -rf "$APP"
    ditto "$APP.orig" "$APP"
    exit 1
  fi
fi
codesign --verify --strict "$APP"
xattr -dr com.apple.quarantine "$APP" >/dev/null 2>&1 || true

echo "==> Done. Freefall $VERSION at $APP is now in Simplified Chinese."
echo "    Because the signature changed, macOS asks once again for Screen Recording / Accessibility / Microphone."
echo "    Restore the official app with: ./restore.sh --app \"$APP\""
