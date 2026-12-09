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
assets=(Paseo-508-mac-*-unnotarized.zip paseo-linux-*-packages.tar.gz inputs-*.json)
sha256sum "${assets[@]}" > SHA256SUMS
{
  echo "Community builds from getpaseo/paseo@$TARGET. See the attached input manifests for each platform's exact patch revision."
  echo
  echo "The Mac ZIPs are ad-hoc signed and unnotarized. Use manual download-and-replace updates. Linux packages require Node 22.16+ and npm."
  echo
  echo "Container: `$registry:$RELEASE`"
  echo
  echo "Build and verification: https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
} > "$RUNNER_TEMP/notes"
args=(--draft --target "$GITHUB_SHA" --title "508-dev Paseo · $RELEASE" --notes-file "$RUNNER_TEMP/notes")
if [[ $TRACK == edge ]]; then args+=(--prerelease); fi
if ! gh release view "$RELEASE" -R "$GITHUB_REPOSITORY" >/dev/null 2>&1; then
  gh release create "$RELEASE" -R "$GITHUB_REPOSITORY" "${args[@]}"
fi
gh release upload "$RELEASE" -R "$GITHUB_REPOSITORY" --clobber "${assets[@]}" SHA256SUMS
# Do not allow an older candidate finishing later to roll a channel back.
if [[ $TRACK == edge ]]; then
  # The watcher serializes complete discovery runs, so only one edge
  # candidate publishes at a time. Keep the most recent passing candidate.
  promote=true
  channel=edge
else
  releases=$(gh release list -R "$GITHUB_REPOSITORY" --limit 1000 --json isDraft,isPrerelease,tagName)
  newest=$( { printf '%s\n' "$TRACK"; jq -r '.[] | select(.isDraft == false and .isPrerelease == false) | .tagName | split("-")[0]' <<<"$releases"; } | sort -V | tail -1)
  promote=false
  if [[ $TRACK == "$newest" ]]; then promote=true; fi
  channel=stable
fi
latest=false
if [[ $channel == stable && $promote == true ]]; then latest=true; fi
if [[ $promote == true ]]; then docker buildx imagetools create -t "$registry:$channel" "$registry:$RELEASE"; fi
gh release edit "$RELEASE" -R "$GITHUB_REPOSITORY" --draft=false "--latest=$latest"
