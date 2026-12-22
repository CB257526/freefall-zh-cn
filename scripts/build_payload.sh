#!/bin/sh
# Build the zh-Hans payload from the Freefall source tree.
#
#   ./scripts/build_payload.sh            # inject + build + package payload/<version>/
#   FREEFALL_CONFIG=debug ./scripts/build_payload.sh
#   FREEFALL_SIGN_ID="Developer ID Application: ..." ./scripts/build_payload.sh
#
# Requires macOS 14+, Swift 6 (Xcode Command Line Tools), Python 3.11+.
# The original Freefall repo is never modified: everything happens in .staging/.
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
REPO="${FREEFALL_REPO:-$ROOT/../freefall}"

command -v python3 >/dev/null 2>&1 || { echo "error: python3 is required" >&2; exit 1; }
command -v swift >/dev/null 2>&1 || { echo "error: Swift toolchain is required (xcode-select --install)" >&2; exit 1; }

echo "==> [1/4] inject (stage + patches + textwrap + resources)"
python3 scripts/inject.py --repo "$REPO"

STAGE="$ROOT/.staging"
APP_STAGE="$STAGE/app"
VERSION="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP_STAGE/Resources/Freefall-Info.plist")"
ARCH="$(uname -m)"
echo "    upstream version: $VERSION ($ARCH)"

echo "==> [2/4] build injected app with the upstream bundle.sh"
# Keep SwiftPM's .build cache, but move the previous app bundle aside so
# bundle.sh never has to bulk-delete an existing Freefall.app.
if [ -d "$APP_STAGE/build" ]; then
  mv "$APP_STAGE/build" "$STAGE/previous-build-$(date +%s)"
fi
(
  cd "$APP_STAGE"
  FREEFALL_L10N_RESOURCES="$STAGE/resources" \
  FREEFALL_CONFIG="${FREEFALL_CONFIG:-release}" \
  FREEFALL_SIGNING="${FREEFALL_SIGNING:-adhoc}" \
  FREEFALL_LOCAL_SIGN=0 \
  FREEFALL_SIGN_ID="${FREEFALL_SIGN_ID:-}" \
    ./scripts/bundle.sh
)

BUILT="$APP_STAGE/build/Freefall.app"
[ -d "$BUILT" ] || { echo "error: build did not produce $BUILT" >&2; exit 1; }

echo "==> [3/4] package payload/$VERSION"
OUT="$ROOT/payload/$VERSION"
if [ -d "$OUT" ]; then
  mkdir -p "$STAGE"
  mv "$OUT" "$STAGE/previous-payload-$VERSION-$(date +%s)"
fi
mkdir -p "$OUT"
cp "$BUILT/Contents/MacOS/Freefall" "$OUT/Freefall"
chmod +x "$OUT/Freefall"
cp -R "$BUILT/Contents/Resources/zh-Hans.lproj" "$OUT/zh-Hans.lproj"
mkdir -p "$OUT/i18n"
cp -R "$BUILT/Contents/Resources/i18n/zh-Hans" "$OUT/i18n/zh-Hans"
cp "$APP_STAGE/Resources/Freefall.entitlements" "$OUT/Freefall.entitlements"

COMMIT="${FREEFALL_COMMIT:-$(git -C "$REPO" rev-parse --short HEAD 2>/dev/null || echo unknown)}"
BUILT_AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
cat > "$OUT/version.json" <<EOF
{
  "upstream_version": "$VERSION",
  "upstream_commit": "$COMMIT",
  "arch": "$ARCH",
  "min_macos": "14.0",
  "bundle_id": "ai.freefall.app",
  "language": "zh-Hans",
  "project_version": "0.1.0",
  "built_at": "$BUILT_AT"
}
EOF

echo "==> [4/4] done"
echo "    payload: $OUT"
echo "    files:   $(ls "$OUT" | tr '\n' ' ')"
echo "    next:    ./install.sh --payload \"$OUT\""
