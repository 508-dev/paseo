#!/usr/bin/env bash
# Runs only on the protected default branch. Its inputs are from the trusted
# discovery step. Do not interpolate Git conflict output into shell commands.
set -euo pipefail
title="Repair Paseo patch stack for $TRACK"
branch="repair/$TRACK-${TARGET:0:12}-${GITHUB_SHA:0:12}"
prs=$(gh pr list --repo "$GITHUB_REPOSITORY" --base main --state open --limit 1000 --json title,author,isCrossRepository)
if jq -e --arg title "$title" 'any(.[]; .title == $title and .author.login == "app/github-actions" and (.isCrossRepository | not))' <<<"$prs" >/dev/null; then
  echo "$title already has an open PR"
  exit 0
fi
file="repairs/$TRACK.md"
mkdir -p repairs
if git ls-remote --exit-code --heads origin "$branch" >/dev/null; then
  # If creating the PR failed after the branch push, complete that step.
  prior=$(gh pr list --repo "$GITHUB_REPOSITORY" --state all --head "$branch" --json number)
  if [[ $prior != "[]" ]]; then exit 0; fi
  git fetch origin "refs/heads/$branch"
  git show "FETCH_HEAD:$file" > "$file"
  gh pr create --base main --head "$branch" --title "$title" --body-file "$file" --draft
  exit 0
fi
git switch -c "$branch"
{
  echo "# Repair the $TRACK patch stack"
  echo
  printf 'Upstream commit: `%s`. Distribution inputs: `%s`.\n' "$TARGET" "$GITHUB_SHA"
  echo "Failed run: https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
  echo
  echo "Reproduce each platform independently in a clean checkout of getpaseo/paseo at this commit:"
  echo
  echo '~~~sh'
  printf 'python3 scripts/compose.py /path/to/paseo %s linux\n' "$TARGET"
  printf 'python3 scripts/compose.py /path/to/paseo %s mac\n' "$TARGET"
  echo '~~~'
  echo
  echo "Preserve shipped upstream behavior and the remaining patch intent. Publish reviewed port heads, add a dated ports/*.json entry, and run the candidate on this PR. Close this repair after a passing candidate is published."
  for platform in linux mac; do
    echo
    echo "### $platform"
    echo
    cat "logs/$platform.txt"
  done
} > "$file"
git add "$file"
git -c user.name='508 release bot' -c user.email='release@users.noreply.github.com' commit -m "Track patch repair for $TRACK"
git push origin "HEAD:refs/heads/$branch"
gh pr create --base main --head "$branch" --title "$title" --body-file "$file" --draft
