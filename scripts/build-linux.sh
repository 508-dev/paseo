#!/usr/bin/env bash
# Run from the composed Paseo checkout on a disposable Linux runner.
set -euo pipefail
out=$1
arch=$2
stable_version=$3
mkdir -p "$out"
docker build --target source-pack -f docker/base/Dockerfile -t paseo-packs .
cid=$(docker create paseo-packs)
docker cp "$cid:/tmp/paseo-packs" "$RUNNER_TEMP/packs"
docker rm "$cid"
tar -C "$RUNNER_TEMP/packs" -czf "$out/paseo-linux-$arch-packages.tar.gz" .
docker build -f docker/base/Dockerfile -t "paseo-tested:$arch" .
cid=$(docker run -d -p 127.0.0.1::6767 -e PASEO_RELAY_ENABLED=false "paseo-tested:$arch")
trap 'docker logs "$cid" >&2; docker rm -f "$cid" >/dev/null' EXIT
endpoint=$(docker port "$cid" 6767/tcp)
curl --retry 30 --retry-connrefused --retry-delay 2 --fail --silent "http://$endpoint/api/health" >/dev/null
curl --fail --silent "http://$endpoint/" | grep -i '<!doctype html'
npm install --prefix "$RUNNER_TEMP/official" "@getpaseo/cli@$stable_version"
"$RUNNER_TEMP/official/node_modules/.bin/paseo" daemon status --host "$endpoint" --json |
  jq -e '[.. | objects | .connectedDaemon?] | index("reachable") != null'
docker save "paseo-tested:$arch" | gzip -1 > "$out/image-$arch.tar.gz"
