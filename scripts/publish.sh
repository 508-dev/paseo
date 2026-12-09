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
# GHCR starts new container packages as private. Check with an empty
# credential store and supply the tested images as public downloads if needed.
anonymous=$(mktemp -d)
if docker --config "$anonymous" manifest inspect "$registry:$RELEASE" >/dev/null 2>&1; then
  image_note="Anonymous pulls are available at $registry:$RELEASE."
else
  assets+=(image-amd64.tar.gz image-arm64.tar.gz)
  image_note="Download the image archive for your architecture and load it with docker load -i image-ARCH.tar.gz."
fi
sha256sum "${assets[@]}" > SHA256SUMS
{
  echo "Community builds from getpaseo/paseo@$TARGET. See the attached input manifests for each platform's exact patch revision."
  echo
  echo "The Mac ZIPs are ad-hoc signed and unnotarized. Use manual download-and-replace updates. Linux packages require Node 22.16+ and npm."
  echo
  echo "$image_note"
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
