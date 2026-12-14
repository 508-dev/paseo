#!/usr/bin/env bash
# Run from the composed Paseo checkout on a disposable Linux runner.
set -euo pipefail
out=$1
arch=$2
stable_version=$3
scripts_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$out"
cleanup() {
  for container in "${pack_cid:-}" "${cid:-}" "${smoke_cid:-}"; do
    [[ -n "$container" ]] || continue
    docker logs "$container" >&2 || true
    docker rm -fv "$container" >/dev/null || true
  done
}
trap cleanup EXIT

if grep -Eq '^FROM .* AS source-pack[[:space:]]*$' docker/base/Dockerfile; then
  docker build --target source-pack -f docker/base/Dockerfile -t paseo-packs .
  pack_cid=$(docker create paseo-packs)
else
  # Newer upstream images install the runtime from the root lockfile. Reuse their
  # compiled workspaces to produce the distribution's separate npm archive.
  docker build --target build -f docker/base/Dockerfile -t paseo-packs .
  pack_cid=$(docker create paseo-packs sh -ec '
    mkdir -p /tmp/paseo-packs
    for workspace in highlight relay protocol client plugin server cli; do
      npm pack --ignore-scripts --workspace="@getpaseo/$workspace" --pack-destination /tmp/paseo-packs
    done
  ')
  docker start -a "$pack_cid"
fi
docker cp "$pack_cid:/tmp/paseo-packs" "$RUNNER_TEMP/packs"
docker rm "$pack_cid"
pack_cid=
tar -C "$RUNNER_TEMP/packs" -czf "$out/paseo-linux-$arch-packages.tar.gz" .
docker build -f docker/base/Dockerfile -t "paseo-tested:$arch" .
cid=$(docker run -d -p 127.0.0.1::6767 -e PASEO_RELAY_ENABLED=false "paseo-tested:$arch")

wait_for_daemon() {
  # Docker can accept a connection before the daemon binds, then reset it.
  curl --retry 30 --retry-all-errors --retry-delay 2 --retry-max-time 60 \
    --connect-timeout 2 --max-time 5 --fail --silent --show-error \
    "http://$1/api/health" >/dev/null
}

endpoint=$(docker port "$cid" 6767/tcp)
wait_for_daemon "$endpoint"
curl --max-time 10 --fail --silent --show-error "http://$endpoint/" | grep -i '<!doctype html'
npm install --prefix "$RUNNER_TEMP/official" "@getpaseo/cli@$stable_version"
official_cli="$RUNNER_TEMP/official/node_modules/.bin/paseo"
node "$scripts_dir/smoke-official-client.mjs" "$official_cli" "$endpoint" \
  "$RUNNER_TEMP/official-client-home"
# Enable the shipped mock provider only in a second, disposable container.
smoke_cid=$(docker run -d -p 127.0.0.1::6767 -e PASEO_RELAY_ENABLED=false \
  -e PASEO_NODE_ENV=development "paseo-tested:$arch")
smoke_endpoint=$(docker port "$smoke_cid" 6767/tcp)
wait_for_daemon "$smoke_endpoint"
node "$scripts_dir/smoke-official-client.mjs" "$official_cli" "$smoke_endpoint" \
  "$RUNNER_TEMP/official-client-home" /workspace

docker save "paseo-tested:$arch" | gzip -1 > "$out/image-$arch.tar.gz"
