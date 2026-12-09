#!/usr/bin/env bash
# Runs only for a confirmed failure in the protected default-branch release workflow.
set -euo pipefail
if [[ ${GITHUB_REPOSITORY:-} != 508-dev/paseo || ${GITHUB_REF:-} != refs/heads/main ||
      ! ${GITHUB_EVENT_NAME:-} =~ ^(push|schedule|workflow_dispatch)$ ||
      ${VERIFY_RESULT:-} != failure ||
      ! ${TRACK:-} =~ ^(v[0-9]+\.[0-9]+\.[0-9]+|edge)$ ||
      ! ${TARGET:-} =~ ^[0-9a-f]{40}$ || ! ${GITHUB_SHA:-} =~ ^[0-9a-f]{40}$ ||
      ! ${GITHUB_RUN_ID:-} =~ ^[0-9]+$ ]]; then
  echo "Invalid release repair context" >&2
  exit 2
fi
if [[ ${CANDIDATE:-} != "$TRACK-${TARGET:0:12}-${GITHUB_SHA:0:12}" ]]; then
  echo "Invalid release repair candidate" >&2
  exit 2
fi

case "${COMPOSED:-}" in
  false) stages=(compose) ;;
  true)
    stages=()
    [[ ${LINUX_QA_FAILURE:-} == linux-qa ]] && stages+=(linux-qa)
    [[ ${MAC_QA_FAILURE:-} == mac-qa ]] && stages+=(mac-qa)
    ;;
  *) stages=() ;;
esac
if ((${#stages[@]} == 0)); then
  echo "No confirmed compose or QA failure to repair" >&2
  exit 2
fi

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
  printf 'Candidate: `%s`.\n' "$CANDIDATE"
  printf 'Upstream commit: `%s`. Distribution inputs: `%s`.\n' "$TARGET" "$GITHUB_SHA"
  printf 'Failed stages:'
  printf ' `%s`' "${stages[@]}"
  printf '\n'
  echo "Failed run: https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
  echo
  echo "Reproduce each platform independently in a clean checkout of getpaseo/paseo at this commit:"
  echo
  echo '~~~sh'
  printf 'python3 scripts/compose.py /path/to/paseo %s linux\n' "$TARGET"
  printf 'python3 scripts/compose.py /path/to/paseo %s mac\n' "$TARGET"
  echo '~~~'
  echo
  if [[ $COMPOSED == true ]]; then
    echo "Follow the QA job in .github/workflows/candidate.yml at the distribution commit above. Build the affected platform's composed source and rerun the failing check listed in the run."
    echo
  fi
  echo "Preserve shipped upstream behavior and the remaining patch intent. Publish reviewed port heads, add a dated ports/*.json entry, and run the candidate on this PR. Close this repair after a passing candidate is published."
} > "$file"
git add "$file"
git -c user.name='508 release bot' -c user.email='release@users.noreply.github.com' commit -m "Track patch repair for $TRACK"
git push origin "HEAD:refs/heads/$branch"
gh pr create --base main --head "$branch" --title "$title" --body-file "$file" --draft
