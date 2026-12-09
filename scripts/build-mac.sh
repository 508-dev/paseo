#!/usr/bin/env bash
# Run from the composed Paseo checkout on a disposable macOS runner.
set -euo pipefail
out=$1
arch=$2
mkdir -p "$out"
node scripts/npm-retry.mjs ci
# Ad-hoc signing has no certificate for Apple's timestamp service. Keep any
# Electron feed scoped to the distributor. This release ships manual ZIPs.
# Electron Builder skips signing on pull requests by default. This build uses
# only the explicit ad-hoc identity, so leave certificate inputs unavailable.
unset CSC_LINK MAC_CSC_LINK CSC_KEYCHAIN
export CSC_IDENTITY_AUTO_DISCOVERY=false
CSC_FOR_PULL_REQUEST=true npm run build:desktop -- --publish never --mac dir "--$arch" \
    -c.mac.identity=- -c.mac.timestamp=none -c.mac.notarize=false -c.publish.owner=508-dev
app=$(find packages/desktop/release -maxdepth 3 -name Paseo.app | head -1)
test -d "$app"
codesign --verify --deep --strict "$app"
if [[ $arch == arm64 ]]; then
  npm run typecheck
  npm run lint
  npm run format:check
fi
ditto -c -k --sequesterRsrc --keepParent "$app" "$out/Paseo-508-mac-$arch-unnotarized.zip"
unpacked=$(mktemp -d "$RUNNER_TEMP/paseo-zip.XXXXXXXX")
ditto -x -k "$out/Paseo-508-mac-$arch-unnotarized.zip" "$unpacked"
codesign --verify --deep --strict "$unpacked/Paseo.app"
node packages/desktop/e2e/packaged-app-smoke.js --app "$unpacked/Paseo.app"
