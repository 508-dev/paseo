#!/usr/bin/env bash
set -euo pipefail
registry=ghcr.io/508-dev/paseo
cd artifacts
printf '%s' "$GH_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
for arch in amd64 arm64; do
  gzip -dc "image-$arch.tar.gz" | docker load
  docker tag "paseo-tested:$arch" "$registry:$RELEASE-$arch"
  docker push "$registry:$RELEASE-$arch"
done
docker buildx imagetools create -t "$registry:$RELEASE" "$registry:$RELEASE-amd64" "$registry:$RELEASE-arm64"
cp ../scripts/paseo-plugins ../scripts/paseo-updates .
assets=(paseo-plugins paseo-updates Paseo-508-mac-*-unnotarized.zip paseo-linux-*-packages.tar.gz inputs-*.json source-*.patch.gz)
sha256sum "${assets[@]}" > SHA256SUMS
{
  echo "Community builds from getpaseo/paseo@$TARGET. See the attached input manifests for each platform's exact patch revision."
  echo
  echo "The Mac ZIPs are ad-hoc signed and unnotarized. Use manual download-and-replace updates. Linux packages require Node 22.16+ and npm."
  echo
  printf 'Container: `%s:%s`\n' "$registry" "$RELEASE"
  echo
  echo "Build and verification: https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
} > "$RUNNER_TEMP/notes"
args=(--draft --target "$GITHUB_SHA" --title "508-dev Paseo · $RELEASE" --notes-file "$RUNNER_TEMP/notes")
if [[ $TRACK == edge ]]; then args+=(--prerelease); fi
if ! gh release view "$RELEASE" -R "$GITHUB_REPOSITORY" >/dev/null 2>&1; then
  gh release create "$RELEASE" -R "$GITHUB_REPOSITORY" "${args[@]}"
fi
gh release upload "$RELEASE" -R "$GITHUB_REPOSITORY" --clobber "${assets[@]}" SHA256SUMS
# The watcher promotes channels once after all candidates settle.
gh release edit "$RELEASE" -R "$GITHUB_REPOSITORY" --draft=false --latest=false
