#!/usr/bin/env bash
# The watcher serializes this job across poll intervals and calls it even if
# another candidate failed. Recover from a previously interrupted promotion.
set -euo pipefail
registry=ghcr.io/508-dev/paseo
releases=$(gh release list -R "$GITHUB_REPOSITORY" --limit 1000 --json tagName,isDraft,isPrerelease,publishedAt)
# Pick the highest stable semantic version, then its newest passing build.
stable=$(jq -r '[.[] | select(.isDraft == false and .isPrerelease == false and (.tagName | test("^v[0-9]+\\.[0-9]+\\.[0-9]+-"))) ] | sort_by([(.tagName | split("-")[0] | ltrimstr("v") | split(".") | map(tonumber)), .publishedAt]) | last | .tagName // empty' <<<"$releases")
edge=$(jq -r '[.[] | select(.isDraft == false and .isPrerelease == true and (.tagName | startswith("edge-")))] | sort_by(.publishedAt) | last | .tagName // empty' <<<"$releases")
if [[ -z $stable && -z $edge ]]; then exit 0; fi
printf '%s' "$GH_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
for channel in stable edge; do
  release=$stable
  if [[ $channel == edge ]]; then release=$edge; fi
  if [[ -n $release ]]; then docker buildx imagetools create -t "$registry:$channel" "$registry:$release"; fi
done
if [[ -n $stable ]]; then gh release edit "$stable" -R "$GITHUB_REPOSITORY" --latest; fi
